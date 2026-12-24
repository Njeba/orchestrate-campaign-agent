"""Parallel, checkpointed, resumable batch runner.

Layout of ``runs/<run_id>/``:
  manifest.json          run settings (no secrets)
  rows/<case_id>.json    one verified row per finished case (written atomically, last: the commit marker)
  traces/<case_id>.json  per-case trace: messages, tool calls, ledger, constraints, verifier results
  run_log.jsonl          one line per case (status, failure, abstain/crash flags) and run events
  usage.jsonl            one line per model call attempt (written by agent/llm.py)

Each case has its own CaseContext and EvidenceLedger. ``output.csv`` is assembled
from rows/ in request order only when every requested case has a row, so a
partially written or duplicated row can never reach it.
"""
from __future__ import annotations

import csv
import io
import json
import logging
import os
import threading
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Callable

from .analysis import OUTPUT_COLUMNS
from .data import Dataset, Request
from .llm import SAFETY_REFUSAL, BudgetExceeded, LLMClient, LLMFatal, scrub
from .orchestrator import run_case

log = logging.getLogger(__name__)
MAX_WORKERS = 8


def atomic_write(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(f".{path.name}.{os.getpid()}.{threading.get_ident()}.tmp")
    with tmp.open("w", encoding="utf-8", newline="\n") as fh:
        fh.write(text)
        fh.flush()
        os.fsync(fh.fileno())
    os.replace(tmp, path)


class JsonlLog:
    def __init__(self, path: Path):
        self.path = path
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self._lock = threading.Lock()

    def write(self, rec: dict) -> None:
        with self._lock, self.path.open("a", encoding="utf-8") as fh:
            fh.write(json.dumps(rec, ensure_ascii=False, default=str) + "\n")


@dataclass
class RunConfig:
    run_dir: Path
    model: str | None
    workers: int = 4
    max_turns: int = 12
    crash_limit: int = 3
    output_csv: Path | None = None


@dataclass
class RunSummary:
    total: int
    done: int = 0
    skipped_resume: int = 0
    by_status: dict[str, int] = field(default_factory=dict)
    abstained: list[str] = field(default_factory=list)
    crashed: list[str] = field(default_factory=list)
    stopped: str | None = None
    output_written: Path | None = None
    missing: list[str] = field(default_factory=list)


def load_row(path: Path, case_id: str) -> dict | None:
    """A finished row file, or None if missing/corrupt (then the case is rerun)."""
    try:
        rec = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return None
    row = rec.get("row") if isinstance(rec, dict) else None
    if not isinstance(row, dict) or tuple(row) != OUTPUT_COLUMNS or row.get("case_id") != case_id:
        return None
    return rec


def write_output_csv(path: Path, rows: list[dict[str, str]]) -> None:
    buf = io.StringIO()
    w = csv.DictWriter(buf, fieldnames=list(OUTPUT_COLUMNS), lineterminator="\n")
    w.writeheader()
    w.writerows(rows)
    atomic_write(path, buf.getvalue())
    # read back and check what the grader will read
    with path.open(encoding="utf-8", newline="") as fh:
        back = list(csv.DictReader(fh))
    ids = [r["case_id"] for r in back]
    if ids != [r["case_id"] for r in rows] or len(set(ids)) != len(ids):
        raise RuntimeError(f"{path}: read-back mismatch after writing")


def run_batch(ds: Dataset, requests: list[Request], cfg: RunConfig,
              llm: LLMClient | None, on_case: Callable[[dict], None] | None = None) -> RunSummary:
    if not 1 <= cfg.workers <= MAX_WORKERS:
        raise ValueError(f"workers must be between 1 and {MAX_WORKERS}")
    rows_dir, traces_dir = cfg.run_dir / "rows", cfg.run_dir / "traces"
    run_log = JsonlLog(cfg.run_dir / "run_log.jsonl")
    summary = RunSummary(total=len(requests))
    todo = []
    for req in requests:
        if load_row(rows_dir / f"{req.case_id}.json", req.case_id) is not None:
            summary.skipped_resume += 1
        else:
            todo.append(req)
    run_log.write({"event": "start", "ts": time.time(), "model": cfg.model, "workers": cfg.workers,
                   "cases": len(requests), "to_run": len(todo), "resumed": summary.skipped_resume})
    stop = threading.Event()
    lock = threading.Lock()

    def job(req: Request) -> None:
        if stop.is_set():
            return
        try:
            out = run_case(ds, req, llm, cfg.max_turns)
        except BudgetExceeded as exc:
            with lock:
                summary.stopped = summary.stopped or f"hard stop: {exc}"
            stop.set()
            run_log.write({"event": "budget_stop", "case_id": req.case_id, "detail": str(exc), "ts": time.time()})
            return
        except LLMFatal as exc:
            with lock:
                summary.stopped = summary.stopped or f"fatal model error: {scrub(exc)}"
            stop.set()
            run_log.write({"event": "fatal", "case_id": req.case_id, "detail": scrub(exc), "ts": time.time()})
            return
        except Exception as exc:  # abstain row failed verification or another code bug: stop the run
            with lock:
                summary.stopped = summary.stopped or f"code error on {req.case_id}: {type(exc).__name__}: {scrub(exc)}"
            stop.set()
            log.exception("%s: unrecoverable error", req.case_id)
            run_log.write({"event": "code_error", "case_id": req.case_id, "detail": scrub(exc), "ts": time.time()})
            return
        atomic_write(traces_dir / f"{req.case_id}.json",
                     json.dumps(out.trace, ensure_ascii=False, default=str, indent=1))
        atomic_write(rows_dir / f"{req.case_id}.json",  # written last: the commit marker for resume
                     json.dumps({"row": out.row, "status": out.status, "failure": out.failure,
                                 "model": cfg.model, "crashed": out.crashed}, ensure_ascii=False))
        rec = {"event": "case", "case_id": req.case_id, "status": out.status, "failure": out.failure,
               "abstained": out.status == "abstain", "crashed": out.crashed,
               "safety_refusal": out.failure == SAFETY_REFUSAL,
               "verifier_error_counts": [len(e) for e in out.verifier_errors], "ts": time.time()}
        run_log.write(rec)
        with lock:
            summary.done += 1
            summary.by_status[out.status] = summary.by_status.get(out.status, 0) + 1
            if out.status == "abstain":
                summary.abstained.append(req.case_id)
            if out.crashed:
                summary.crashed.append(req.case_id)
                if len(summary.crashed) >= cfg.crash_limit:
                    summary.stopped = summary.stopped or f"{len(summary.crashed)} internal errors: stopping"
                    stop.set()
        if on_case:
            on_case(rec)

    with ThreadPoolExecutor(max_workers=cfg.workers) as pool:
        futures = [pool.submit(job, r) for r in todo]
        for f in as_completed(futures):
            f.result()  # job() handles its own errors; this re-raises only true infrastructure failures
    # ------------------------------------------------------------ assemble
    rows, missing = [], []
    for req in requests:
        rec = load_row(rows_dir / f"{req.case_id}.json", req.case_id)
        if rec is None:
            missing.append(req.case_id)
        else:
            rows.append(rec["row"])
    summary.missing = missing
    if cfg.output_csv is not None and not missing:
        write_output_csv(cfg.output_csv, rows)
        summary.output_written = cfg.output_csv
    run_log.write({"event": "end", "ts": time.time(), "done": summary.done, "by_status": summary.by_status,
                   "abstained": summary.abstained, "crashed": summary.crashed, "stopped": summary.stopped,
                   "missing": len(missing), "output": str(summary.output_written) if summary.output_written else None})
    return summary

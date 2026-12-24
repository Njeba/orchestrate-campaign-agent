"""Campaign allocation agent: command-line entry point.

Examples (run from the repository root):
  python code/main.py --no-llm --requests samples                 # deterministic, no API calls
  python code/main.py --model gpt-6-luna --requests samples --cases case_01 case_02
  python code/main.py --model gpt-6-luna --workers 6               # all 500 scored cases -> ./output.csv
  python code/main.py --model gpt-6-luna --run-id <id> --resume    # continue an interrupted run

Paid calls happen only when --model is given. The hard stop (USD 13.50 across all runs) is enforced per call
by agent/llm.py; this script also refuses to start when the projected cost exceeds what is left.
"""
from __future__ import annotations

import argparse
import json
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from agent.config import DATASET_DIR, REPO_ROOT, setup_logging  # noqa: E402
from agent.data import Dataset, load_requests  # noqa: E402
from agent.llm import PRICES, LLMClient, SpendLedger, UsageLog, projected_cost  # noqa: E402
from agent.provenance import code_fingerprint  # noqa: E402
from agent.runner import RunConfig, run_batch  # noqa: E402


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--requests", default="scored", help="scored | samples | path to a requests CSV")
    ap.add_argument("--cases", nargs="*", help="only these case ids")
    ap.add_argument("--limit", type=int, help="only the first N requests (after --cases)")
    ap.add_argument("--model", choices=sorted(PRICES), help="model for the orchestrator (paid)")
    ap.add_argument("--no-llm", action="store_true", help="deterministic fallback plans only, no API calls")
    ap.add_argument("--workers", type=int, default=4)
    ap.add_argument("--max-turns", type=int, default=12)
    ap.add_argument("--run-id", help="run folder name under runs/ (default: timestamp)")
    ap.add_argument("--resume", action="store_true", help="continue the run given by --run-id")
    ap.add_argument("--output", help="CSV to write when every case has a row (default: ./output.csv for the "
                                     "full scored set, runs/<id>/output.csv otherwise)")
    ap.add_argument("--accept-partial", action="store_true",
                    help="start even if the projected cost exceeds the remaining budget (the hard stop still applies)")
    ap.add_argument("--log-level", default=None)
    args = ap.parse_args(argv)
    setup_logging(args.log_level)

    if bool(args.model) == bool(args.no_llm):
        ap.error("give exactly one of --model or --no-llm")
    if args.resume and not args.run_id:
        ap.error("--resume needs --run-id")
    path = {"scored": DATASET_DIR / "marketing_requests.csv",
            "samples": DATASET_DIR / "sample_marketing_requests.csv"}.get(args.requests, Path(args.requests))
    requests = load_requests(path)
    full_scored = args.requests == "scored" and not args.cases and not args.limit
    if args.cases:
        wanted = set(args.cases)
        unknown = wanted - {r.case_id for r in requests}
        if unknown:
            ap.error(f"unknown case ids: {sorted(unknown)}")
        requests = [r for r in requests if r.case_id in wanted]
    if args.limit:
        requests = requests[: args.limit]

    run_id = args.run_id or time.strftime("%Y%m%d-%H%M%S") + ("-nollm" if args.no_llm else f"-{args.model}")
    run_dir = REPO_ROOT / "runs" / run_id
    if run_dir.exists() and not args.resume:
        ap.error(f"{run_dir} exists; pass --resume to continue it or choose another --run-id")
    output = Path(args.output) if args.output else (REPO_ROOT / "output.csv" if full_scored else run_dir / "output.csv")

    llm = None
    if args.model:
        spend = SpendLedger()
        remaining = spend.hard_stop - spend.committed()
        proj = projected_cost(args.model, len(requests))
        print(f"model {args.model}: projected ~${proj:.2f} for {len(requests)} cases; "
              f"${remaining:.2f} left under the ${spend.hard_stop:.2f} hard stop")
        if proj > remaining and not args.accept_partial:
            print("refusing to start: projected cost exceeds the remaining budget (use --accept-partial to run "
                  "until the hard stop)")
            return 2
        llm = LLMClient(args.model, UsageLog(run_dir / "usage.jsonl"), spend)

    code = code_fingerprint()   # written before the first case; a resume must run the same code
    mpath = run_dir / "manifest.json"
    prior = json.loads(mpath.read_text(encoding="utf-8")) if args.resume and mpath.exists() else None
    if prior and prior.get("code", {}).get("code_exec_sha256") not in (None, code["code_exec_sha256"]):
        ap.error(f"code changed since {run_id} started (code_exec_sha256 {prior['code']['code_exec_sha256'][:12]} "
                 f"-> {code['code_exec_sha256'][:12]}); start a new run instead of resuming")
    run_dir.mkdir(parents=True, exist_ok=True)
    manifest = {"run_id": run_id, "model": args.model, "requests": str(path), "cases": len(requests),
                "workers": args.workers, "max_turns": args.max_turns, "output": str(output),
                "hard_stop_usd": SpendLedger().hard_stop if args.model else None,
                "started": (prior or {}).get("started") or time.strftime("%Y-%m-%dT%H:%M:%S%z"), "code": code}
    if prior:
        manifest["resumed"] = prior.get("resumed", []) + [time.strftime("%Y-%m-%dT%H:%M:%S%z")]
    mpath.write_text(json.dumps(manifest, indent=1), encoding="utf-8")

    ds = Dataset(DATASET_DIR)
    cfg = RunConfig(run_dir=run_dir, model=args.model, workers=args.workers, max_turns=args.max_turns,
                    output_csv=output)
    done = [0]

    def progress(rec: dict) -> None:
        done[0] += 1
        if done[0] % 10 == 0 or rec["status"] == "abstain":
            print(f"  {done[0]} cases done (last {rec['case_id']}: {rec['status']})", flush=True)

    summary = run_batch(ds, requests, cfg, llm, progress)
    print(json.dumps({"run_dir": str(run_dir), "by_status": summary.by_status, "resumed": summary.skipped_resume,
                      "abstained": summary.abstained, "crashed": summary.crashed, "stopped": summary.stopped,
                      "missing": len(summary.missing),
                      "output": str(summary.output_written) if summary.output_written else None}, indent=1))
    if summary.stopped or summary.missing:
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())

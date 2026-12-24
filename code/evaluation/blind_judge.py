"""Blind semantic judging of two runs on the fixed 20-case sample (code/evaluation/judge_sample.json).

    python code/evaluation/blind_judge.py prepare --run A=<run_dir> --run B=<run_dir> --out <dir>     # no calls
    python code/evaluation/blind_judge.py run --out <dir> --model gpt-6-luna --max-items N            # PAID
    python code/evaluation/blind_judge.py unblind --out <dir>                                         # no calls

prepare builds the judge items (evaluation.judge.build_items: creative claims, proposed tests, rationale)
for the sample cases from both runs' output.csv, removes provenance notes (e.g. "(Deterministic fallback
plan: ...)"), gives every item an opaque id, shuffles all items of both runs together with a fixed seed,
and writes:
  items_blind.jsonl   what the judge sees: blind_id + item content, no run label
  mapping.json        blind_id -> run label, run directory, case_id, kind (never sent to the model)
  plan.json           item counts per run, leak check, token and cost projection, seeds
run judges items_blind.jsonl in file order with LLMJudge (LLMClient: spend ledger, hard stop, usage log)
and writes results_blind.jsonl keyed by blind_id only. unblind joins results with mapping.json and
writes judge_summary.json and judge_report.md.

Known limitation (also printed in the report): the judge model may be the model that wrote the agent run
(self-evaluation bias). Blind ids and shuffling hide which row is which, but cannot hide the style of the
text itself.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import random
import re
import sys
from collections import Counter, defaultdict
from dataclasses import asdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from agent.config import DATASET_DIR  # noqa: E402
from agent.data import load_requests  # noqa: E402
from evaluation.judge import JUDGE_SYSTEM, JUDGE_TOOL, JudgeItem, build_items  # noqa: E402

SAMPLE = Path(__file__).with_name("judge_sample.json")
SHUFFLE_SEED = 20261213
JSON_COLS = ("allocations_json", "decision_metrics_json", "creative_recommendations_json", "comparisons_json",
             "evidence_refs_json")
PROVENANCE = [re.compile(r"\s*\((?:Deterministic )?fallback plan:[^()]*(?:\([^()]*\)[^()]*)*\)\.?", re.I)]
LEAK_WORDS = re.compile(r"\b(fallback|deterministic|baseline|no-llm|--no-llm|model disabled|language model|"
                        r"LLM|gpt-[\w.-]+|automated plan)\b", re.I)
EXPECTED_OUT_TOKENS = 120     # assumption for the projection: a verdict, a <=300-character reason, ids
JUDGE_MAX_OUT = 300           # the cap evaluation/main.py already uses for the judge


def _sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def criteria(max_out: int = JUDGE_MAX_OUT) -> dict:
    """Everything that defines how an item is judged; identical for every item of both runs.
    sha256 covers the prompt, the tool and the output cap; prompt_sha256 covers the prompt and the tool only."""
    spec = {"system": JUDGE_SYSTEM, "tool": JUDGE_TOOL, "max_output_tokens": max_out,
            "one_call_per_item": True}
    prompt = hashlib.sha256(json.dumps({"system": JUDGE_SYSTEM, "tool": JUDGE_TOOL}, sort_keys=True).encode())
    return {"sha256": hashlib.sha256(json.dumps(spec, sort_keys=True).encode()).hexdigest(),
            "prompt_sha256": prompt.hexdigest(), **spec}


def rerun_prepare(src: Path, out: Path, max_out: int) -> dict:
    """A second attempt on exactly the same judge inputs: copies items_blind.jsonl and mapping.json byte for byte
    from src, checks them against src's plan, checks that the prompt and tool are what produced src's criteria
    hash, and writes a plan that differs from src's only in the output cap. Makes no calls."""
    import shutil
    sp = json.loads((src / "plan.json").read_text(encoding="utf-8"))
    for f in ("items_blind.jsonl", "mapping.json"):
        if _sha(src / f) != sp["inputs_sha256"][f]:
            raise SystemExit(f"{src / f} differs from its recorded hash; nothing prepared")
    old_cap = json.loads(json.dumps(sp)).get("max_output_tokens", JUDGE_MAX_OUT)
    if criteria(old_cap)["sha256"] != sp["criteria_sha256"]:
        raise SystemExit("the judge prompt or tool differs from the first attempt; nothing prepared")
    if out.exists():
        raise SystemExit(f"{out} exists; a second attempt needs a new directory")
    out.mkdir(parents=True)
    for f in ("items_blind.jsonl", "mapping.json"):
        shutil.copyfile(src / f, out / f)
    c = criteria(max_out)
    items = [json.loads(x) for x in (out / "items_blind.jsonl").read_text(encoding="utf-8").splitlines() if x]
    from agent.llm import PRICES
    p_in, _, p_out = PRICES["gpt-6-luna"]
    first_in = sum(json.loads(x)["input_tokens"] for x in (src / "usage.jsonl").read_text(encoding="utf-8").splitlines() if x)
    exp_out = 400   # the complete first-attempt answers averaged ~250 tokens; the cut-off ones needed more
    plan = {k: v for k, v in sp.items() if k not in ("projection_gpt-6-luna",)}
    plan.update({
        "attempt": 2, "source_attempt": str(src), "changed_from_source": {"max_output_tokens": [old_cap, max_out]},
        "max_output_tokens": max_out, "source_criteria_sha256": sp["criteria_sha256"],
        "criteria_sha256": c["sha256"], "prompt_sha256": c["prompt_sha256"],
        "prompt_sha256_source": criteria(old_cap)["prompt_sha256"],
        "inputs_sha256": {f: _sha(out / f) for f in ("items_blind.jsonl", "mapping.json")},
        "projection_gpt-6-luna": {"calls": len(items), "input_tokens_first_attempt": first_in,
                                  "expected_usd": round((first_in * p_in + len(items) * exp_out * p_out) / 1e6, 6),
                                  "worst_case_usd": round((first_in * p_in + len(items) * max_out * p_out) / 1e6, 6),
                                  "assumptions": f"input as measured in the first attempt, no cache discount; "
                                                 f"{exp_out} output tokens expected, {max_out} worst case per call"}})
    (out / "plan.json").write_text(json.dumps(plan, indent=1, ensure_ascii=False), encoding="utf-8")
    return plan


# System-added wording that only one kind of run writes; the substance after it is kept.
NEUTRALISE = [(re.compile(r"Not supported by the automated plan:", re.I), "Limitation:")]


def _strip(text: str) -> str:
    for rx in PROVENANCE:
        text = rx.sub("", text)
    for rx, repl in NEUTRALISE:
        text = rx.sub(repl, text)
    return text.strip()


def _scrub(obj):
    if isinstance(obj, str):
        return _strip(obj)
    if isinstance(obj, dict):
        return {k: _scrub(v) for k, v in obj.items()}
    if isinstance(obj, list):
        return [_scrub(v) for v in obj]
    return obj


def _rows(run_dir: Path) -> dict[str, dict]:
    with (run_dir / "output.csv").open(encoding="utf-8", newline="") as fh:
        rows = {r["case_id"]: r for r in csv.DictReader(fh)}
    out = {}
    for cid, r in rows.items():
        p = {k: json.loads(r[k]) if r.get(k) else [] for k in JSON_COLS}
        p["unallocated_budget_usd"] = float(r["unallocated_budget_usd"])
        p["rationale"] = r.get("rationale", "")
        out[cid] = p
    return out


def _messages(item: JudgeItem) -> list[dict]:
    payload = {"kind": item.kind, "question": item.question, "goal": item.goal, "item": item.item,
               "evidence": item.evidence}
    return [{"role": "system", "content": JUDGE_SYSTEM},
            {"role": "user", "content": json.dumps(payload, ensure_ascii=False)}]


def prepare(runs: dict[str, Path], out: Path, seed: int = SHUFFLE_SEED) -> dict:
    from agent.llm import PRICES, estimate_tokens
    from evaluation.checks import Raw

    sample = json.loads(SAMPLE.read_text(encoding="utf-8"))["case_ids"]
    reqs = {r.case_id: r for r in load_requests(DATASET_DIR / "marketing_requests.csv")}
    from agent.data import Dataset
    raw = Raw(Dataset(DATASET_DIR))
    pool = []
    for label, run_dir in runs.items():
        rows = _rows(run_dir)
        missing = [c for c in sample if c not in rows]
        if missing:
            raise SystemExit(f"run {label} has no row for {missing}")
        for cid in sample:
            p = rows[cid]
            p["rationale"] = _strip(p["rationale"])
            for it in build_items(raw, reqs[cid], p):
                it.item = _scrub(it.item)
                pool.append((label, str(run_dir), it))
    rng = random.Random(seed)
    rng.shuffle(pool)
    ids = rng.sample(range(16 ** 6), len(pool))
    out.mkdir(parents=True, exist_ok=True)
    mapping, leaks, per_run, toks = {}, [], Counter(), []
    with (out / "items_blind.jsonl").open("w", encoding="utf-8", newline="\n") as fh:
        for n, (label, run_dir, it) in zip(ids, pool):
            bid = f"item_{n:06x}"
            rec = {"blind_id": bid, **asdict(it)}
            fh.write(json.dumps(rec, ensure_ascii=False) + "\n")
            mapping[bid] = {"run": label, "run_dir": run_dir, "case_id": it.case_id, "kind": it.kind}
            per_run[(label, it.kind)] += 1
            text = json.dumps(it.item, ensure_ascii=False)
            if LEAK_WORDS.search(text):
                leaks.append({"blind_id": bid, "match": LEAK_WORDS.search(text).group(0)})
            toks.append(estimate_tokens(_messages(it)) + estimate_tokens([JUDGE_TOOL]))
    (out / "mapping.json").write_text(json.dumps(mapping, indent=1), encoding="utf-8")
    p_in, p_cached, p_out = PRICES["gpt-6-luna"]
    exp = sum(t * p_in + EXPECTED_OUT_TOKENS * p_out for t in toks) / 1e6
    worst = sum(t * p_in + JUDGE_MAX_OUT * p_out for t in toks) / 1e6
    plan = {"sample_cases": len(sample), "runs": {k: str(v) for k, v in runs.items()}, "items": len(pool),
            "items_by_run_and_kind": {f"{a}/{b}": c for (a, b), c in sorted(per_run.items())},
            "shuffle_seed": seed, "sample_seed": json.loads(SAMPLE.read_text(encoding="utf-8"))["seed"],
            "leak_check": {"items_with_provenance_words": len(leaks), "hits": leaks,
                           "words_checked": LEAK_WORDS.pattern,
                           "run_labels_or_dirs_in_items": [w for w in [*runs, *[str(v) for v in runs.values()],
                                                                       *[Path(v).name for v in runs.values()]]
                                                           if w and w in (out / "items_blind.jsonl").read_text(encoding="utf-8")]},
            "cases_per_run": {k: sorted({m["case_id"] for m in mapping.values() if m["run"] == k},
                                        key=lambda x: int(x.split("_")[1])) for k in runs},
            "criteria_sha256": criteria()["sha256"],
            "inputs_sha256": {"items_blind.jsonl": _sha(out / "items_blind.jsonl"),
                              "mapping.json": _sha(out / "mapping.json")},
            "projection_gpt-6-luna": {"calls": len(pool), "est_input_tokens": sum(toks),
                                      "expected_usd": round(exp, 6), "worst_case_usd": round(worst, 6),
                                      "assumptions": f"no cache discount; {EXPECTED_OUT_TOKENS} output tokens "
                                                     f"expected, {JUDGE_MAX_OUT} worst case per call; one call per "
                                                     "item; reasoning_effort none (tool calling)"}}
    (out / "plan.json").write_text(json.dumps(plan, indent=1), encoding="utf-8")
    return plan


def run(out: Path, model: str, max_items: int) -> dict:
    from agent.llm import LLMClient, SpendLedger, UsageLog

    plan = json.loads((out / "plan.json").read_text(encoding="utf-8"))
    if _sha(out / "items_blind.jsonl") != plan["inputs_sha256"]["items_blind.jsonl"]:
        raise SystemExit("items_blind.jsonl differs from the hash recorded in plan.json; nothing judged")
    max_out = plan.get("max_output_tokens", JUDGE_MAX_OUT)
    if criteria(max_out)["sha256"] != plan["criteria_sha256"]:
        raise SystemExit("judging criteria changed since plan.json; nothing judged")
    items = [json.loads(x) for x in (out / "items_blind.jsonl").read_text(encoding="utf-8").splitlines() if x]
    if len(items) > max_items:
        raise SystemExit(f"{len(items)} items exceed --max-items {max_items}; nothing judged")
    client = LLMClient(model, UsageLog(out / "usage.jsonl"), SpendLedger(), max_output_tokens=max_out)
    from evaluation.judge import parse_result
    done = set()
    res_path = out / "results_blind.jsonl"
    if res_path.exists():     # resumable: an item already judged is never sent again
        done = {json.loads(x)["blind_id"] for x in res_path.read_text(encoding="utf-8").splitlines() if x}
    # an item the safety system refused is never sent again (project rule): it is recorded as refused
    refused = set()
    if (out / "usage.jsonl").exists():
        refused = {json.loads(x)["case_id"] for x in (out / "usage.jsonl").read_text(encoding="utf-8").splitlines()
                   if x and json.loads(x).get("status") == "safety_refused"}
    from agent.llm import LLMSafetyRefusal
    from evaluation.judge import JudgeResult
    with res_path.open("a", encoding="utf-8", newline="\n") as fh, \
            (out / "raw_responses.jsonl").open("a", encoding="utf-8", newline="\n") as raw_fh:
        for rec in items:
            if rec["blind_id"] in done:
                continue
            it = JudgeItem(rec["blind_id"], rec["kind"], rec["question"], rec["goal"], rec["item"], rec["evidence"])
            comp = None
            if rec["blind_id"] not in refused:
                try:   # the model and the usage log see the blind id only; same messages and tool for every item
                    comp = client.complete(_messages(it), [JUDGE_TOOL], rec["blind_id"],
                                           attempt_tag=f"judge:{rec['kind']}")
                except LLMSafetyRefusal:
                    comp = None
            if comp is None:
                raw_fh.write(json.dumps({"blind_id": rec["blind_id"], "safety_refused": True, "billed": False},
                                        ensure_ascii=False) + "\n")
                raw_fh.flush()
                r = JudgeResult(rec["blind_id"], rec["kind"], "cannot_judge", None,
                                "request refused by the model provider's safety system; not retried", [], model)
                fh.write(json.dumps({"blind_id": rec["blind_id"], "safety_refused": True, **r.to_json()}
                                    | {"case_id": rec["blind_id"]}, ensure_ascii=False) + "\n")
                fh.flush()
                continue
            call = next((c for c in comp.tool_calls if c["name"] == "submit_judgement"), None)
            raw_fh.write(json.dumps({"blind_id": rec["blind_id"], "content": comp.message.get("content"),
                                     "tool_calls": comp.tool_calls, "finish_reason": comp.finish_reason,
                                     "input_tokens": comp.input_tokens, "cached_tokens": comp.cached_tokens,
                                     "output_tokens": comp.output_tokens}, ensure_ascii=False) + "\n")
            raw_fh.flush()
            r = parse_result(it, call["arguments"] if call else {}, model)
            fh.write(json.dumps({"blind_id": rec["blind_id"], **r.to_json()} | {"case_id": rec["blind_id"]},
                                ensure_ascii=False) + "\n")
            fh.flush()
    return {"judged": len(items) - len(done), "results": str(res_path)}


def unblind(out: Path) -> dict:
    mapping = json.loads((out / "mapping.json").read_text(encoding="utf-8"))
    res = [json.loads(x) for x in (out / "results_blind.jsonl").read_text(encoding="utf-8").splitlines() if x]
    missing = sorted(set(mapping) - {r["blind_id"] for r in res})
    if missing:
        raise SystemExit(f"{len(missing)} items have no recorded judgement; not unblinding")
    by = defaultdict(Counter)
    aq = defaultdict(Counter)
    rows = []
    for r in res:
        m = mapping[r["blind_id"]]
        by[(m["run"], m["kind"])][r["verdict"]] += 1
        if r.get("answers_question") is not None:
            aq[(m["run"], m["kind"])][str(r["answers_question"]).lower()] += 1
        rows.append({**m, "blind_id": r["blind_id"], "verdict": r["verdict"],
                     "answers_question": r.get("answers_question"), "reason": r["reason"]})
    runs = sorted({m["run"] for m in mapping.values()})
    share = {}
    for run_ in runs:
        c = Counter(r["verdict"] for r in rows if r["run"] == run_)
        n = sum(c.values())
        share[run_] = {"items": n, **{v: round(c.get(v, 0) / n, 3) if n else 0.0 for v in
                                      ("supported", "partially_supported", "unsupported", "cannot_judge")}}
    per_case = defaultdict(lambda: defaultdict(lambda: defaultdict(list)))
    for r in rows:
        per_case[r["case_id"]][r["kind"]][r["run"]].append(r["verdict"])
    differ = []
    for cid in sorted(per_case, key=lambda x: int(x.split("_")[1])):
        for kind, by_run in per_case[cid].items():
            got = {k: sorted(v) for k, v in by_run.items()}
            if len(got) < len(runs) or len({tuple(v) for v in got.values()}) > 1:
                differ.append({"case_id": cid, "kind": kind, **{k: got.get(k, []) for k in runs}})
    summary = {"items": len(res), "share_by_run": share,
               "verdicts": {f"{a}/{b}": dict(c) for (a, b), c in sorted(by.items())},
               "answers_question": {f"{a}/{b}": dict(c) for (a, b), c in sorted(aq.items())},
               "differences": differ}
    (out / "judge_summary.json").write_text(json.dumps({"summary": summary, "items": rows}, indent=1),
                                            encoding="utf-8")
    lines = ["# Blind semantic judge (sample of 20 fixed cases)", "",
             "Items from both runs were shuffled together under opaque ids; the judge never saw which run an item "
             "came from. Results were joined to runs only after judging.", "",
             "**Known limitation - self-evaluation bias.** When the judge model also produced the agent run, it may "
             "favour its own style of writing. Blinding hides the run label, not the style of the text, so this "
             "comparison can overstate the agent run. Treat it as a signal alongside the deterministic checks, "
             "not as proof of quality.", "", "| Run / kind | Verdicts | Answers the question |", "|---|---|---|"]
    for key in sorted(summary["verdicts"]):
        lines.append(f"| {key} | {summary['verdicts'][key]} | {summary['answers_question'].get(key, {})} |")
    lines += ["", "| Run | Items | Supported | Partially supported | Unsupported | Cannot judge |", "|---|---:|---:|---:|---:|---:|"]
    for k, v in share.items():
        lines.append(f"| {k} | {v['items']} | {v['supported']:.1%} | {v['partially_supported']:.1%} | "
                     f"{v['unsupported']:.1%} | {v['cannot_judge']:.1%} |")
    lines += ["", f"Cases where the assessments differ (same case and item kind): {len(differ)}", ""]
    lines += [f"- {d['case_id']} {d['kind']}: " + "; ".join(f"{k} {d[k] or 'no item'}" for k in runs) for d in differ]
    (out / "judge_report.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    return summary


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["prepare", "rerun-prepare", "run", "unblind"])
    ap.add_argument("--from", dest="src", type=Path, help="first attempt's directory (rerun-prepare)")
    ap.add_argument("--max-out", type=int, help="output cap for the second attempt (rerun-prepare)")
    ap.add_argument("--run", action="append", default=[], help="LABEL=run_dir (prepare; give exactly two)")
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--model")
    ap.add_argument("--max-items", type=int, default=0)
    a = ap.parse_args()
    if a.cmd == "prepare":
        runs = dict(x.split("=", 1) for x in a.run)
        if len(runs) != 2:
            ap.error("prepare needs exactly two --run LABEL=run_dir")
        print(json.dumps(prepare({k: Path(v) for k, v in runs.items()}, a.out), indent=1))
    elif a.cmd == "rerun-prepare":
        if not a.src or not a.max_out:
            ap.error("rerun-prepare needs --from and --max-out")
        print(json.dumps(rerun_prepare(a.src, a.out, a.max_out)["projection_gpt-6-luna"], indent=1))
    elif a.cmd == "run":
        if not a.model or a.max_items <= 0:
            ap.error("run needs --model and --max-items (paid)")
        print(json.dumps(run(a.out, a.model, a.max_items), indent=1))
    else:
        print(json.dumps(unblind(a.out), indent=1))


if __name__ == "__main__":
    main()

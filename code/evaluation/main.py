"""Evaluator CLI: judge a finished run and write evaluation.md, results.json and usage_report.md.

  python code/evaluation/main.py --run-dir runs/<final_run> --sample-run runs/<samples_run> \
      --baseline code/evaluation/baseline/results.json

--run-dir        the run that produced the submitted output.csv (scored requests)
--output         the CSV to judge (default: the output path recorded in the run manifest)
--sample-run     a run over the 37 sample requests: adds sample-match scoring against sample_output.csv
--baseline       a run directory (re-evaluated now) or a saved results.json: case-by-case comparison
--save-baseline  directory to store this evaluation as a baseline (results.json + evaluation.md)
--judge-model / --judge-max-cases   OPTIONAL semantic LLM judge (paid; off unless both are given)

Without the judge flags it makes no model calls.
"""
from __future__ import annotations

import argparse
import csv
import json
import statistics
import re
import sys
import time
from collections import Counter
from pathlib import Path

CODE_DIR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(CODE_DIR))

from agent.analysis import OUTPUT_COLUMNS  # noqa: E402
from agent.config import DATASET_DIR, REPO_ROOT, setup_logging  # noqa: E402
from agent.data import Dataset, load_requests  # noqa: E402
from agent.llm import SAFETY_REFUSAL  # noqa: E402
from evaluation.checks import CaseVerdict, Evaluator  # noqa: E402
from evaluation.judge import DisabledJudge, build_items  # noqa: E402
from evaluation.quality import FROZEN_WEIGHTS, WEIGHTS_VERSION  # noqa: E402
from evaluation.usage import render as render_usage  # noqa: E402

EVAL_DIR = CODE_DIR / "evaluation"
BANDS = ("0-59", "60-79", "80-89", "90-99", "100")


def quality_bands(qs) -> Counter:
    return Counter("100" if q == 100 else "90-99" if q >= 90 else "80-89" if q >= 80 else "60-79" if q >= 60
                   else "0-59" for q in qs)


def calibrate(ev: Evaluator) -> list[CaseVerdict]:
    """Score the 37 official worked examples as a run (reference mode: no traces exist for them)."""
    with (DATASET_DIR / "sample_output.csv").open(encoding="utf-8", newline="") as fh:
        rows = {r["case_id"]: r for r in csv.DictReader(fh)}
    return [ev.evaluate(q, rows.get(q.case_id), None, "reference")
            for q in load_requests(DATASET_DIR / "sample_marketing_requests.csv")]


def calibration_section(cal: list[CaseVerdict]) -> list[str]:
    qs = [v.quality for v in cal]
    lines = [f"The 37 official answers in `sample_output.csv`, scored as if they were a run (reference mode: "
             f"retrieval and ledger checks are not applicable because no trace exists; every other check applies). "
             f"Quality weights version `{WEIGHTS_VERSION}`, frozen before any model output existed.", "",
             f"Verdicts: {dict(Counter(v.verdict for v in cal))}. Quality: mean {sum(qs) / len(qs):.1f}, min {min(qs)}, "
             f"max {max(qs)}, scoring 100: {qs.count(100)}/{len(qs)}.", ""]
    below = [v for v in cal if v.quality < 100 or v.verdict != "PASS"]
    for v in below:
        lines.append(f"- {v.case_id} ({v.verdict}, quality {v.quality}): " + "; ".join(
            [f"-{d[0]} {d[2]}" for d in v.deductions] + [f"{c.name}: {c.reason}" for c in v.all_checks() if c.failed]))
    lines += ["", "Weights: " + ", ".join(f"{k} {w}" for k, w in FROZEN_WEIGHTS.items()), ""]
    return lines


DIMENSIONS = ("evidence", "reasoning", "decision", "completeness", "quality")
DETERMINISTIC_NOTE = ("Evidence, Reasoning and Decision verdicts and the quality score are **deterministic**: "
                      "they check retrieval, citations, arithmetic, limits and completeness against the data. A "
                      "deterministic Reasoning pass shows that claims are traceable and numbers are correct; it is "
                      "**not** proof that creative claims follow from the evidence or that a proposed test answers the "
                      "client's question. Those semantic questions are answered only by the optional model judge, "
                      "reported separately as \"Model-judged (semantic)\".")


# ================================================================ inputs
def read_output(path: Path, requests) -> tuple[dict[str, dict[str, str]], list[str]]:
    """Rows by case id and file-level problems (header, duplicates, unknown ids, missing ids)."""
    problems: list[str] = []
    rows: dict[str, dict[str, str]] = {}
    if not path.exists():
        return rows, [f"output file {path} does not exist"]
    with path.open(encoding="utf-8", newline="") as fh:
        reader = csv.DictReader(fh)
        if tuple(reader.fieldnames or ()) != OUTPUT_COLUMNS:
            problems.append(f"header {reader.fieldnames} != {list(OUTPUT_COLUMNS)}")
        dup = []
        for r in reader:
            cid = (r.get("case_id") or "").strip()
            if not cid:
                problems.append("a row has no case_id")
                continue
            if cid in rows:
                dup.append(cid)
                continue          # first occurrence is judged; duplicates are reported
            rows[cid] = {k: r.get(k) if r.get(k) is not None else "" for k in OUTPUT_COLUMNS}
    wanted = {q.case_id for q in requests}
    if dup:
        problems.append(f"duplicate case ids: {sorted(set(dup))[:10]}")
    extra = sorted(set(rows) - wanted)
    if extra:
        problems.append(f"case ids not in the request file: {extra[:10]}")
    missing = sorted(wanted - set(rows))
    if missing:
        problems.append(f"{len(missing)} requested case ids have no row: {missing[:10]}")
    return rows, problems


def load_run(run_dir: Path) -> tuple[dict[str, dict], dict[str, dict]]:
    recs, traces = {}, {}
    for sub, target in (("rows", recs), ("traces", traces)):
        for p in sorted((run_dir / sub).glob("*.json")):
            try:
                target[p.stem] = json.loads(p.read_text(encoding="utf-8"))
            except json.JSONDecodeError:
                continue
    return recs, traces


def run_output_path(run_dir: Path) -> Path:
    manifest = run_dir / "manifest.json"
    out = Path(json.loads(manifest.read_text(encoding="utf-8"))["output"]) if manifest.exists() else run_dir / "output.csv"
    return out if out.is_absolute() else REPO_ROOT / out


def evaluate_run(ev: Evaluator, requests, rows: dict, recs: dict, traces: dict,
                 expected: dict | None = None, judge=None, judge_max: int = 0,
                 judge_cases: set[str] | None = None) -> list[CaseVerdict]:
    judge = judge or DisabledJudge()
    out, judged = [], 0
    for req in requests:
        rec = recs.get(req.case_id, {})
        v = ev.evaluate(req, rows.get(req.case_id), traces.get(req.case_id), rec.get("status", "unknown"),
                        rec.get("failure"), bool(rec.get("crashed")), (expected or {}).get(req.case_id))
        if judge.name != "disabled" and judged < judge_max and v.status not in ("missing", "abstain") \
                and req.case_id in rows and (judge_cases is None or req.case_id in judge_cases) \
                and not any(c.name == "row_parses" for c in v.all_checks()):
            r = rows[req.case_id]
            p = {k: (json.loads(r[k]) if k.endswith("_json") else r[k]) for k in OUTPUT_COLUMNS}
            items = build_items(ev.raw, req, p)
            if items:
                judged += 1
                v.semantic = [r.to_json() for it in items if (r := judge.judge(it)) is not None]
        out.append(v)
    return out


# ============================================================ baseline
RANK = {"pass": 2, "n/a": 1, "fail": 0}


def compare(current: list[dict], baseline: list[dict]) -> dict:
    """Case-by-case improved / same / worse per dimension (results.json records). Only cases present in both
    evaluations are compared; a case the current run did not process (status missing) is skipped and
    counted under not_compared, never as worse."""
    base = {b["case_id"]: b for b in baseline}
    per_case, summary = [], {d: Counter() for d in DIMENSIONS}
    skipped = []
    for c in current:
        b = base.get(c["case_id"])
        if b is None or c.get("status") == "missing":
            skipped.append(c["case_id"])
            continue
        marks = {}
        for d in DIMENSIONS:
            if d in ("completeness", "quality"):
                x, y = c.get(d), b.get(d)
                delta = (x or 0) - (y or 0)
                marks[d] = "improved" if delta > 0 else "worse" if delta < 0 else "same"
            else:
                delta = RANK[c[d]] - RANK[b[d]]
                marks[d] = "improved" if delta > 0 else "worse" if delta < 0 else "same"
            summary[d][marks[d]] += 1
        per_case.append({"case_id": c["case_id"], **marks, "quality_before": b.get("quality"),
                         "quality_after": c.get("quality"), "verdict_before": b["verdict"], "verdict_after": c["verdict"]})
    return {"per_case": per_case, "summary": {d: dict(v) for d, v in summary.items()}, "matched": len(per_case),
            "not_compared": len(skipped)}


def load_baseline(arg: str, ev: Evaluator, requests) -> tuple[str, list[dict]]:
    p = Path(arg)
    if p.suffix == ".json":
        data = json.loads(p.read_text(encoding="utf-8"))
        return data.get("run", p.stem), data["cases"]
    run_dir = p.resolve()
    rows, _ = read_output(run_output_path(run_dir), requests)
    recs, traces = load_run(run_dir)
    return run_dir.name, [v.to_json() for v in evaluate_run(ev, requests, rows, recs, traces)]


def comparison_section(cmp: dict, base_name: str) -> list[str]:
    lines = [f"Baseline: `{base_name}`; cases compared: {cmp['matched']}"
             + (f" (not compared: {cmp['not_compared']} missing from the run or the baseline)" if cmp.get("not_compared") else "")
             + ".", "",
             "| Dimension | improved | same | worse |", "|---|---:|---:|---:|"]
    for d in DIMENSIONS:
        s = cmp["summary"][d]
        lines.append(f"| {d} | {s.get('improved', 0)} | {s.get('same', 0)} | {s.get('worse', 0)} |")
    q = [(c["quality_after"] or 0) - (c["quality_before"] or 0) for c in cmp["per_case"]]
    if q:
        lines += ["", f"Mean quality change: {sum(q) / len(q):+.1f} points."]
    worse = [c for c in cmp["per_case"] if any(c[d] == "worse" for d in ("evidence", "reasoning", "decision"))]
    if worse:
        lines += ["", "Regressions in a compliance dimension: " + ", ".join(
            f"{c['case_id']} ({'/'.join(d for d in ('evidence', 'reasoning', 'decision') if c[d] == 'worse')})"
            for c in worse[:40])]
    qworse = [c["case_id"] for c in cmp["per_case"] if c["quality"] == "worse"]
    if qworse:
        lines += ["", f"Quality lower than baseline ({len(qworse)}): " + ", ".join(qworse[:40])]
    return lines + [""]


# ================================================================ render
def _dim_line(name: str, checks) -> str:
    state = CaseVerdict.dim(checks)
    bad = [c for c in checks if c.failed]
    warn = [c for c in checks if c.warned]
    if state == "n/a":
        return f"- **{name}: n/a**: {checks[0].reason if checks else 'not assessed'}"
    reason = "; ".join(f"{c.name}: {c.reason}" for c in bad) if bad else "; ".join(c.reason for c in checks if c.ok)[:400]
    line = f"- **{name}: {state}** (deterministic): {reason}"
    if warn:
        line += " _Warnings_: " + "; ".join(f"{c.name}: {c.reason}" for c in warn)
    return line


def sample_section(verdicts: list[CaseVerdict]) -> list[str]:
    s = [v for v in verdicts if v.sample]
    if not s:
        return ["Not run: pass `--sample-run` with a run over the 37 sample requests.", ""]
    n = len(s)
    m_ok = sum(v.sample["metrics_ok"] for v in s)
    m_tot = sum(v.sample["metrics_total"] for v in s)
    recalls = [v.sample["evidence_recall"] for v in s if v.sample["evidence_recall"] is not None]
    fits = [v.sample["fits_budget"] for v in s if v.sample["fits_budget"] is not None]
    lines = ["| Measure | Match |", "|---|---:|",
             f"| Allocations (exact ad, scope and amount) | {sum(v.sample['allocations'] for v in s)}/{n} |",
             f"| Unallocated budget | {sum(v.sample['unallocated'] for v in s)}/{n} |",
             f"| Decision metrics (status, value to the cent, meets_limit) | {m_ok}/{m_tot} |",
             f"| Analyzed comparison ids | {sum(v.sample['comparisons'] for v in s)}/{n} |",
             f"| Proposed test present when expected | {sum(v.sample['proposed_test'] for v in s)}/{n} |",
             f"| Test fits_budget agrees (where priced) | {sum(fits)}/{len(fits)} |",
             f"| Evidence recall (mean share of expected source ids cited) | "
             f"{(sum(recalls) / len(recalls) * 100 if recalls else 0):.1f}% |",
             f"| Evaluator verdict PASS | {sum(v.verdict == 'PASS' for v in s)}/{n} |",
             f"| Mean quality score | {sum(v.quality or 0 for v in s) / n:.1f} |", ""]
    diffs = [v.case_id for v in s if not (v.sample["allocations"] and v.sample["unallocated"])]
    if diffs:
        lines += [f"Allocation differences: {', '.join(diffs)}", ""]
    return lines


def render_evaluation(verdicts: list[CaseVerdict], run_name: str, sample_verdicts: list[CaseVerdict] | None,
                      file_problems: list[str] | None = None, cmp: dict | None = None, base_name: str = "",
                      judge_name: str = "disabled", calibration: list[CaseVerdict] | None = None) -> str:
    n = len(verdicts)
    vc = Counter(v.verdict for v in verdicts)
    sc = Counter(v.status for v in verdicts)
    fail_checks = Counter(c.name for v in verdicts for c in v.all_checks() if c.failed)
    warn_checks = Counter(c.name for v in verdicts for c in v.all_checks() if c.warned)

    def check_count(name):
        cs = [c for v in verdicts for c in v.all_checks() if c.name == name and c.ok is not None]
        return f"{sum(1 for c in cs if c.ok)}/{len(cs)}"

    scored = [v for v in verdicts if v.quality is not None]
    lines = ["# Evaluation report", "",
             f"Run evaluated: `{run_name}`. Cases: **{n}**. The evaluator is separate from the run-time verifier: it "
             "re-reads the submitted rows, the per-case traces and the raw dataset, and recomputes metrics at the "
             "cutoff, eligibility, caps, the secondary limit, test cost and budget arithmetic with its own code.", "",
             DETERMINISTIC_NOTE, "",
             f"Semantic model judge: **{judge_name}**"
             + (" (no case was model-judged)." if judge_name == "disabled" else "."), "",
             "## Overall", "", "| Verdict (compliance) | Cases |", "|---|---:|"]
    lines += [f"| {k} | {vc.get(k, 0)} |" for k in ("PASS", "FAIL", "ABSTAIN", "MISSING")]
    lines += ["", "| Dimension | pass | fail | n/a |", "|---|---:|---:|---:|"]
    for label, attr in (("Evidence", "evidence"), ("Reasoning", "reasoning"), ("Decision", "decision")):
        c = Counter(CaseVerdict.dim(getattr(v, attr)) for v in verdicts)
        lines.append(f"| {label} | {c.get('pass', 0)} | {c.get('fail', 0)} | {c.get('n/a', 0)} |")
    if scored:
        qs = sorted(v.quality for v in scored)
        bands = quality_bands(qs)
        lines += ["", "### Quality score (0-100, separate from compliance)", "",
                  f"Mean quality {sum(qs) / len(qs):.1f}; median {qs[len(qs) // 2]}; mean completeness "
                  f"{sum(v.completeness for v in scored) / len(scored):.1f}.", "",
                  "| Quality band | Cases |", "|---|---:|"]
        lines += [f"| {b} | {bands.get(b, 0)} |" for b in BANDS]
        dcat = Counter(re.sub(r"\b(?:delivery|ab-test|scope|ad)_\d+\b", "<id>", d[2].split(":")[0])
                       for v in scored for d in v.deductions if d[0] > 0)
        lines += ["", "Most frequent deductions: " + ", ".join(f"{k} ({c})" for k, c in dcat.most_common(8)), "",
                  f"Deduction weights (version {WEIGHTS_VERSION}, frozen): "
                  + ", ".join(f"{k} {w}" for k, w in FROZEN_WEIGHTS.items())
                  + ". Warnings deduct; informational notes (e.g. rationale_covers_limit) do not.", ""]
    lines += ["### How rows were produced", "", "| Path | Cases |", "|---|---:|"]
    lines += [f"| {k} | {sc[k]} |" for k in ("model", "model_retry", "fallback", "abstain", "missing", "unknown") if sc.get(k)]
    crashed = [v.case_id for v in verdicts if v.crashed]
    abst = [v.case_id for v in verdicts if v.status == "abstain"]
    refused = [v.case_id for v in verdicts if (v.failure or "").startswith(SAFETY_REFUSAL)]
    lines += ["", f"- Fallback rows: {sc.get('fallback', 0)}; abstentions: {len(abst)}"
              + (f" ({', '.join(abst)})" if abst else "") + f"; internal errors flagged: {len(crashed)}"
              + (f" ({', '.join(crashed)})" if crashed else "") + ".",
              f"- Safety-system refusals (deterministic fallback, request not retried): {len(refused)}"
              + (f" ({', '.join(refused)})" if refused else "") + ".", "",
              "### Output file", ""]
    lines += [f"- {p}" for p in file_problems] if file_problems else ["- Header, case id coverage and uniqueness: OK."]
    lines += ["", "### Compliance", "", "| Check | Passing |", "|---|---:|",
              f"| Budget arithmetic (allocated + unallocated = budget, no overspend) | {check_count('budget')} |",
              f"| Allocation validity: eligible scopes only | {check_count('eligibility')} |",
              f"| Allocation validity: scope caps and binding ad limits | {check_count('caps_and_limits')} |",
              f"| Secondary limit met on every funded line | {check_count('secondary_limit')} |",
              f"| Case constraints respected (cases with constraints) | {check_count('constraints')} |",
              f"| Evidence ids exist, belong to the case, on or before the cutoff | {check_count('refs_in_case')} / "
              f"{check_count('refs_before_cutoff')} |",
              f"| Claims cite ids the agent retrieved | {check_count('claims_cite_ledger')} |",
              f"| Numbers trace to retrieved values or one calculation | {check_count('numbers_traceable')} |",
              f"| Metrics match independent recomputation | {check_count('metrics_recomputed')} |",
              f"| Proposed test design (arms, held fixed, decision rule) | {check_count('test_design')} |",
              f"| Proposed test cost and timing (where priced) | {check_count('test_cost')} |", ""]
    if fail_checks:
        lines += ["Failing checks: " + ", ".join(f"{k} ({c})" for k, c in fail_checks.most_common()), ""]
    if warn_checks:
        lines += ["Warnings: " + ", ".join(f"{k} ({c})" for k, c in warn_checks.most_common()), ""]
    lines += ["## Comparison with baseline", ""]
    lines += comparison_section(cmp, base_name) if cmp else ["No baseline given.", ""]
    lines += ["## Sample-match scoring (37 worked examples)", ""] + sample_section(sample_verdicts or [])
    lines += ["## Quality-score calibration on the official worked examples", ""]
    lines += calibration_section(calibration) if calibration else ["Not run.", ""]
    lines += ["## Request-text constraints", ""] + request_constraint_section(verdicts) + [""]
    lines += ["## Known limitations", ""] + limitations_section(verdicts, judge_name)
    lines += ["## Per-case verdicts", ""]
    for v in verdicts:
        q = f" · quality {v.quality} · completeness {v.completeness}" if v.quality is not None else ""
        lines += [f"### {v.case_id}: {v.verdict}{q}", ""]
        if v.status == "missing":
            lines += ["- No output row.", ""]
            continue
        lines += [f"- Steps: {v.steps or 'no trace'}"]
        if v.failure:
            lines.append(f"- Path note: {v.failure}")
        lines += [_dim_line("Evidence", v.evidence), _dim_line("Reasoning", v.reasoning),
                  _dim_line("Decision", v.decision)]
        ded = [f"-{d[0]} {d[2]}" for d in v.deductions if d[0] > 0] + [d[2] for d in v.deductions if d[0] == 0]
        if ded:
            lines.append("- Quality deductions: " + "; ".join(ded))
        if v.semantic:
            lines.append("- **Model-judged (semantic)**: " + "; ".join(
                f"{s['kind']} {s['verdict']}" + (f", answers question: {s['answers_question']}"
                                                  if s["answers_question"] is not None else "")
                + f" ({s['judged_by']}): {s['reason']}" for s in v.semantic))
        else:
            lines.append("- Model-judged (semantic): not judged.")
        lines.append("")
    return "\n".join(lines)


BASELINE_NOTE = ("The deterministic no-LLM baseline (`runs/stepb-nollm-scored2`, saved in "
                 "`code/evaluation/baseline/`) scores a mean quality of 91.9 with 332 of 500 cases at 100.")


def request_constraint_section(verdicts: list[CaseVerdict]) -> list[str]:
    """Compliance findings for constraints stated in the request text (never a quality adjustment)."""
    rc = [v for v in verdicts if v.request_constraints]
    parsed = Counter(c["kind"] for v in rc for c in v.request_constraints["parsed"])
    bad = [v for v in rc if v.request_constraints["violations"]]
    unchecked = Counter(t for v in rc for t in v.request_constraints["unchecked_templates"])
    lines = ["Parsed from the request text by the evaluator itself (evaluation/request_constraints.py), so rows "
             "are checked whether or not the agent extracted the constraint. A violation fails the Decision "
             "dimension; it does not change the quality score.", "",
             "| Constraint | cases with it | violated |", "|---|---:|---:|"]
    for k in ("shared_cap", "at_most_one", "stated_amount"):
        nb = sum(1 for v in bad for c in v.request_constraints["parsed"] if c["kind"] == k
                 and any(x.startswith({"shared_cap": "shared cap", "at_most_one": "request allows one",
                                       "stated_amount": "total "}[k]) for x in v.request_constraints["violations"]))
        lines.append(f"| {k} | {parsed.get(k, 0)} | {nb} |")
    if bad:
        lines += ["", f"Rows violating a request-text constraint ({len(bad)}):", ""]
        lines += [f"- {v.case_id} ({v.status}): {'; '.join(v.request_constraints['violations'])}" for v in bad[:60]]
    if unchecked:
        lines += ["", "Request templates not checked deterministically (not allocation caps): "
                  + ", ".join(f"{k} ({n})" for k, n in unchecked.most_common()) + "."]
    return lines


def limitations_section(verdicts: list[CaseVerdict], judge_name: str) -> list[str]:
    scored = [v.quality for v in verdicts if v.quality is not None]
    at100 = sum(q == 100 for q in scored)
    mean = sum(scored) / len(scored) if scored else 0.0
    judged = sum(1 for v in verdicts if v.semantic)
    return [
        f"- **Ceiling effect of the deterministic quality score.** In this run {at100} of {len(scored)} scored cases "
        f"reach 100 (mean {mean:.1f}). {BASELINE_NOTE} The score measures completeness (justified tests and "
        "creative recommendations present, comparisons used, named deliveries cited) and traceability; once those "
        "are present it has little room left to show improvement, and it **cannot distinguish a templated fallback "
        "rationale from a genuinely well-reasoned, case-specific explanation**, judge whether creative claims follow "
        "from the evidence, or tell whether a proposed test answers the client's question.",
        f"- **Semantic quality is only measured by the optional model judge.** Judge in this report: {judge_name}; "
        f"cases model-judged: {judged}. The Step D proposal (PLAN_orchestrator.md section 12) is to judge a fixed, "
        "stratified sample of 20 cases (code/evaluation/judge_sample.json, chosen from the baseline before any "
        "agent output existed) in both the baseline and the agent run with gpt-6-luna, assessing rationale, creative "
        "claims and proposed tests. Judge results are reported separately and never change deterministic verdicts "
        "or scores.",
        "- **Self-evaluation bias in the semantic judge.** The judge model (gpt-6-luna) is the model that wrote the "
        "agent run, and models can favour their own style of output. The judge therefore scores both runs blind "
        "(evaluation/blind_judge.py: items from both runs shuffled under opaque ids, provenance notes removed, the "
        "run mapping kept in a separate file and joined only after scoring). Blinding hides the label, not the "
        "writing style, so a judged advantage for the agent run may be overstated.",
        "- **Pattern-based justification.** Whether a test or creative recommendation is justified is decided from "
        "the request wording; it agrees with all 37 worked examples, but the extra scored-set request families rest "
        "on a manual review rather than worked examples.",
        "- **Reference check for the objective.** The objective check compares the plan with the deterministic "
        "allocator's ranking; a shared error in that ranking would not be caught here (the allocator itself is "
        "validated on the 37 worked examples, 37/37).",
        "- **Weights are fixed.** Deduction weights are version-frozen before any model output (DECISIONS.md) and "
        "are not tuned on model results; their point values remain a judgement.",
        "",
        "### Evaluator findings that changed the agent", "",
        "- Rounding: the evaluator showed that every tie in the worked examples rounds to the even cent; the agent "
        "rounded half up. Fixed in the agent (12 of 500 scored rows changed, no allocations).",
        "- Verifier gap: the evaluator required each funded line to cite its own delivery or report records, but the "
        "run-time verifier did not, so a model row could pass verification and fail evaluation. The verifier now "
        "enforces the rule (a model gets it as retry feedback); deterministic rows were unchanged.",
        "",
        "### Evaluator defect corrected after the final run", "",
        "- Media-path parsing: six ads list several image files in media_path separated by newlines. The agent's "
        "tools split on lines, but the evaluator split on \";\" only, so citations of individual images the agent "
        "had inspected were reported as unknown ids and unsupported creative claims. In the final scored run this "
        "failed case_303 (refs_exist, creative_claims_supported) and case_513 (creative_claims_supported). The "
        "evaluator now accepts newline, CRLF, semicolon and mixed lists (evaluation/checks.py media_paths). Only "
        "evaluator code changed; the agent code and every output row are byte-identical to the frozen run, and the "
        "evaluation made with the frozen evaluator is kept beside this one (evaluation/ vs evaluation-corrected/).",
        ""]


def prior_section(verdicts: list[CaseVerdict], prior_path: Path, label: str) -> list[str]:
    """This evaluation beside an earlier one of the same run; the earlier figures are reported as historical."""
    prior = {c["case_id"]: c for c in json.loads(prior_path.read_text(encoding="utf-8"))["cases"]}
    now = {v.case_id: v.to_json() for v in verdicts}
    ids = [k for k in now if k in prior]

    def summary(d):
        vc = Counter(d[k]["verdict"] for k in ids)
        return (f"{vc.get('PASS', 0)} PASS, {vc.get('FAIL', 0)} FAIL; mean quality "
                f"{statistics.mean(d[k]['quality'] for k in ids):.2f}")
    changed = [k for k in ids if (now[k]["verdict"], now[k]["quality"]) != (prior[k]["verdict"], prior[k]["quality"])]
    lines = ["## Current result and historical result", "",
             f"- **Current (this evaluator): {summary(now)}.**",
             f"- Historical ({label}, `{prior_path.parent.name}/{prior_path.name}`): {summary(prior)}.",
             f"- Cases that differ: {len(changed)}" + (": " + "; ".join(
                 f"{k} {prior[k]['verdict']} {prior[k]['quality']} -> {now[k]['verdict']} {now[k]['quality']}"
                 for k in changed) if changed else "") + ".",
             "- The run's rows are the same in both; only the evaluator differs (see \"Evaluator defect corrected "
             "after the final run\" below)."]
    return lines


def results_json(verdicts: list[CaseVerdict], run_name: str, judge_name: str) -> dict:
    return {"run": run_name, "created": time.strftime("%Y-%m-%dT%H:%M:%S%z"), "judge": judge_name,
            "cases": [v.to_json() for v in verdicts]}


# ================================================================== main
def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--run-dir", required=True)
    ap.add_argument("--output", help="CSV to judge (default: from the run manifest)")
    ap.add_argument("--requests", default="scored", help="scored | samples | path")
    ap.add_argument("--sample-run")
    ap.add_argument("--baseline", help="run directory or results.json to compare against")
    ap.add_argument("--save-baseline", help="directory to save this evaluation as a baseline")
    ap.add_argument("--out-dir", default=str(EVAL_DIR))
    ap.add_argument("--judge-model", help="OPTIONAL paid semantic judge model (needs --judge-max-cases)")
    ap.add_argument("--judge-max-cases", type=int, default=0)
    ap.add_argument("--judge-cases", help="JSON file with case_ids to judge (e.g. code/evaluation/judge_sample.json)")
    ap.add_argument("--cases", nargs="+", help="evaluate only these case ids (partial run)")
    ap.add_argument("--partial", action="store_true",
                    help="evaluate only the cases that have a row in the run's output (partial run); cases the "
                         "run did not process are left out instead of counted as missing or worse")
    ap.add_argument("--prior-results", help="results.json of an earlier evaluation of the same run (e.g. by an "
                                            "earlier evaluator version), shown as a historical result")
    ap.add_argument("--prior-label", default="earlier evaluator", help="how to name --prior-results in the report")
    ap.add_argument("--log-level", default="ERROR")
    args = ap.parse_args(argv)
    setup_logging(args.log_level)

    run_dir = Path(args.run_dir).resolve()
    out_csv = Path(args.output) if args.output else run_output_path(run_dir)
    path = {"scored": DATASET_DIR / "marketing_requests.csv",
            "samples": DATASET_DIR / "sample_marketing_requests.csv"}.get(args.requests, Path(args.requests))
    requests = load_requests(path)
    ev = Evaluator(Dataset(DATASET_DIR))

    judge, judge_name = DisabledJudge(), "disabled"
    if args.judge_model or args.judge_max_cases:
        if not (args.judge_model and args.judge_max_cases > 0):
            ap.error("the semantic judge needs both --judge-model and --judge-max-cases N")
        from agent.llm import LLMClient, SpendLedger, UsageLog  # paid path: imported only when asked for
        from evaluation.judge import LLMJudge
        jdir = REPO_ROOT / "runs" / f"judge-{time.strftime('%Y%m%d-%H%M%S')}"
        judge = LLMJudge(LLMClient(args.judge_model, UsageLog(jdir / "usage.jsonl"), SpendLedger(),
                                   max_output_tokens=300))
        judge_name = f"{args.judge_model} on up to {args.judge_max_cases} cases"

    partial_note = ""
    if args.cases:
        unknown = sorted(set(args.cases) - {r.case_id for r in requests})
        if unknown:
            ap.error(f"case ids not in the request file: {unknown}")
        requests = [r for r in requests if r.case_id in set(args.cases)]
    rows, problems = read_output(out_csv, requests)
    recs, traces = load_run(run_dir)
    if args.partial:
        requests = [r for r in requests if r.case_id in rows]
        problems = [x for x in problems if "have no row" not in x]
        partial_note = f"Partial run: {len(requests)} cases evaluated (only those present in the output)."
    judge_cases = None
    if args.judge_cases:
        judge_cases = set(json.loads(Path(args.judge_cases).read_text(encoding="utf-8"))["case_ids"])
    verdicts = evaluate_run(ev, requests, rows, recs, traces, judge=judge, judge_max=args.judge_max_cases,
                            judge_cases=judge_cases)

    sample_verdicts = None
    if args.sample_run:
        srun = Path(args.sample_run).resolve()
        sreqs = load_requests(DATASET_DIR / "sample_marketing_requests.csv")
        srows, _ = read_output(run_output_path(srun), sreqs)
        srecs, straces = load_run(srun)
        with (DATASET_DIR / "sample_output.csv").open(encoding="utf-8", newline="") as fh:
            expected = {r["case_id"]: r for r in csv.DictReader(fh)}
        sample_verdicts = evaluate_run(ev, sreqs, srows, srecs, straces, expected)

    cmp, base_name = None, ""
    if args.baseline:
        base_name, base_cases = load_baseline(args.baseline, ev, requests)
        cmp = compare([v.to_json() for v in verdicts], base_cases)

    cal = calibrate(ev)
    report = render_evaluation(verdicts, run_dir.name, sample_verdicts, problems, cmp, base_name, judge_name, cal)
    if partial_note:
        report = report.replace("\n", f"\n\n{partial_note}\n", 1)
    if args.prior_results:
        report = report.replace("\n", "\n\n" + "\n".join(prior_section(verdicts, Path(args.prior_results),
                                                                  args.prior_label)) + "\n", 1)
    res = results_json(verdicts, run_dir.name, judge_name)
    res["calibration"] = [v.to_json() for v in cal]
    if cmp:
        res["comparison"] = {"baseline": base_name, **cmp}
    out_dir = Path(args.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / "evaluation.md").write_text(report + "\n", encoding="utf-8", newline="\n")
    (out_dir / "results.json").write_text(json.dumps(res, indent=1), encoding="utf-8", newline="\n")
    (out_dir / "usage_report.md").write_text(render_usage(run_dir, len(requests), REPO_ROOT / "runs") + "\n",
                                             encoding="utf-8", newline="\n")
    if args.save_baseline:
        bdir = Path(args.save_baseline)
        bdir.mkdir(parents=True, exist_ok=True)
        (bdir / "results.json").write_text(json.dumps(res, indent=1), encoding="utf-8", newline="\n")
        (bdir / "evaluation.md").write_text(report + "\n", encoding="utf-8", newline="\n")
    c = Counter(v.verdict for v in verdicts)
    scored = [v.quality for v in verdicts if v.quality is not None]
    print(json.dumps({"cases": len(verdicts), "verdicts": dict(c), "file_problems": problems,
                      "mean_quality": round(sum(scored) / len(scored), 1) if scored else None,
                      "quality_bands": {b: quality_bands(scored).get(b, 0) for b in BANDS},
                      "calibration_at_100": sum(v.quality == 100 for v in cal),
                      "sample_pass": (sum(v.verdict == "PASS" for v in sample_verdicts) if sample_verdicts else None),
                      "comparison": cmp["summary"] if cmp else None, "out_dir": str(out_dir)}, indent=1))
    return 0 if not c.get("FAIL") and not c.get("MISSING") and not problems else 1


if __name__ == "__main__":
    sys.exit(main())

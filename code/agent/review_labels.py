"""Impact analysis for the regex / LLM label cross-check (no model calls).

For every string where the LLM label differs from the regex label (matched or default), find the
cases whose scopes show the string at their as_of, then re-run the deterministic allocation with
ONLY that string's label flipped and record which cases change (allocation, or metrics only).
Used to write cache/label_review.md; never changes labels itself.
"""
from __future__ import annotations

import contextlib
import json
from collections import defaultdict
from typing import Any, Iterator

from . import rules
from .allocator import allocate
from .analysis import analyse_case
from .config import DATASET_DIR
from .data import Dataset, Request, load_requests

_ORIG_LIMIT, _ORIG_DEF = rules.classify_limit, rules.classify_definition


@contextlib.contextmanager
def forced_labels(limit: dict[str, str], definition: dict[str, str]) -> Iterator[None]:
    """Temporarily force labels for exact (stripped) strings, matched or not."""
    def cl(reason):
        lab = limit.get((reason or "").strip())
        if lab is None:
            return _ORIG_LIMIT(reason)
        if lab == rules.LIMIT_FINANCE:      # cannot apply finance terms without a parsed contribution
            return _ORIG_LIMIT(reason)
        return rules.LimitRule(lab)

    def cd(defn):
        lab = definition.get((defn or "").strip())
        return _ORIG_DEF(defn) if lab is None else lab

    rules.classify_limit, rules.classify_definition = cl, cd
    try:
        yield
    finally:
        rules.classify_limit, rules.classify_definition = _ORIG_LIMIT, _ORIG_DEF


def _signature(ds: Dataset, req: Request) -> tuple[Any, Any]:
    ca = analyse_case(ds, req)
    alloc = tuple(sorted((a["ad_variant_id"], a["scope"]["scope_id"], a["allocation_usd"]) for a in ca.allocations_json()))
    metrics = json.dumps([ca.decision_metrics(), ca.test_cost], sort_keys=True, default=str)
    return (alloc, round(ca.allocation.unallocated, 2)), metrics


def visible_cases(ds: Dataset, reqs: list[Request]) -> dict[tuple[str, str], set[str]]:
    """(family, text) -> case_ids where the string is visible in the case's scopes at as_of."""
    out: dict[tuple[str, str], set[str]] = defaultdict(set)
    for req in reqs:
        for scope in ds.case_scopes(req.case_id):
            sid = scope["scope_id"]
            for lim in ds.scope_limits(sid):
                if lim["reported_on"] <= req.as_of:
                    out[("limit", (lim["reason"] or "").strip())].add(req.case_id)
            for d in ds.scope_deliveries(sid, req.as_of):
                for o in ds.outcome_history(d["delivery_id"], req.success_event, req.as_of):
                    out[("definition", (o.get("measurement_definition") or "").strip())].add(req.case_id)
    return out


def analyse(items: list[dict]) -> dict[str, Any]:
    ds = Dataset(DATASET_DIR)
    scored = load_requests(DATASET_DIR / "marketing_requests.csv")
    samples = load_requests(DATASET_DIR / "sample_marketing_requests.csv")
    by_id = {r.case_id: r for r in scored + samples}
    sample_ids = {r.case_id for r in samples}
    vis = visible_cases(ds, scored + samples)
    flagged = [e for e in items if e.get("llm_label") and e["llm_label"] != e["regex_label"]]
    base_cache: dict[str, tuple] = {}
    results = []
    for e in flagged:
        key = (e["family"], e["text"])
        cases = sorted(vis.get(key, set()))
        # the label each side would give; compare regex label vs LLM label for this one string
        regex_force = {e["text"]: e["regex_label"]}
        llm_force = {e["text"]: e["llm_label"]}
        alloc_changed, metrics_changed = [], []
        for cid in cases:
            req = by_id[cid]
            with forced_labels(regex_force if e["family"] == "limit" else {},
                               regex_force if e["family"] == "definition" else {}):
                a0, m0 = _signature(ds, req)
            with forced_labels(llm_force if e["family"] == "limit" else {},
                               llm_force if e["family"] == "definition" else {}):
                a1, m1 = _signature(ds, req)
            if a0 != a1:
                alloc_changed.append(cid)
            elif m0 != m1:
                metrics_changed.append(cid)
        results.append({**{k: e.get(k) for k in ("family", "text", "regex_label", "regex_pattern", "llm_label",
                                                 "llm_reason", "final_label", "final_source")},
                        "visible_scored": [c for c in cases if c not in sample_ids],
                        "visible_samples": [c for c in cases if c in sample_ids],
                        "alloc_changed": alloc_changed, "metrics_changed": metrics_changed})
    return {"flagged": results, "n_items": len(items)}


def build_review(data: dict, assessments: dict[str, dict] | None = None, preface: str = "") -> str:
    """Markdown review. assessments: text -> {"verdict", "why"} written by a human/agent reviewer."""
    items = data.get("items", [])
    res = analyse(items)
    assessments = assessments or {}
    lines = ["# Label review: regex vs LLM cross-check", "",
             f"Model: {data.get('model')}. Unique strings: {len(items)}. "
             "Final label rule: the regex label is final for every string (matched pattern or deterministic default). "
             "LLM labels are review signals only, pending human approval.", "",
             "Impact = cases where the string is visible in a case scope at its as_of; *alloc changed* = the "
             "deterministic allocation differs when only this string's label is flipped between the regex and "
             "the LLM label; *metrics only* = allocation same, decision metrics or test-cost terms differ.", ""]
    flagged = res["flagged"]
    vis = [r for r in flagged if r["visible_scored"] or r["visible_samples"]]
    chg = sorted({c for r in flagged for c in r["alloc_changed"] + r["metrics_changed"]})
    lines += ["## Summary", "",
              f"- Strings where the LLM label differs from the regex label: {len(flagged)} "
              f"({sum(1 for r in flagged if r['regex_pattern'])} with a matched pattern, "
              f"{sum(1 for r in flagged if not r['regex_pattern'])} unmatched).",
              f"- Of these, visible in at least one case scope at its as_of: {len(vis)}; "
              f"never visible (no possible impact): {len(flagged) - len(vis)}.",
              f"- Cases whose result changes when a flagged string is flipped: {', '.join(chg) or 'none'}.", ""]
    if preface:
        lines += [preface.strip(), ""]
    from collections import Counter
    cnt = Counter((e["family"], e["final_source"], e["final_label"]) for e in items)
    lines += ["## Final label counts", "", "| family | source | label | strings |", "|---|---|---|---|"]
    lines += [f"| {f} | {s} | {l} | {n} |" for (f, s, l), n in sorted(cnt.items())]
    lines += ["", f"Unmatched strings (no regex pattern): {sum(1 for e in items if e['regex_pattern'] is None)}; "
                  f"of which the LLM agrees with the regex default: "
                  f"{sum(1 for e in items if e['regex_pattern'] is None and e.get('agree'))}.", ""]
    for title, sel in (("Disagreements where a regex pattern matched",
                        lambda r: r["regex_pattern"] is not None),
                       ("Unmatched strings where the LLM label differs from the regex default",
                        lambda r: r["regex_pattern"] is None)):  # noqa: E501
        rows = [r for r in res["flagged"] if sel(r)]
        lines += [f"## {title} ({len(rows)})", ""]
        for i, r in enumerate(rows, 1):
            a = assessments.get(r["text"], {})
            lines += [f"### {r['family']} {i}", "", f"> {r['text']}", "",
                      f"- regex: **{r['regex_label']}**" + (f" (pattern `{r['regex_pattern']}`)" if r['regex_pattern'] else " (no pattern; default)"),
                      f"- LLM: **{r['llm_label']}** - {r['llm_reason']}",
                      f"- final: {r['final_label']} ({r['final_source']}; LLM label is a review signal only)",
                      f"- visible in {len(r['visible_scored'])} scored cases"
                      + (f" and samples {', '.join(r['visible_samples'])}" if r['visible_samples'] else ""),
                      f"- alloc changed if flipped: {', '.join(r['alloc_changed']) or 'none'}",
                      f"- metrics only: {', '.join(r['metrics_changed']) or 'none'}"]
            if a:
                lines.append(f"- assessment: **{a['verdict']}** - {a['why']}")
            lines.append("")
    unmatched_agree = [e for e in items if e["regex_pattern"] is None and e.get("agree")]
    lines += [f"## Unmatched strings where the LLM agrees with the regex default ({len(unmatched_agree)})", ""]
    lines += [f"- {e['family']} / {e['regex_label']}: {e['text']}" for e in unmatched_agree]
    return "\n".join(lines) + "\n"


def main() -> int:  # quick JSON dump for review work
    from .precompute import LABEL_CACHE, _load
    print(json.dumps(analyse(_load(LABEL_CACHE, {"items": []})["items"]), indent=1, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

"""Deterministic fallback row and abstain row.

The fallback calls the same tools the model would (so its ledger is real and
the verifier can check it), allocates with any constraints already accepted for
the case, and writes templated text. The abstain row is the last resort: no
allocation, full budget unallocated, and a rationale naming the failure.
"""
from __future__ import annotations

import json
import logging

from . import rules
from .analysis import analyse_case, fmt_usd, to_csv_row
from .tools import CaseContext, dispatch

log = logging.getLogger(__name__)


def gather_evidence(ctx: CaseContext) -> None:
    """Retrieve everything the deterministic plan cites (no model involved)."""
    cid = ctx.req.case_id
    dispatch(ctx, "get_request", {"case_id": cid})
    dispatch(ctx, "get_brief", {"campaign_id": ctx.req.campaign_id})
    dispatch(ctx, "get_scopes", {"case_id": cid})
    for sid in sorted(ctx.scopes):
        dispatch(ctx, "query_performance", {"scope_id": sid})
    if ctx.comparisons:
        dispatch(ctx, "get_ab_tests", {"case_id": cid})
    for c in ctx.constraints.of("reference_delivery"):
        dispatch(ctx, "query_performance", {"delivery_id": c.data["delivery_id"]})


def fallback_row(ctx: CaseContext, reason: str) -> dict[str, str]:
    gather_evidence(ctx)
    res = dispatch(ctx, "run_allocator", {"case_id": ctx.req.case_id})
    if "error" in res:
        raise RuntimeError(f"run_allocator failed in fallback: {res['error']}")
    terms = rules.test_terms([ctx.req.question] + ctx.current_limit_texts, int(ctx.req.as_of[:4]))
    if terms.found:
        dispatch(ctx, "estimate_test_cost", {})
    analysis = analyse_case(ctx.ds, ctx.req, allocation=ctx.last_alloc)
    row = analysis.baseline_row()
    refs = [r for r in json.loads(row["evidence_refs_json"]) if ctx.ledger.has_source(r["source_id"])]
    for c in ctx.constraints.of("reference_delivery"):
        if not any(r["source_id"] == c.data["delivery_id"] for r in refs):
            refs.append({"source_id": c.data["delivery_id"], "detail": f"Reference delivery named in the request ({c.data['use_for']})."})
    from .orchestrator import funded_line_refs   # local import: orchestrator imports this module
    refs = funded_line_refs(ctx, refs)
    text = row["rationale"]
    unsupported = ctx.constraints.of("unsupported")
    if unsupported:
        text += " Not supported by the automated plan: " + "; ".join(c.data["description"] for c in unsupported) + "."
    text += f" (Deterministic fallback plan: {reason}.)"
    parsed = {k: json.loads(row[k]) for k in row if k.endswith("_json")}
    from .orchestrator import normalise_comparisons
    parsed["comparisons_json"] = normalise_comparisons(ctx, parsed["comparisons_json"])
    return to_csv_row(ctx.req.case_id, parsed["allocations_json"], float(row["unallocated_budget_usd"]),
                      parsed["decision_metrics_json"], parsed["creative_recommendations_json"],
                      parsed["comparisons_json"], refs, text)


def abstain_row(ctx: CaseContext, failure: str) -> dict[str, str]:
    budget = ctx.req.budget_usd
    text = (f"ABSTAIN: no verified plan could be produced for this case ({failure}). "
            f"The full {fmt_usd(budget)} budget is left unallocated pending manual review.")
    return to_csv_row(ctx.req.case_id, [], budget, [], [], [], [], text)

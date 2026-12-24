"""Assemble the deterministic analysis of one request.

``analyse_case`` produces everything that can be computed without a language
model: allocations, decision metrics, completed A/B results, video segment
engagement, proposed-test pricing and evidence references. ``baseline_row``
turns it into a complete, contract-valid output row with templated text so the
pipeline works (and can be evaluated) even with no model calls at all.
"""
from __future__ import annotations

import json
import logging
from dataclasses import dataclass, field
from typing import Any

from . import rules
from .allocator import AllocationResult, allocate
from .comparisons import (ComparisonResult, analyse_comparison, case_comparison_ids,
                          segment_summary, test_feasibility)
from .data import Dataset, Request
from .metrics import Candidate, r2

log = logging.getLogger(__name__)

OUTPUT_COLUMNS = (
    "case_id", "allocations_json", "unallocated_budget_usd", "decision_metrics_json",
    "creative_recommendations_json", "comparisons_json", "evidence_refs_json", "rationale",
)

_METRIC_LABEL = {
    "cost_per_outcome": "cost per qualifying outcome",
    "net_value": "net contribution",
    "max_confirmed_outcomes": "confirmed qualifying outcomes",
}


def fmt_usd(x: float | None) -> str:
    if x is None:
        return "n/a"
    x = r2(x)
    return f"${x:,.0f}" if float(x).is_integer() else f"${x:,.2f}"


def fmt_pct(x: float | None) -> str:
    return "n/a" if x is None else f"{r2(x):g}%"


@dataclass
class CaseAnalysis:
    request: Request
    brief_path: str | None
    allocation: AllocationResult
    comparisons: list[ComparisonResult]
    segments: dict[str, list[dict[str, Any]]]
    test_cost: dict[str, Any] | None
    warnings: list[str] = field(default_factory=list)

    # ---------------------------------------------------------- core outputs
    def eligible_candidates(self) -> list[Candidate]:
        return self.allocation.candidates(eligible_only=True)

    def decision_metrics(self) -> list[dict[str, Any]]:
        out = []
        for c in self.eligible_candidates():
            entry = c.to_decision_metric()
            proj = self.allocation.projections.get((c.ad_id, c.scope_id))
            if proj is not None:
                entry["projection"] = proj.to_json()
            block = c.block_reason()
            if block:
                entry["not_funded_reason"] = block
            out.append(entry)
        return out

    def allocations_json(self) -> list[dict[str, Any]]:
        return [a.to_json() for a in self.allocation.allocations]

    def analyzed_comparisons(self) -> list[dict[str, Any]]:
        out = []
        for comp in self.comparisons:
            if not comp.completed:
                continue
            out.append({
                "status": "analyzed",
                "comparison_id": comp.comparison_id,
                "arms": [a.arm_id for a in comp.arms],
                "varied": [comp.arms[0].changed_text.split(". ")[-1].rstrip(".")] if comp.arms else [],
                "held_fixed": [comp.arms[0].held_fixed_text.split(". ")[0].rstrip(".")] if comp.arms else [],
                "finding": self._finding(comp),
                "arm_results": [a.to_json() for a in comp.arms],
                "isolates_single_change": comp.isolates_single_change,
            })
        return out

    def _finding(self, comp: ComparisonResult) -> str:
        req = self.request
        parts = []
        for a in comp.arms:
            sec = (f"{req.secondary_metric} {fmt_pct(a.sec_rate_pct)} ({a.sec_num}/{a.sec_den})"
                   if a.sec_rate_pct is not None else f"{req.secondary_metric} {a.sec_status}")
            verdict = {True: "meets", False: "misses", None: "cannot be checked against"}[a.meets_limit]
            parts.append(f"{a.arm_id} ({', '.join(a.ad_ids)}): {fmt_usd(a.spend_usd)} spend, "
                         f"{a.outcomes if a.outcomes is not None else a.outcome_status} outcomes, "
                         f"{fmt_usd(a.cost_per_outcome)} per outcome; {sec} {verdict} the "
                         f"{req.secondary_operator}{req.secondary_limit_pct:g}% limit")
        win = comp.winner()
        tail = f" Best arm within the limit: {win}." if win else " No arm both settled and met the limit."
        if not comp.isolates_single_change:
            tail += " More than one element changed, so credit applies to the full ad, not one element."
        return "; ".join(parts) + "." + tail

    def evidence_refs(self) -> list[dict[str, str]]:
        req, refs, seen = self.request, [], set()

        def add(source_id: str | None, detail: str) -> None:
            if source_id and source_id not in seen:
                seen.add(source_id)
                refs.append({"source_id": source_id, "detail": detail})

        add(req.case_id, f"Budget {fmt_usd(req.budget_usd)}, objective {req.objective}, "
                         f"{req.secondary_metric} {req.secondary_operator} {req.secondary_limit_pct:g}%, "
                         f"evidence cutoff {req.as_of}.")
        for state in self.allocation.scopes:
            s = state.scope
            where = f"{s['region'] or s['country']} {s['channel']} {s['os'] or ''}".strip()
            if s["eligible"] != 1:
                add(s["scope_id"], f"{where}: not eligible for this request.")
                continue
            cap = "no scope cap" if s["max_spend_usd"] is None else f"spend cap {fmt_usd(s['max_spend_usd'])}"
            add(s["scope_id"], f"{where}: eligible, {cap}.")
            for ad_id, lim in state.ad_limits.items():
                add(lim.limit["limit_id"], f"{ad_id} in {s['scope_id']}: {lim.rule.kind.replace('_', ' ')} "
                                           f"of {fmt_usd(lim.limit['max_spend_usd'])}.")
            for c in state.candidates:
                for o in c.outcomes:
                    if o.report:
                        cnt = o.count if o.count is not None else f"pending until {o.settles_on}"
                        add(o.report["report_id"], f"{c.ad_id} in {c.scope_id}: {cnt} {req.success_event} "
                                                   f"(reported {o.report['reported_on']}).")
                for sr in c.secondaries:
                    if sr.report:
                        val = (f"{sr.numerator} of {sr.denominator}" if sr.numerator is not None
                               else f"pending until {sr.settles_on}")
                        add(sr.report["report_id"], f"{c.ad_id} in {c.scope_id}: {req.secondary_metric} {val}.")
        for a in self.allocation.allocations:
            for d in a.candidate.deliveries:
                add(d["delivery_id"], f"{a.ad_id} ran in {a.scope_id} on {d['delivery_date']}: "
                                      f"{fmt_usd(d['spend_usd'])} spend, {d['impressions']} impressions, "
                                      f"{d['clicks']} clicks.")
        for comp in self.comparisons:
            if comp.completed:
                add(comp.comparison_id, f"Completed comparison reported {comp.reported_on}.")
        return refs

    # ------------------------------------------------------------ narrative
    def baseline_rationale(self) -> str:
        req, alloc = self.request, self.allocation
        label = _METRIC_LABEL.get(req.objective, req.objective)
        if not alloc.allocations:
            reasons = sorted({c.block_reason() or "no room" for c in self.eligible_candidates()})
            return (f"Hold the {fmt_usd(req.budget_usd)}: no eligible ad has a settled {label} and a settled "
                    f"{req.secondary_metric} within {req.secondary_operator}{req.secondary_limit_pct:g}% "
                    f"by {req.as_of} ({'; '.join(reasons) or 'no eligible placements'}).")
        lines = []
        for a in alloc.allocations:
            c = a.candidate
            lines.append(f"{a.ad_id} in {a.scope_id} with {fmt_usd(a.amount)} ({label} "
                         f"{fmt_usd(c.primary_value) if req.objective != 'max_confirmed_outcomes' else c.primary_value}, "
                         f"{req.secondary_metric} {fmt_pct(c.secondary_rate_pct)}; limited by {a.limited_by})")
        text = "Fund " + "; ".join(lines) + "."
        if alloc.unallocated > 0:
            text += f" Leave {fmt_usd(alloc.unallocated)} unallocated: no further eligible room is supported by settled evidence."
        return text

    def baseline_row(self) -> dict[str, str]:
        tests = []
        if self.test_cost is not None:
            tests.append({"status": "proposed", "comparison_id": None, "arms": ["current version", "edited version"],
                          "varied": [], "held_fixed": ["audience", "placement", "offer", "spend per arm"],
                          "decision_rule": "Switch only if the edit improves the primary metric and the "
                                           "secondary metric stays within its limit after both arms settle.",
                          **{k: self.test_cost[k] for k in ("estimated_cost_usd", "available_for_test_usd",
                                                            "fits_budget", "fits_deadline", "result_date")
                             if k in self.test_cost}})
        return to_csv_row(self.request.case_id, self.allocations_json(), self.allocation.unallocated,
                          self.decision_metrics(), [], self.analyzed_comparisons() + tests,
                          self.evidence_refs(), self.baseline_rationale())

    def facts(self) -> dict[str, Any]:
        """Compact JSON fact sheet for a narrative-writing model (no raw tables)."""
        req = self.request
        return {
            "case_id": req.case_id, "question": req.question, "as_of": req.as_of,
            "decision_deadline": req.decision_deadline, "budget_usd": req.budget_usd,
            "objective": req.objective, "success_event": req.success_event,
            "secondary": {"metric": req.secondary_metric, "operator": req.secondary_operator,
                          "limit_pct": req.secondary_limit_pct},
            "mode": self.allocation.mode,
            "allocations": self.allocations_json(),
            "unallocated_usd": self.allocation.unallocated,
            "candidates": self.decision_metrics(),
            "ineligible_scopes": [s.scope_id for s in self.allocation.scopes if s.scope["eligible"] != 1],
            "comparisons": [c.to_json() for c in self.comparisons],
            "video_segments": self.segments,
            "test_cost": self.test_cost,
            "notes": self.allocation.notes + self.warnings,
        }


def to_csv_row(case_id: str, allocations: list, unallocated: float, metrics: list, creative: list,
               comparisons: list, refs: list, rationale: str) -> dict[str, str]:
    dump = lambda v: json.dumps(v, ensure_ascii=False, separators=(",", ":"))  # noqa: E731
    un = r2(unallocated)
    return {
        "case_id": case_id,
        "allocations_json": dump(allocations),
        "unallocated_budget_usd": str(int(un)) if float(un).is_integer() else str(un),
        "decision_metrics_json": dump(metrics),
        "creative_recommendations_json": dump(creative),
        "comparisons_json": dump(comparisons),
        "evidence_refs_json": dump(refs),
        "rationale": " ".join(rationale.split()),
    }


def analyse_case(ds: Dataset, req: Request, allocation: AllocationResult | None = None) -> CaseAnalysis:
    """Deterministic analysis. Pass ``allocation`` to reuse a constrained run_allocator result."""
    warnings: list[str] = []
    if req.campaign_id not in ds.briefs:
        warnings.append(f"no brief found for {req.campaign_id}")
    allocation = allocation if allocation is not None else allocate(ds, req)
    comparisons = []
    for cid in case_comparison_ids(ds, req):
        try:
            comparisons.append(analyse_comparison(ds, req, cid))
        except Exception as exc:  # one bad comparison must not sink the case
            log.exception("%s: comparison %s failed", req.case_id, cid)
            warnings.append(f"comparison {cid} could not be analysed: {exc}")
    segments: dict[str, list[dict[str, Any]]] = {}
    for state in allocation.scopes:
        for c in state.candidates:
            for d in c.deliveries:
                seg = segment_summary(ds, d["delivery_id"], req.as_of)
                if seg:
                    segments[d["delivery_id"]] = seg
    # test terms may sit in the current (binding) ad-limit notes rather than the question
    limit_texts = [lim.limit["reason"] for state in allocation.scopes for lim in state.ad_limits.values()]
    test_cost = test_feasibility(req, allocation.unallocated, limit_texts)
    if rules.booking_mode(req.question).floor_projection and allocation.mode != "exclusive":
        warnings.append("question asks for floor projections outside exclusive booking mode")
    brief = ds.briefs.get(req.campaign_id)
    return CaseAnalysis(req, brief["path"] if brief else None, allocation, comparisons,
                        segments, test_cost, warnings)

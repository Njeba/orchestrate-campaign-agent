"""Completed A/B comparisons, video segment engagement and proposed-test feasibility."""
from __future__ import annotations

import logging
import math
import re
from dataclasses import dataclass, field
from datetime import date, timedelta
from typing import Any

from . import rules
from .data import Dataset, Request, Row
from .metrics import CONFIRMED, meets, r2, read_outcome, read_secondary

log = logging.getLogger(__name__)

# Phrases in ab_tests.assignment_method that mark a delivery as outside the randomized panel.
_EXCLUDE_DELIVERY_PATTERNS = [r"^refill delivery", r"scope recorded separately"]
_MULTI_CHANGE_PATTERNS = [r"changed in both", r"\bboth\b.+\band\b.+changed", r"also changed",
                          r"several (elements|things) changed"]


@dataclass
class ArmResult:
    arm_id: str
    ad_ids: list[str]
    deliveries: list[str]            # deliveries pooled into the result
    excluded: list[tuple[str, str]]  # (delivery_id, reason)
    spend_usd: float
    outcomes: int | None
    outcome_status: str
    sec_num: int | None
    sec_den: int | None
    sec_status: str
    operator: str
    limit: float
    changed_text: str
    held_fixed_text: str
    report_ids: list[str] = field(default_factory=list)

    @property
    def cost_per_outcome(self) -> float | None:
        if self.outcome_status != CONFIRMED or not self.outcomes:
            return None
        return self.spend_usd / self.outcomes

    @property
    def sec_rate_pct(self) -> float | None:
        if self.sec_status != CONFIRMED or not self.sec_den:
            return None
        return 100.0 * self.sec_num / self.sec_den

    @property
    def meets_limit(self) -> bool | None:
        return meets(self.sec_rate_pct, self.operator, self.limit)

    def to_json(self) -> dict[str, Any]:
        return {
            "arm_id": self.arm_id,
            "ad_variant_ids": self.ad_ids,
            "deliveries": self.deliveries,
            "excluded_deliveries": [{"delivery_id": d, "reason": r} for d, r in self.excluded],
            "spend_usd": r2(self.spend_usd),
            "qualifying_outcomes": self.outcomes,
            "outcome_status": self.outcome_status,
            "cost_per_outcome": r2(self.cost_per_outcome),
            "secondary_numerator": self.sec_num,
            "secondary_denominator": self.sec_den,
            "secondary_rate_pct": r2(self.sec_rate_pct),
            "secondary_status": self.sec_status,
            "meets_limit": self.meets_limit,
        }


@dataclass
class ComparisonResult:
    comparison_id: str
    reported_on: str
    completed: bool
    arms: list[ArmResult]
    assignment_text: str
    isolates_single_change: bool

    def winner(self) -> str | None:
        """Arm with the best cost per outcome among arms that meet the limit."""
        ok = [a for a in self.arms if a.meets_limit and a.cost_per_outcome is not None]
        if not ok:
            return None
        return min(ok, key=lambda a: (a.cost_per_outcome, a.arm_id)).arm_id

    def to_json(self) -> dict[str, Any]:
        return {
            "comparison_id": self.comparison_id,
            "reported_on": self.reported_on,
            "completed_by_cutoff": self.completed,
            "isolates_single_change": self.isolates_single_change,
            "arms": [a.to_json() for a in self.arms],
            "winner_meeting_limit": self.winner(),
            "changed_text": self.arms[0].changed_text if self.arms else "",
            "held_fixed_text": self.arms[0].held_fixed_text if self.arms else "",
        }


def case_comparison_ids(ds: Dataset, req: Request) -> list[str]:
    ids: set[str] = set()
    for scope in ds.case_scopes(req.case_id):
        for d in ds.deliveries_by_scope.get(scope["scope_id"], []):
            for row in ds.ab_by_delivery.get(d["delivery_id"], []):
                ids.add(row["comparison_id"])
    return sorted(ids)


def _exclusion_reason(ds: Dataset, row: Row, main_scope: str | None) -> str | None:
    text = (row["assignment_method"] or "").strip().lower()
    if any(re.search(p, text) for p in _EXCLUDE_DELIVERY_PATTERNS):
        return "delivery outside the randomized panel (refill / separate scope)"
    d = ds.deliveries[row["delivery_id"]]
    scope = ds.scopes.get(d["scope_id"], {})
    if main_scope and d["scope_id"] != main_scope:
        return f"delivery ran in a different scope ({d['scope_id']})"
    if scope.get("eligible") == 0:
        return f"delivery scope {d['scope_id']} is not eligible"
    return None


def analyse_comparison(ds: Dataset, req: Request, comparison_id: str) -> ComparisonResult:
    rows = ds.ab_by_comparison.get(comparison_id, [])
    if not rows:
        raise KeyError(f"unknown comparison {comparison_id}")
    reported_on = max(r["reported_on"] for r in rows)
    arms: list[ArmResult] = []
    for arm_id in sorted({r["arm_id"] for r in rows}):
        arm_rows = sorted((r for r in rows if r["arm_id"] == arm_id), key=lambda r: r["delivery_id"])
        main_scope = None
        for r in arm_rows:  # the first in-panel delivery defines the arm's scope
            if not any(re.search(p, (r["assignment_method"] or "").lower()) for p in _EXCLUDE_DELIVERY_PATTERNS):
                main_scope = ds.deliveries[r["delivery_id"]]["scope_id"]
                break
        pooled, excluded, report_ids = [], [], []
        spend, outcomes, statuses = 0.0, 0, set()
        num, den, sec_statuses = 0, 0, set()
        for r in arm_rows:
            reason = _exclusion_reason(ds, r, main_scope)
            if reason:
                excluded.append((r["delivery_id"], reason))
                continue
            d = ds.deliveries[r["delivery_id"]]
            pooled.append(d["delivery_id"])
            spend += float(d["spend_usd"])
            o = read_outcome(ds, d["delivery_id"], req.success_event, req.as_of)
            statuses.add(o.status)
            if o.report:
                report_ids.append(o.report["report_id"])
            if o.count is not None:
                outcomes += o.count
            s = read_secondary(ds, d["delivery_id"], req.secondary_metric, req.as_of)
            sec_statuses.add(s.status)
            if s.report:
                report_ids.append(s.report["report_id"])
            if s.status == CONFIRMED:
                num += s.numerator
                den += s.denominator
        o_status = CONFIRMED if statuses == {CONFIRMED} else ("pending" if "pending" in statuses else "unavailable")
        s_status = CONFIRMED if sec_statuses == {CONFIRMED} else ("pending" if "pending" in sec_statuses else "unavailable")
        first = arm_rows[0]
        arms.append(ArmResult(
            arm_id=arm_id,
            ad_ids=sorted({ds.deliveries[r["delivery_id"]]["ad_id"] for r in arm_rows}),
            deliveries=pooled, excluded=excluded, spend_usd=spend,
            outcomes=outcomes if o_status == CONFIRMED else None, outcome_status=o_status,
            sec_num=num if s_status == CONFIRMED else None,
            sec_den=den if s_status == CONFIRMED else None, sec_status=s_status,
            operator=req.secondary_operator, limit=req.secondary_limit_pct,
            changed_text=first["changed_element"], held_fixed_text=first["held_fixed"],
            report_ids=report_ids,
        ))
    changed = " ".join(a.changed_text for a in arms).lower()
    single = not any(re.search(p, changed) for p in _MULTI_CHANGE_PATTERNS)
    return ComparisonResult(comparison_id, reported_on, reported_on <= req.as_of, arms,
                            rows[0]["assignment_method"], single)


# ----------------------------------------------------------- video segments
def fmt_ms(ms: int) -> str:
    """Format milliseconds as mm:ss, adding tenths when not a whole second."""
    minutes, rem = divmod(int(ms), 60000)
    seconds = rem / 1000
    if abs(seconds - round(seconds)) < 1e-9:
        return f"{minutes:02d}:{int(round(seconds)):02d}"
    return f"{minutes:02d}:{seconds:04.1f}"


def segment_summary(ds: Dataset, delivery_id: str, as_of: str) -> list[dict[str, Any]]:
    out = []
    for seg in ds.segments_by_delivery.get(delivery_id, []):
        if seg["reported_on"] > as_of:
            continue
        start = seg["playbacks_at_start"]
        out.append({
            "segment_report_id": seg["segment_report_id"],
            "delivery_id": delivery_id,
            "window": f"{fmt_ms(seg['segment_start_ms'])}–{fmt_ms(seg['segment_end_ms'])}",
            "start_ms": seg["segment_start_ms"],
            "end_ms": seg["segment_end_ms"],
            "playbacks_at_start": start,
            "playbacks_at_end": seg["playbacks_at_end"],
            "retention_pct": r2(100.0 * seg["playbacks_at_end"] / start) if start else None,
            "cta_clicks": seg["cta_clicks"],
            "cta_per_100_starts": r2(100.0 * seg["cta_clicks"] / start) if start else None,
        })
    return out


# ------------------------------------------------------- test feasibility
_RESULT_DEADLINE_RE = re.compile(
    r"(?:result deadline|report(?:s)? by|results? by|readout by|settle(?:s)? by|in time for|deadline)", re.IGNORECASE)


def result_deadline(question: str, year: int) -> str | None:
    """A date the request sets for the test result, if it names one."""
    for sentence in re.split(r"(?<=[.?!])\s+", question or ""):
        if _RESULT_DEADLINE_RE.search(sentence):
            d = rules._parse_date(sentence, year)
            if d:
                return d
    return None


def test_feasibility(req: Request, available_usd: float, limit_texts: list[str] | None = None,
                     arms: int = 2) -> dict[str, Any] | None:
    """Cost (and timing, when stated) of a proposed test; None when nothing prices a test.

    ``available_usd`` is the budget left after the recommended rollout. The
    estimate never changes ``unallocated_budget_usd``.
    """
    year = int(req.as_of[:4])
    terms = rules.test_terms([req.question] + list(limit_texts or []), year)
    if not terms.found:
        return None
    out: dict[str, Any] = {
        "per_arm_usd": terms.per_arm_usd,
        "arms": arms,
        "fees_usd": r2(terms.fees_usd),
        "available_for_test_usd": r2(available_usd),
        "terms_source": terms.source_text[:600],
    }
    if terms.has_alternatives:
        # fields parsed from different quotes must not be mixed: leave the choice to the planner
        out["needs_judgement"] = "several mutually exclusive test quotes; choose one and price it"
        return out
    if terms.per_arm_usd is not None:
        estimated = terms.per_arm_usd * arms + terms.fees_usd
        out.update(estimated_cost_usd=r2(estimated), fits_budget=estimated <= available_usd + 1e-9,
                   shortfall_usd=r2(max(0.0, estimated - available_usd)))
    if terms.required_per_arm is not None:
        out["required_per_arm"] = terms.required_per_arm
        if terms.available_per_arm is not None:
            out["available_per_arm"] = terms.available_per_arm
            out["fits_audience"] = terms.available_per_arm >= terms.required_per_arm
    if (terms.required_per_arm and terms.assign_per_arm_per_day and terms.review_days is not None
            and terms.start_date):
        delivery_days = math.ceil(terms.required_per_arm / terms.assign_per_arm_per_day)
        result_on = date.fromisoformat(terms.start_date) + timedelta(days=delivery_days + terms.review_days)
        out.update(start_date=terms.start_date, delivery_days=delivery_days, review_days=terms.review_days,
                   result_date=result_on.isoformat())
        deadline = result_deadline(req.question, year)
        if deadline:
            out["result_deadline"] = deadline
            out["fits_deadline"] = result_on.isoformat() <= deadline
    return out

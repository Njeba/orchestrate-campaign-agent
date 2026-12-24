"""Primary and secondary metric calculation per (scope, ad) at the request cutoff."""
from __future__ import annotations

import logging
from dataclasses import dataclass, field
from decimal import ROUND_HALF_EVEN, Decimal
from typing import Any

from . import rules
from .data import Dataset, Request, Row

log = logging.getLogger(__name__)

CONFIRMED = "confirmed"
PENDING = "pending"
UNAVAILABLE = "unavailable"


def r2(x: float | None) -> float | None:
    """Round to 2 decimals, ties to even, on the shortest decimal form of x.

    The worked examples settle the convention: every exact tie in sample_output.csv rounds to the
    even cent (5.125 -> 5.12, 4.625 -> 4.62, 3.125 -> 3.12); none rounds half up.
    """
    if x is None:
        return None
    return float(Decimal(repr(float(x))).quantize(Decimal("0.01"), rounding=ROUND_HALF_EVEN))


def meets(value: float | None, operator: str, limit: float) -> bool | None:
    """Compare the unrounded rate with the limit (small epsilon for float noise)."""
    if value is None:
        return None
    if operator == "<=":
        return value <= limit + 1e-9
    if operator == ">=":
        return value >= limit - 1e-9
    raise ValueError(f"unsupported operator {operator!r}")


@dataclass
class OutcomeReading:
    status: str
    count: int | None
    report: Row | None
    skipped: list[Row] = field(default_factory=list)  # proxy reports ignored
    settles_on: str | None = None


@dataclass
class SecondaryReading:
    status: str
    numerator: int | None
    denominator: int | None
    report: Row | None
    settles_on: str | None = None

    @property
    def rate_pct(self) -> float | None:
        if self.status != CONFIRMED or not self.denominator:
            return None
        return 100.0 * self.numerator / self.denominator


def read_outcome(ds: Dataset, delivery_id: str, event: str, as_of: str) -> OutcomeReading:
    history = ds.outcome_history(delivery_id, event, as_of)
    skipped: list[Row] = []
    for rep in reversed(history):  # latest visible report first
        kind = rules.classify_definition(rep.get("measurement_definition"))
        if kind == rules.DEF_PROXY:
            skipped.append(rep)
            continue
        if rep["count"] is None:
            return OutcomeReading(PENDING, None, rep, skipped, rep.get("settles_on"))
        return OutcomeReading(CONFIRMED, int(rep["count"]), rep, skipped)
    return OutcomeReading(UNAVAILABLE, None, None, skipped)


def read_secondary(ds: Dataset, delivery_id: str, metric: str, as_of: str) -> SecondaryReading:
    history = ds.secondary_history(delivery_id, metric, as_of)
    if not history:
        return SecondaryReading(UNAVAILABLE, None, None, None)
    rep = history[-1]
    if rep["numerator"] is None:
        return SecondaryReading(PENDING, None, rep["denominator"], rep, rep.get("settles_on"))
    if not rep["denominator"]:
        return SecondaryReading(UNAVAILABLE, rep["numerator"], rep["denominator"], rep)
    return SecondaryReading(CONFIRMED, int(rep["numerator"]), int(rep["denominator"]), rep)


@dataclass
class Candidate:
    """Everything known about one ad in one scope at the cutoff."""

    case_id: str
    scope: Row
    ad_id: str
    deliveries: list[Row]
    outcomes: list[OutcomeReading]
    secondaries: list[SecondaryReading]
    objective: str
    secondary_metric: str
    operator: str
    limit: float
    unit_value_usd: float | None = None
    unit_value_source: str | None = None

    # ------------------------------------------------------------ aggregates
    @property
    def scope_id(self) -> str:
        return self.scope["scope_id"]

    @property
    def spend_usd(self) -> float:
        return float(sum(d["spend_usd"] for d in self.deliveries))

    @property
    def outcome_status(self) -> str:
        statuses = {o.status for o in self.outcomes}
        if not statuses or statuses == {UNAVAILABLE}:
            return UNAVAILABLE
        if PENDING in statuses or UNAVAILABLE in statuses:
            return PENDING if PENDING in statuses else UNAVAILABLE
        return CONFIRMED

    @property
    def qualifying_outcomes(self) -> int | None:
        if self.outcome_status != CONFIRMED:
            return None
        return sum(o.count for o in self.outcomes)

    @property
    def secondary_status(self) -> str:
        statuses = {s.status for s in self.secondaries}
        if not statuses:
            return UNAVAILABLE
        if statuses == {CONFIRMED}:
            return CONFIRMED
        return PENDING if PENDING in statuses else UNAVAILABLE

    @property
    def secondary_counts(self) -> tuple[int | None, int | None]:
        if self.secondary_status != CONFIRMED:
            den = [s.denominator for s in self.secondaries if s.denominator is not None]
            return None, (sum(den) if den else None)
        return (sum(s.numerator for s in self.secondaries),
                sum(s.denominator for s in self.secondaries))

    @property
    def secondary_rate_pct(self) -> float | None:
        num, den = self.secondary_counts
        if num is None or not den:
            return None
        return 100.0 * num / den

    @property
    def meets_limit(self) -> bool | None:
        return meets(self.secondary_rate_pct, self.operator, self.limit)

    # --------------------------------------------------------------- primary
    @property
    def net_value_usd(self) -> float | None:
        n = self.qualifying_outcomes
        if n is None or self.unit_value_usd is None:
            return None
        return n * self.unit_value_usd - self.spend_usd

    @property
    def primary_value(self) -> float | None:
        n = self.qualifying_outcomes
        if n is None:
            return None
        if self.objective == "cost_per_outcome":
            return self.spend_usd / n if n > 0 else None
        if self.objective == "net_value":
            return self.net_value_usd
        if self.objective == "max_confirmed_outcomes":
            return float(n)
        log.warning("%s: unknown objective %s", self.case_id, self.objective)
        return None

    @property
    def primary_status(self) -> str:
        if self.outcome_status != CONFIRMED:
            return self.outcome_status
        return CONFIRMED if self.primary_value is not None else UNAVAILABLE

    @property
    def efficiency(self) -> float | None:
        """Higher is better. Used to rank candidates across scopes."""
        n, spend = self.qualifying_outcomes, self.spend_usd
        if n is None or spend <= 0:
            return None
        if self.objective == "cost_per_outcome":
            return n / spend if n > 0 else None
        if self.objective == "net_value":
            nv = self.net_value_usd
            return None if nv is None else nv / spend
        return n / spend  # max_confirmed_outcomes: outcomes per dollar

    @property
    def fundable(self) -> bool:
        return (
            self.primary_status == CONFIRMED
            and self.secondary_status == CONFIRMED
            and self.meets_limit is True
            and self.efficiency is not None
            and (self.objective != "net_value" or (self.net_value_usd or 0) > 0)
        )

    def block_reason(self) -> str | None:
        """Why this candidate cannot be funded (None if fundable on metrics)."""
        if self.primary_status == PENDING:
            return "primary outcome pending at cutoff"
        if self.primary_status == UNAVAILABLE:
            if self.qualifying_outcomes == 0:
                return "zero qualifying outcomes"
            if self.objective == "net_value" and self.unit_value_usd is None:
                return "no unit value for net contribution"
            return "no usable primary outcome report"
        if self.secondary_status == PENDING:
            return "secondary metric pending at cutoff"
        if self.secondary_status == UNAVAILABLE:
            return "secondary metric unavailable"
        if self.meets_limit is False:
            return "fails secondary limit"
        if self.objective == "net_value" and (self.net_value_usd or 0) <= 0:
            return "non-positive net contribution"
        return None

    # ---------------------------------------------------------- serialising
    def primary_unit(self) -> str:
        return "count" if self.objective == "max_confirmed_outcomes" else "USD"

    def to_decision_metric(self) -> dict[str, Any]:
        num, den = self.secondary_counts
        entry: dict[str, Any] = {
            "ad_variant_id": self.ad_id,
            "scope": {"scope_id": self.scope_id},
            "spend_usd": r2(self.spend_usd),
            "qualifying_outcomes": self.qualifying_outcomes,
            "primary": {
                "name": self.objective,
                "value": r2(self.primary_value),
                "unit": self.primary_unit(),
                "status": self.primary_status,
            },
            "secondary": {
                "name": self.secondary_metric,
                "value": r2(self.secondary_rate_pct),
                "unit": "percent",
                "status": self.secondary_status,
                "operator": self.operator,
                "limit": self.limit,
                "meets_limit": self.meets_limit,
                "numerator": num,
                "denominator": den,
            },
        }
        if self.objective == "net_value":
            entry["primary"]["unit_value_usd"] = r2(self.unit_value_usd)
            entry["primary"]["net_per_dollar"] = r2(self.efficiency)
        return entry

    def source_ids(self) -> list[str]:
        ids = [d["delivery_id"] for d in self.deliveries]
        ids += [o.report["report_id"] for o in self.outcomes if o.report]
        ids += [s.report["report_id"] for s in self.secondaries if s.report]
        return ids


def unit_value_for(req: Request, ad_id: str, finance_terms: dict[str, rules.LimitRule],
                   question_values: dict[str, float]) -> tuple[float | None, str | None]:
    """Contribution per qualifying outcome, most specific source first."""
    incentive = req.incentive_cost_usd or 0.0
    if ad_id in question_values:
        return question_values[ad_id], "request question (per-ad signed terms)"
    rule = finance_terms.get(ad_id)
    if rule and rule.contribution_usd is not None:
        value = rule.contribution_usd - (incentive if rule.before_incentive else 0.0)
        return value, "ad_limits finance terms"
    if req.outcome_value_usd is not None:
        return req.outcome_value_usd - incentive, "request outcome_value_usd"
    return None, None


def build_candidates(ds: Dataset, req: Request, scope: Row,
                     finance_terms: dict[str, rules.LimitRule] | None = None) -> list[Candidate]:
    """One Candidate per ad that delivered in this scope on or before the cutoff."""
    finance_terms = finance_terms or {}
    question_values = rules.per_ad_unit_values(req.question)
    by_ad: dict[str, list[Row]] = {}
    for d in ds.scope_deliveries(scope["scope_id"], req.as_of):
        by_ad.setdefault(d["ad_id"], []).append(d)
    out = []
    for ad_id, deliveries in sorted(by_ad.items()):
        deliveries.sort(key=lambda d: d["delivery_id"])
        cand = Candidate(
            case_id=req.case_id,
            scope=scope,
            ad_id=ad_id,
            deliveries=deliveries,
            outcomes=[read_outcome(ds, d["delivery_id"], req.success_event, req.as_of) for d in deliveries],
            secondaries=[read_secondary(ds, d["delivery_id"], req.secondary_metric, req.as_of) for d in deliveries],
            objective=req.objective,
            secondary_metric=req.secondary_metric,
            operator=req.secondary_operator,
            limit=req.secondary_limit_pct,
        )
        if req.objective == "net_value":
            cand.unit_value_usd, cand.unit_value_source = unit_value_for(
                req, ad_id, finance_terms, question_values)
        out.append(cand)
    return out

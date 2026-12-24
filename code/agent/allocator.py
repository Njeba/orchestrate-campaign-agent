"""Eligibility, spend room and greedy budget allocation.

Rules (all evidence filtered to ``as_of``):

1. A scope can receive money only if ``eligible = 1`` and its cap is not 0.
   ``max_spend_usd IS NULL`` on an eligible scope means no scope-level cap.
2. For each (scope, ad) the binding ad limit is the most recent limit that is
   effective and reported by the cutoff and whose reason marks it as current
   (provisional, superseded and next-window limits are ignored).
3. A candidate is fundable when its primary outcome is confirmed, its secondary
   metric is confirmed and meets the limit, and (for net value) contribution
   is positive.
4. Fundable candidates are funded greedily from the most efficient to the
   least, each up to min(remaining budget, remaining scope room, ad room).
   Indivisible blocks are funded at their exact price or not at all.
"""
from __future__ import annotations

import logging
import math
from dataclasses import dataclass, field
from typing import Any

from . import rules
from .constraints import CaseConstraints
from .data import Dataset, Request, Row
from .metrics import Candidate, build_candidates, r2

log = logging.getLogger(__name__)
INF = math.inf


@dataclass
class AdLimit:
    limit: Row
    rule: rules.LimitRule

    @property
    def max_spend(self) -> float:
        v = self.limit["max_spend_usd"]
        return INF if v is None else float(v)


@dataclass
class ScopeState:
    scope: Row
    candidates: list[Candidate]
    ad_limits: dict[str, AdLimit]
    ignored_limits: list[tuple[Row, str]]
    room: float

    @property
    def scope_id(self) -> str:
        return self.scope["scope_id"]

    @property
    def bookable(self) -> bool:
        return self.scope["eligible"] == 1 and self.room > 0


@dataclass
class Allocation:
    ad_id: str
    scope_id: str
    amount: float
    candidate: Candidate
    limited_by: str

    def to_json(self) -> dict[str, Any]:
        return {"ad_variant_id": self.ad_id, "scope": {"scope_id": self.scope_id},
                "allocation_usd": _num(self.amount)}


@dataclass
class Projection:
    """Forecast for one full-price reservation (exclusive booking mode)."""

    candidate: Candidate
    price_usd: float
    projected_outcomes: int
    projected_value: float | None  # objective value for the reservation
    source_limit: str | None

    def to_json(self) -> dict[str, Any]:
        out: dict[str, Any] = {
            "reservation_usd": _num(self.price_usd),
            "projected_outcomes": self.projected_outcomes,
            "method": "floor(reservation price x historical outcomes / historical spend)",
            "status": "projected",
        }
        if self.candidate.objective == "net_value":
            out["projected_net_value_usd"] = r2(self.projected_value)
            out["unit_value_usd"] = r2(self.candidate.unit_value_usd)
        elif self.candidate.objective == "cost_per_outcome":
            out["projected_cost_per_outcome"] = r2(self.projected_value)
        if self.source_limit:
            out["source_id"] = self.source_limit
        return out


@dataclass
class AllocationResult:
    request: Request
    scopes: list[ScopeState]
    allocations: list[Allocation] = field(default_factory=list)
    notes: list[str] = field(default_factory=list)
    mode: str = "greedy"
    constraint_hits: list[str] = field(default_factory=list)
    projections: dict[tuple[str, str], Projection] = field(default_factory=dict)

    @property
    def allocated(self) -> float:
        return sum(a.amount for a in self.allocations)

    @property
    def unallocated(self) -> float:
        return r2(self.request.budget_usd - self.allocated)

    def candidates(self, eligible_only: bool = False) -> list[Candidate]:
        out = []
        for s in self.scopes:
            if eligible_only and s.scope["eligible"] != 1:
                continue
            out.extend(s.candidates)
        return out


def _num(x: float) -> float | int:
    x = r2(x)
    return int(x) if float(x).is_integer() else x


def resolve_ad_limits(ds: Dataset, scope_id: str, as_of: str
                      ) -> tuple[dict[str, AdLimit], list[tuple[Row, str]], dict[str, rules.LimitRule]]:
    """Return (binding limit per ad, ignored limits with reason, finance terms per ad)."""
    binding: dict[str, AdLimit] = {}
    ignored: list[tuple[Row, str]] = []
    finance: dict[str, rules.LimitRule] = {}
    rows = sorted(ds.scope_limits(scope_id), key=lambda r: (r["effective_on"], r["reported_on"], r["limit_id"]))
    for lim in rows:
        if lim["reported_on"] > as_of:
            ignored.append((lim, "reported after cutoff"))
            continue
        if lim["effective_on"] > as_of:
            ignored.append((lim, "not yet effective at cutoff"))
            continue
        rule = rules.classify_limit(lim["reason"])
        if rule.kind == rules.LIMIT_NOT_CURRENT:
            ignored.append((lim, "provisional, superseded or later window"))
            continue
        if rule.kind == rules.LIMIT_FINANCE:
            finance[lim["ad_id"]] = rule
        prev = binding.get(lim["ad_id"])
        if prev is not None:
            ignored.append((prev.limit, f"replaced by later limit {lim['limit_id']}"))
        binding[lim["ad_id"]] = AdLimit(lim, rule)
    return binding, ignored, finance


def scope_room(scope: Row) -> float:
    if scope["eligible"] != 1:
        return 0.0
    cap = scope["max_spend_usd"]
    return INF if cap is None else float(cap)


def analyse_scopes(ds: Dataset, req: Request) -> list[ScopeState]:
    states = []
    for scope in sorted(ds.case_scopes(req.case_id), key=lambda s: s["scope_id"]):
        limits, ignored, finance = resolve_ad_limits(ds, scope["scope_id"], req.as_of)
        cands = build_candidates(ds, req, scope, finance)
        states.append(ScopeState(scope, cands, limits, ignored, scope_room(scope)))
    return states


def _rank_key(c: Candidate) -> tuple:
    # higher efficiency first; deterministic tie-breaks
    return (-(c.efficiency or 0.0), -(c.qualifying_outcomes or 0), c.scope_id, c.ad_id)


def _passes_checks(c: Candidate) -> bool:
    return (c.primary_status == "confirmed" and c.secondary_status == "confirmed"
            and c.meets_limit is True and (c.qualifying_outcomes or 0) > 0 and c.spend_usd > 0)


def project(cand: Candidate, price: float, source_limit: str | None) -> Projection:
    n, spend = cand.qualifying_outcomes or 0, cand.spend_usd
    projected = math.floor(price * n / spend + 1e-9) if spend > 0 else 0
    value: float | None
    if cand.objective == "net_value":
        value = None if cand.unit_value_usd is None else projected * cand.unit_value_usd - price
    elif cand.objective == "cost_per_outcome":
        value = price / projected if projected > 0 else None
    else:
        value = float(projected)
    return Projection(cand, price, projected, value, source_limit)


def _projection_better(p: Projection) -> tuple:
    if p.candidate.objective == "cost_per_outcome":
        primary = -(p.projected_value if p.projected_value is not None else INF)
    else:
        primary = p.projected_value if p.projected_value is not None else -INF
    return (primary, p.projected_outcomes, -p.price_usd)


def _apply_constraints(req: Request, result: AllocationResult, cons: CaseConstraints | None,
                       exclude_ads: set[str]) -> None:
    """Tighten candidates and scope room in place. Constraints can only remove options or lower caps."""
    if cons is not None:
        limit = cons.secondary_limit(req.secondary_limit_pct, req.secondary_operator)
        if limit != req.secondary_limit_pct:
            for c in result.candidates():
                c.limit = limit
            result.constraint_hits.append(f"secondary limit tightened to {req.secondary_operator}{limit:g}")
    for state in result.scopes:
        if cons is not None:
            if state.scope_id in cons.excluded_scopes():
                state.room = 0.0
            cap = cons.scope_cap(state.scope_id)
            if cap is not None and cap < state.room:
                state.room = cap


def _allowed(c: Candidate, cons: CaseConstraints | None, exclude_ads: set[str]) -> str | None:
    """Reason the candidate is removed by a constraint, or None."""
    if c.ad_id in exclude_ads:
        return "excluded by run_allocator(exclude_ads)"
    if cons is None:
        return None
    if c.ad_id in cons.excluded_ads():
        return "excluded by constraint"
    if not cons.creative_allows(c.ad_id, c.scope_id):
        return "does not meet a required creative/slot specification"
    return None


def _ad_room(state: ScopeState, c: Candidate, cons: CaseConstraints | None) -> float:
    lim = state.ad_limits.get(c.ad_id)
    room = lim.max_spend if lim else INF
    if cons is not None:
        cap = cons.ad_cap(c.ad_id, c.scope_id)
        if cap is not None:
            room = min(room, cap)
    return room


def allocate_exclusive(req: Request, result: AllocationResult, cons: CaseConstraints | None = None,
                       exclude_ads: set[str] | None = None) -> AllocationResult:
    """Book at most one complete reservation, chosen on its projected result."""
    result.mode = "exclusive"
    exclude_ads = exclude_ads or set()
    budget = float(req.budget_usd)
    options: list[Projection] = []
    for state in result.scopes:
        if not state.bookable:
            continue
        for cand in state.candidates:
            lim = state.ad_limits.get(cand.ad_id)
            if lim is not None and lim.rule.kind in (rules.LIMIT_BLOCK, rules.LIMIT_FINANCE):
                price, src = lim.max_spend, lim.limit["limit_id"]
            elif lim is not None and lim.max_spend == 0:
                continue
            else:
                price, src = min(budget, state.room, _ad_room(state, cand, cons)), None
            if price == INF or price <= 0:
                continue
            proj = project(cand, price, src)
            result.projections[(cand.ad_id, cand.scope_id)] = proj
            removed = _allowed(cand, cons, exclude_ads)
            if removed:
                result.notes.append(f"{cand.ad_id}/{cand.scope_id}: {removed}")
                continue
            if not _passes_checks(cand):
                continue
            if price > min(budget, state.room, _ad_room(state, cand, cons)) + 1e-9:
                result.notes.append(f"{cand.ad_id}/{cand.scope_id}: ${price:g} reservation exceeds room")
                continue
            if proj.projected_value is None:
                continue
            if req.objective == "net_value" and proj.projected_value <= 0:
                result.notes.append(f"{cand.ad_id}/{cand.scope_id}: projected net value "
                                    f"{proj.projected_value:.2f} is not positive")
                continue
            options.append(proj)
    max_n = cons.max_placements() if cons is not None else None
    if options and max_n != 0:
        best = max(options, key=lambda p: (_projection_better(p), p.candidate.scope_id, p.candidate.ad_id))
        result.allocations.append(Allocation(best.candidate.ad_id, best.candidate.scope_id, best.price_usd,
                                             best.candidate, "complete reservation"))
    else:
        result.notes.append("no reservation passes the checks; budget left unallocated")
    return result


def allocate(ds: Dataset, req: Request, constraints: CaseConstraints | None = None,
             exclude_ads: set[str] | list[str] | None = None) -> AllocationResult:
    """Allocate the request budget. ``constraints``/``exclude_ads`` may only tighten the result."""
    if req.budget_usd < 0:
        raise ValueError(f"{req.case_id}: negative budget")
    exclude = set(exclude_ads or ())
    scopes = analyse_scopes(ds, req)
    result = AllocationResult(req, scopes)
    _apply_constraints(req, result, constraints, exclude)
    if rules.booking_mode(req.question).exclusive:
        return allocate_exclusive(req, result, constraints, exclude)
    by_scope = {s.scope_id: s for s in scopes}
    remaining_scope = {s.scope_id: s.room for s in scopes}
    pool = []
    for s in scopes:
        if not s.bookable:
            continue
        for c in s.candidates:
            removed = _allowed(c, constraints, exclude)
            if removed:
                result.notes.append(f"{c.ad_id}/{c.scope_id}: {removed}")
            elif c.fundable:
                pool.append(c)
    pool.sort(key=_rank_key)
    budget = float(req.budget_usd)
    group_spent: dict[str, float] = {}
    max_n = constraints.max_placements() if constraints is not None else None
    for cand in pool:
        if budget <= 1e-9:
            break
        if max_n is not None and len(result.allocations) >= max_n:
            result.constraint_hits.append(f"max_placements={max_n} reached")
            break
        state = by_scope[cand.scope_id]
        ad_limit = state.ad_limits.get(cand.ad_id)
        ad_room = _ad_room(state, cand, constraints)
        groups = constraints.shared_groups(cand.ad_id, cand.scope_id) if constraints is not None else []
        group_room = min((g.data["max_usd"] - group_spent.get(g.cid, 0.0) for g in groups), default=INF)
        room = min(budget, remaining_scope[cand.scope_id], ad_room, group_room)
        if ad_limit and ad_limit.rule.kind == rules.LIMIT_BLOCK:
            price = ad_limit.max_spend
            if price <= min(budget, remaining_scope[cand.scope_id], ad_room, group_room) + 1e-9:
                room = price
            else:
                result.notes.append(
                    f"{cand.ad_id} in {cand.scope_id}: indivisible ${price:g} block does not fit "
                    f"(budget left ${budget:g}, scope room {remaining_scope[cand.scope_id]:g})")
                continue
        if room <= 1e-9 or room == INF:
            if room == INF:
                log.error("%s: unbounded room for %s/%s", req.case_id, cand.scope_id, cand.ad_id)
            continue
        if room == budget:
            limited_by = "budget"
        elif room == group_room:
            limited_by = "shared cap " + ",".join(g.cid for g in groups)
        elif room == ad_room:
            limited_by = f"ad limit {ad_limit.limit['limit_id']}" if ad_limit and ad_room == ad_limit.max_spend \
                else "ad cap constraint"
        else:
            limited_by = f"scope cap {cand.scope_id}"
        result.allocations.append(Allocation(cand.ad_id, cand.scope_id, room, cand, limited_by))
        budget -= room
        remaining_scope[cand.scope_id] -= room
        for g in groups:
            group_spent[g.cid] = group_spent.get(g.cid, 0.0) + room
    total = result.allocated
    if total > req.budget_usd + 1e-6:  # defensive: must never happen
        raise AssertionError(f"{req.case_id}: allocated {total} > budget {req.budget_usd}")
    log.debug("%s: allocated %.2f of %.2f in %d lines", req.case_id, total, req.budget_usd,
              len(result.allocations))
    return result

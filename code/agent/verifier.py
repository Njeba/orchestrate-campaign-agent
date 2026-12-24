"""Deterministic row verifier. Gates every row before it is written.

``verify(row, ctx)`` runs the full check set; ``verify(row, ctx, abstain=True)``
runs the reduced abstain set (schema, nothing allocated, full budget
unallocated, failure named). Returns a list of VerifierError; empty = pass.
"""
from __future__ import annotations

import json
import math
import re
from dataclasses import dataclass
from typing import Any

from . import request_constraints, rules
from .analysis import OUTPUT_COLUMNS
from .ledger import STRUCTURAL_KEYS, recomputable
from .metrics import meets, r2

TIME_RE = re.compile(r"\b\d{1,2}:\d{2}(?:\.\d+)?\b|\b\d+(?:\.\d+)?\s?(?:s|sec|secs|seconds)\b", re.I)
# ledger value refs (v12, from calculate and recorded numbers) and allocator-run references are not evidence
INTERNAL_REF = re.compile(r"^(v\d+|alloc\w*|allocat\w*|calc\w*|run_allocator\w*|ref\d*)$", re.I)
STATUSES = {"confirmed", "pending", "unavailable", "partial_window", "projected"}
MAX_RATIONALE = 1500
ABSTAIN_MARK = "ABSTAIN"


@dataclass(frozen=True)
class VerifierError:
    code: str
    message: str

    def __str__(self) -> str:
        return f"[{self.code}] {self.message}"


def _parse(row: dict[str, str], errors: list[VerifierError]) -> dict[str, Any] | None:
    if tuple(row) != OUTPUT_COLUMNS:
        errors.append(VerifierError("columns", f"columns must be exactly {list(OUTPUT_COLUMNS)}"))
        return None
    parsed: dict[str, Any] = {}
    for col in OUTPUT_COLUMNS:
        val = row[col]
        if not isinstance(val, str):
            errors.append(VerifierError("type", f"{col} must be a string cell"))
            return None
        if col.endswith("_json"):
            if "\n" in val or "\r" in val:
                errors.append(VerifierError("json", f"{col} must be single-line JSON"))
            try:
                obj = json.loads(val)
            except json.JSONDecodeError as exc:
                errors.append(VerifierError("json", f"{col} is not valid JSON: {exc}"))
                return None
            if not isinstance(obj, list) or not all(isinstance(x, dict) for x in obj):
                errors.append(VerifierError("json", f"{col} must be a JSON array of objects"))
                return None
            parsed[col] = obj
        else:
            parsed[col] = val
    try:
        parsed["unallocated_budget_usd"] = float(row["unallocated_budget_usd"])
    except ValueError:
        errors.append(VerifierError("unallocated", "unallocated_budget_usd must be a number"))
        return None
    if not math.isfinite(parsed["unallocated_budget_usd"]):
        errors.append(VerifierError("unallocated", "unallocated_budget_usd must be finite"))
        return None
    return parsed


def _numbers(obj: Any, key: str = "") -> list[tuple[str, float]]:
    """Numeric leaves (key, value), skipping booleans and structural keys."""
    out: list[tuple[str, float]] = []
    if isinstance(obj, bool) or obj is None:
        return out
    if isinstance(obj, (int, float)):
        if key not in STRUCTURAL_KEYS:
            out.append((key, float(obj)))
    elif isinstance(obj, dict):
        for k, v in obj.items():
            out += _numbers(v, k)
    elif isinstance(obj, list):
        for v in obj:
            out += _numbers(v, key)
    return out


def _check_numbers(objs: list[dict], col: str, ctx, errors: list[VerifierError], allow: set[float]) -> None:
    led = ctx.ledger
    for i, obj in enumerate(objs):
        nums = _numbers(obj)
        known = [v for _, v in nums if led.knows_number(v) or r2(v) in allow]
        for key, v in nums:
            if led.knows_number(v) or r2(v) in allow:
                continue
            if recomputable(v, known):  # one op over two known numbers in the same object
                continue
            errors.append(VerifierError("number", f"{col}[{i}].{key}={v:g} is not a retrieved or derived value"))


def verify(row: dict[str, str], ctx, abstain: bool = False) -> list[VerifierError]:
    errors: list[VerifierError] = []
    p = _parse(row, errors)
    if p is None:
        return errors
    req = ctx.req
    budget = float(req.budget_usd)
    if row["case_id"] != req.case_id:
        errors.append(VerifierError("case_id", f"case_id {row['case_id']!r} != {req.case_id!r}"))
    rationale = (p["rationale"] or "").strip()
    if not rationale:
        errors.append(VerifierError("rationale", "rationale is empty"))
    if len(rationale) > MAX_RATIONALE:
        errors.append(VerifierError("rationale", f"rationale longer than {MAX_RATIONALE} characters"))

    if abstain:
        if p["allocations_json"]:
            errors.append(VerifierError("abstain", "an abstain row must not allocate anything"))
        if abs(p["unallocated_budget_usd"] - budget) > 0.005:
            errors.append(VerifierError("abstain", "an abstain row must leave the full budget unallocated"))
        if ABSTAIN_MARK not in rationale or len(rationale) < len(ABSTAIN_MARK) + 20:
            errors.append(VerifierError("abstain", "an abstain rationale must start with ABSTAIN and name the failure"))
        return errors

    if rationale.startswith(ABSTAIN_MARK):
        errors.append(VerifierError("rationale", "only abstain rows may be marked ABSTAIN"))
    # ------------------------------------------------------------ allocations
    alloc = p["allocations_json"]
    total = 0.0
    per_scope: dict[str, float] = {}
    funded: list[tuple[str, str, float]] = []
    cand_map = {}
    if ctx.last_alloc is not None:
        cand_map = {(c.ad_id, c.scope_id): c for c in ctx.last_alloc.candidates()}
    for i, a in enumerate(alloc):
        ad, scope = a.get("ad_variant_id"), (a.get("scope") or {}).get("scope_id")
        amt = a.get("allocation_usd")
        if not isinstance(amt, (int, float)) or isinstance(amt, bool) or amt <= 0:
            errors.append(VerifierError("allocation", f"allocations_json[{i}].allocation_usd must be a positive number"))
            continue
        if scope not in ctx.scopes:
            errors.append(VerifierError("allocation", f"{scope!r} is not a scope of this case"))
            continue
        if not ctx.scopes[scope]["eligible"]:
            errors.append(VerifierError("eligibility", f"{scope} is not eligible"))
        if (ad, scope) not in cand_map:
            errors.append(VerifierError("allocation", f"{ad} has no delivery in {scope} by the cutoff"))
            continue
        cand = cand_map[(ad, scope)]
        if cand.meets_limit is not True:
            errors.append(VerifierError("secondary", f"{ad}/{scope} does not meet the secondary limit"))
        total += float(amt)
        per_scope[scope] = per_scope.get(scope, 0.0) + float(amt)
        funded.append((ad, scope, float(amt)))
    if total > budget + 0.005:
        errors.append(VerifierError("budget", f"allocations {total:.2f} exceed the budget {budget:.2f}"))
    if abs(total + p["unallocated_budget_usd"] - budget) > 0.005:
        errors.append(VerifierError("budget", f"allocations {total:.2f} + unallocated "
                                              f"{p['unallocated_budget_usd']:.2f} != budget {budget:.2f}"))
    if ctx.last_alloc is not None:  # allocation lock
        lock = sorted((a.ad_id, a.scope_id, r2(a.amount)) for a in ctx.last_alloc.allocations)
        if sorted((a, s, r2(x)) for a, s, x in funded) != lock:
            errors.append(VerifierError("lock", "allocations differ from the latest run_allocator result"))
        state = {s.scope_id: s for s in ctx.last_alloc.scopes}
        for scope, amt in per_scope.items():
            room = state[scope].room if scope in state else 0.0
            if amt > room + 0.005:
                errors.append(VerifierError("scope_cap", f"{scope} gets {amt:.2f} above its room {room:g}"))
        for ad, scope, amt in funded:
            lim = state[scope].ad_limits.get(ad) if scope in state else None
            if lim is not None and amt > lim.max_spend + 0.005:
                errors.append(VerifierError("ad_limit", f"{ad}/{scope} gets {amt:.2f} above {lim.limit['limit_id']}"))
    else:
        errors.append(VerifierError("lock", "run_allocator was never called for this case"))
    # ------------------------------------------------------------ constraints
    cons = ctx.constraints
    for ad, scope, _ in funded:
        if ad in cons.excluded_ads() or scope in cons.excluded_scopes():
            errors.append(VerifierError("constraint", f"{ad}/{scope} is excluded by a case constraint"))
        if not cons.creative_allows(ad, scope):
            errors.append(VerifierError("constraint", f"{ad}/{scope} fails a required creative specification"))
        cap = cons.ad_cap(ad, scope)
        amt = sum(x for a, s, x in funded if a == ad and s == scope)
        if cap is not None and amt > cap + 0.005:
            errors.append(VerifierError("constraint", f"{ad}/{scope} above constrained cap {cap:g}"))
    for g in cons.of("shared_cap"):
        amt = sum(x for a, s, x in funded if a in g.data["ad_ids"] and (not g.data["scope_ids"] or s in g.data["scope_ids"]))
        if amt > g.data["max_usd"] + 0.005:
            errors.append(VerifierError("constraint", f"shared cap {g.cid} exceeded ({amt:.2f} > {g.data['max_usd']:g})"))
    n = cons.max_placements()
    if n is not None and len(funded) > n:
        errors.append(VerifierError("constraint", f"{len(funded)} placements exceed max_placements={n}"))
    # recognised request-text constraints, parsed again from the question: enforced even if the model never
    # extracted them and even if the case constraints were changed
    rcons, _ = request_constraints.parse(req.question, req.as_of)
    pairs: dict[tuple[str, str], float] = {}
    for ad, scope, amt in funded:
        pairs[(ad, scope)] = pairs.get((ad, scope), 0.0) + amt
    for msg in request_constraints.violations(rcons, pairs):
        errors.append(VerifierError("request_constraint", msg))
    refs = p["evidence_refs_json"]
    ref_ids = {r.get("source_id") for r in refs}
    for c in cons.of("reference_delivery"):
        if c.data["delivery_id"] not in ref_ids:
            errors.append(VerifierError("constraint", f"reference delivery {c.data['delivery_id']} is not cited"))
    if cons.of("unsupported") and "not supported" not in rationale.lower() and "unsupported" not in rationale.lower():
        errors.append(VerifierError("constraint", "rationale must name the unsupported case requirement"))
    # ---------------------------------------------------------- evidence refs
    if not refs:
        errors.append(VerifierError("evidence", "evidence_refs_json is empty"))
    for ad, scope, _ in funded:  # each funded line must cite at least one of its own records
        own = set()
        for d in ctx.deliveries.values():
            if d["ad_id"] == ad and d["scope_id"] == scope:
                own.add(d["delivery_id"])
                own |= {o["report_id"] for o in ctx.ds.outcomes_by_delivery.get(d["delivery_id"], [])}
                own |= {x["report_id"] for x in ctx.ds.secondary_by_delivery.get(d["delivery_id"], [])}
        if not own & ref_ids:
            errors.append(VerifierError("evidence", f"funded line {ad}/{scope} cites none of its delivery or report records"))
        sec = {x["report_id"] for d in ctx.deliveries.values() if d["ad_id"] == ad and d["scope_id"] == scope
               for x in ctx.ds.secondary_by_delivery.get(d["delivery_id"], []) if ctx.ledger.has_source(x["report_id"])}
        if sec and not sec & ref_ids:
            errors.append(VerifierError("evidence", f"funded line {ad}/{scope} cites none of its secondary reports"))
    for i, r in enumerate(refs):
        sid = r.get("source_id")
        if isinstance(sid, str) and INTERNAL_REF.match(sid):
            errors.append(VerifierError("evidence", f"evidence_refs_json[{i}].source_id {sid!r} is an internal "
                                                    "calculation or allocator reference, not a source record"))
            continue
        if not isinstance(sid, str) or not ctx.ledger.has_source(sid):
            errors.append(VerifierError("evidence", f"evidence_refs_json[{i}].source_id {sid!r} was not retrieved by a tool"))
        if not isinstance(r.get("detail"), str) or not r.get("detail", "").strip():
            errors.append(VerifierError("evidence", f"evidence_refs_json[{i}] needs a detail"))
    # ------------------------------------------------------- decision metrics
    for i, m in enumerate(p["decision_metrics_json"]):
        ad, scope = m.get("ad_variant_id"), (m.get("scope") or {}).get("scope_id")
        if scope not in ctx.scopes or ad not in ctx.ads:
            errors.append(VerifierError("metrics", f"decision_metrics_json[{i}] names {ad}/{scope} outside the case"))
        for part in ("primary", "secondary"):
            sub = m.get(part)
            if not isinstance(sub, dict):
                errors.append(VerifierError("metrics", f"decision_metrics_json[{i}].{part} missing"))
                continue
            if sub.get("status") not in STATUSES:
                errors.append(VerifierError("metrics", f"decision_metrics_json[{i}].{part}.status invalid"))
        sec = m.get("secondary") or {}
        if isinstance(sec, dict) and "meets_limit" in sec:
            expect = meets(sec.get("value"), sec.get("operator", req.secondary_operator),
                           sec.get("limit", req.secondary_limit_pct)) if sec.get("status") == "confirmed" else None
            if sec.get("meets_limit") is not expect and not (expect is None and sec.get("meets_limit") is None):
                errors.append(VerifierError("metrics", f"decision_metrics_json[{i}].secondary.meets_limit inconsistent"))
    allow = {r2(budget), r2(req.secondary_limit_pct), r2(p["unallocated_budget_usd"])}
    _check_numbers(p["decision_metrics_json"], "decision_metrics_json", ctx, errors, allow)
    _check_numbers(p["comparisons_json"], "comparisons_json", ctx, errors, allow)
    # ------------------------------------------------------------ comparisons
    proposed = []
    for i, c in enumerate(p["comparisons_json"]):
        st = c.get("status")
        for key in ("arms", "varied", "held_fixed"):
            v = c.get(key)
            if not isinstance(v, list) or not all(isinstance(x, str) for x in v):
                errors.append(VerifierError("comparison", f"comparisons_json[{i}].{key} must be a list of strings"))
        if st == "analyzed":
            if c.get("comparison_id") not in ctx.comparisons or not ctx.ledger.has_source(c.get("comparison_id") or ""):
                errors.append(VerifierError("comparison", f"comparisons_json[{i}] cites an unretrieved comparison"))
            if not str(c.get("finding") or "").strip():
                errors.append(VerifierError("comparison", f"comparisons_json[{i}].finding is empty"))
        elif st == "proposed":
            proposed.append(c)
            if c.get("comparison_id") is not None:
                errors.append(VerifierError("comparison", f"comparisons_json[{i}] proposed tests need comparison_id null"))
            # Test design, same requirements as the evaluator's test_design check: two or more named arms,
            # at least one element explicitly held fixed, and a decision rule.
            arms = [a for a in (c.get("arms") or []) if isinstance(a, str) and a.strip()]
            fixed = [x for x in (c.get("held_fixed") or []) if isinstance(x, str) and x.strip()]
            if len(arms) < 2:
                errors.append(VerifierError("test_design", f"comparisons_json[{i}] proposed test needs at least two arms"))
            if not fixed:
                errors.append(VerifierError("test_design", f"comparisons_json[{i}] proposed test must state what is held fixed"))
            if not str(c.get("decision_rule") or "").strip():
                errors.append(VerifierError("test_design", f"comparisons_json[{i}].decision_rule is empty"))
        else:
            errors.append(VerifierError("comparison", f"comparisons_json[{i}].status must be analyzed or proposed"))
    # ------------------------------------------------------------ test cost
    # Priced = the question OR a current limit note states a per-arm price (the same texts estimate_test_cost
    # and the evaluator read). A priced proposed test needs the agent's own estimate_test_cost result.
    pricing = ctx.test_pricing()
    priced = pricing["priced"]
    if priced and not proposed:
        errors.append(VerifierError("test_cost", f"the {pricing['source']} prices a test but no proposed comparison "
                                                 "is given"))
    tc = ctx.last_test_cost
    if priced and proposed and tc is None:
        errors.append(VerifierError("test_cost", f"the {pricing['source']} prices a test: call estimate_test_cost "
                                                 "(arms = the number of arms) before submit_plan"))
    elif priced and proposed:
        first = proposed[0]
        n_arms = max(2, len([a for a in (first.get("arms") or []) if isinstance(a, str) and a.strip()]))
        if n_arms <= 4 and tc.get("arms") != n_arms:
            errors.append(VerifierError("test_cost", f"estimate_test_cost used arms={tc.get('arms')} but the proposed "
                                                     f"test has {n_arms} arms; call it again with arms={n_arms}"))
        if tc.get("estimated_cost_usd") is None:
            errors.append(VerifierError("test_cost", "estimate_test_cost gave no cost: pass price_per_arm quoted "
                                                     "from the request or a current limit note"))
        else:
            for key in ("estimated_cost_usd", "available_for_test_usd", "fits_budget"):
                if key in first and first[key] != tc.get(key):
                    errors.append(VerifierError("test_cost", f"proposed comparison 0 {key} {first[key]!r} differs "
                                                             f"from estimate_test_cost ({tc.get(key)!r})"))
    for i, c in enumerate(proposed):
        if (priced or (tc and tc.get("estimated_cost_usd") is not None)):
            for key in ("estimated_cost_usd", "available_for_test_usd", "fits_budget"):
                if key not in c:
                    errors.append(VerifierError("test_cost", f"proposed comparison {i} lacks {key}"))
            if isinstance(c.get("estimated_cost_usd"), (int, float)) and isinstance(c.get("available_for_test_usd"), (int, float)):
                fits = c["estimated_cost_usd"] <= c["available_for_test_usd"] + 1e-9
                if c.get("fits_budget") is not fits:
                    errors.append(VerifierError("test_cost", f"proposed comparison {i} fits_budget is inconsistent"))
            if c.get("available_for_test_usd") is not None and abs(float(c["available_for_test_usd"]) - p["unallocated_budget_usd"]) > 0.005:
                errors.append(VerifierError("test_cost", "available_for_test_usd must equal the budget left after rollout"))
        if tc and "fits_deadline" in tc and "fits_deadline" not in c:
            errors.append(VerifierError("test_cost", f"proposed comparison {i} lacks fits_deadline"))
        if tc and "fits_deadline" in c and c["fits_deadline"] is not tc.get("fits_deadline"):
            errors.append(VerifierError("test_cost", f"proposed comparison {i} fits_deadline disagrees with the estimate"))
    # --------------------------------------------------- creative recs
    # A recommendation about a specific ad needs creative evidence for that ad: inspect_creative, its video
    # segments, or an analyzed comparison in this row that includes it. Performance records (deliveries,
    # outcomes, secondary reports) are not creative evidence, so a recommendation that merely agrees with the
    # allocation does not pass. Same rule as the evaluator's creative_claims_supported.
    calls = [c for c in ctx.ledger.calls if c.get("ok")]
    inspected = {c["args"].get("ad_id") for c in calls if c["tool"] == "inspect_creative" and isinstance(c.get("args"), dict)}
    seg_ads = {ctx.ds.deliveries[d]["ad_id"] for c in calls if c["tool"] == "get_video_segments"
               and isinstance(c.get("args"), dict) for d in [c["args"].get("delivery_id")] if d in ctx.ds.deliveries}
    cmp_ads = {ctx.ds.deliveries[r["delivery_id"]]["ad_id"]
               for c in p["comparisons_json"] if c.get("status") == "analyzed" and c.get("comparison_id") in ctx.comparisons
               and ctx.ledger.has_source(c.get("comparison_id") or "")
               for r in ctx.ds.ab_by_comparison.get(c["comparison_id"], []) if r["delivery_id"] in ctx.ds.deliveries}
    for i, c in enumerate(p["creative_recommendations_json"]):
        ad = c.get("ad_variant_id")
        text = " ".join(str(c.get(k, "")) for k in ("element", "proposed_change", "reason", "reference"))
        if ad is not None and ad not in inspected | seg_ads | cmp_ads:
            errors.append(VerifierError("creative", f"creative_recommendations_json[{i}] for {ad} has no creative evidence: "
                                                    "call inspect_creative or get_video_segments for it, or cite an analyzed "
                                                    "comparison that includes it (performance records are not creative evidence)"))
        elif ad is not None and TIME_RE.search(text) and ad not in seg_ads | inspected:
            errors.append(VerifierError("creative", f"creative_recommendations_json[{i}] names a timestamp for {ad} without "
                                                    "frame or segment evidence"))
    for i, c in enumerate(p["creative_recommendations_json"]):
        if c.get("ad_variant_id") is not None and c.get("ad_variant_id") not in ctx.ads:
            errors.append(VerifierError("creative", f"creative_recommendations_json[{i}] names an ad outside the case"))
        for key in ("element", "proposed_change"):
            if not str(c.get(key) or "").strip():
                errors.append(VerifierError("creative", f"creative_recommendations_json[{i}].{key} is empty"))
        sid = c.get("source_id")
        if isinstance(sid, str) and INTERNAL_REF.match(sid):
            errors.append(VerifierError("creative", f"creative_recommendations_json[{i}].source_id {sid!r} is an "
                                                    "internal reference, not a source record"))
        elif sid is not None and not ctx.ledger.has_source(sid):
            errors.append(VerifierError("creative", f"creative_recommendations_json[{i}].source_id was not retrieved"))
    return errors

"""Case-bound tools for the orchestrator.

Every tool takes a CaseContext (one per case, never shared across threads) and
JSON-like arguments, returns a compact dict, and records every id and number it
returns in ``ctx.ledger``. Ids outside the case return ``{"error": ...}``;
``as_of`` always comes from the case, never from arguments.
"""
from __future__ import annotations

import json
import logging
import math
import re
from dataclasses import dataclass, field
from datetime import date, timedelta
from pathlib import Path
from typing import Any, Callable

from . import rules
from .allocator import AllocationResult, allocate, resolve_ad_limits, scope_room
from .comparisons import analyse_comparison, case_comparison_ids, result_deadline, segment_summary, test_feasibility
from .config import REPO_ROOT
from . import request_constraints, segment_frames
from .constraints import CaseConstraints, Constraint, ConstraintContext, validate as validate_constraints
from .data import Dataset, Request
from .ledger import EvidenceLedger
from .metrics import build_candidates, r2

log = logging.getLogger(__name__)
CACHE_DIR = REPO_ROOT / "cache"
BRIEF_CHARS = 1800


class ToolError(ValueError):
    """Bad arguments or an id outside the case; returned to the model as {"error": ...}."""


@dataclass
class CaseContext:
    ds: Dataset
    req: Request
    ledger: EvidenceLedger = None  # type: ignore[assignment]
    constraints: CaseConstraints = field(default_factory=CaseConstraints)
    last_alloc: AllocationResult | None = None
    alloc_runs: list[dict[str, Any]] = field(default_factory=list)
    last_test_cost: dict[str, Any] | None = None
    creative_cache: dict[str, Any] | None = None

    def __post_init__(self) -> None:
        if self.ledger is None:
            self.ledger = EvidenceLedger(self.req.case_id)
        ds, req = self.ds, self.req
        self.scopes = {s["scope_id"]: s for s in ds.case_scopes(req.case_id)}
        self.deliveries: dict[str, dict] = {}
        self.ads: set[str] = set()
        for sid in self.scopes:
            for d in ds.scope_deliveries(sid, req.as_of):
                self.deliveries[d["delivery_id"]] = d
                self.ads.add(d["ad_id"])
        # the campaign's own catalog, including peer ads kept for benchmarks (never fundable)
        campaign_ads = {a["ad_id"] for a in ds.tables["ads"] if a["campaign_id"] == req.campaign_id}
        self.peer_deliveries: dict[str, dict] = {}
        for d in ds.tables["delivery_report"]:
            if d["ad_id"] in campaign_ads and d["delivery_id"] not in self.deliveries \
                    and d["delivery_date"] <= req.as_of and ds.scopes[d["scope_id"]]["case_id"] is None:
                self.peer_deliveries[d["delivery_id"]] = d
        self.ads |= campaign_ads
        self.comparisons = set(case_comparison_ids(ds, req))
        self.current_limit_texts: list[str] = []
        self.current_limits: dict[str, list] = {}
        for sid in self.scopes:
            binding, ignored, _ = resolve_ad_limits(ds, sid, req.as_of)
            self.current_limits[sid] = [binding, ignored]
            self.current_limit_texts += [lim.limit["reason"] for lim in binding.values()]
        self._seed_request_constraints()

    def test_pricing(self) -> dict:
        """Whether the question or a current limit note prices a test (same texts as estimate_test_cost and the
        evaluator). source says where the per-arm price was found."""
        year = int(self.req.as_of[:4])
        if rules.test_terms([self.req.question], year).per_arm_usd is not None:
            return {"priced": True, "source": "question"}
        if rules.test_terms([self.req.question] + self.current_limit_texts, year).per_arm_usd is not None:
            return {"priced": True, "source": "current limit note"}
        return {"priced": False, "source": None}

    def _seed_request_constraints(self) -> None:
        """Recognised request-text constraints are enforced from the start, whether or not the model extracts
        them: run_allocator and the fallback apply them, and the verifier rechecks every row against them."""
        self.request_constraints, self.request_constraint_notes = request_constraints.parse(
            self.req.question, self.req.as_of)
        case_ads = {d["ad_id"] for d in self.deliveries.values()}
        for n, rc in enumerate(self.request_constraints, 1):
            if rc.kind == "shared_cap":
                if not set(rc.ad_ids) <= case_ads:
                    self.request_constraint_notes.append(
                        f"shared cap names ads without a delivery in this case by the cutoff: {rc.ad_ids}")
                    continue
                c = Constraint("shared_cap", rc.quote, {"ad_ids": list(rc.ad_ids), "scope_ids": [],
                                                       "max_usd": rc.max_usd, "origin": "request_text"}, f"r{n}")
            elif rc.kind == "at_most_one":
                c = Constraint("max_placements", rc.quote, {"n": 1, "origin": "request_text"}, f"r{n}")
            else:   # stated_amount equals the budget; the verifier checks it, the allocator never exceeds it
                continue
            self.constraints.accepted.append(c)

    # ----------------------------------------------------------- id guards
    def need_case(self, case_id: Any) -> None:
        if case_id != self.req.case_id:
            raise ToolError(f"case_id {case_id!r} is not the current case")

    def need_scope(self, scope_id: Any) -> dict:
        if scope_id not in self.scopes:
            raise ToolError(f"scope_id {scope_id!r} is not a scope of this case")
        return self.scopes[scope_id]

    def need_delivery(self, delivery_id: Any) -> dict:
        d = self.deliveries.get(delivery_id) or self.peer_deliveries.get(delivery_id)
        if d is None:
            raise ToolError(f"delivery_id {delivery_id!r} is not reachable for this case at its cutoff")
        return d

    def need_ad(self, ad_id: Any) -> dict:
        if ad_id not in self.ads:
            raise ToolError(f"ad_id {ad_id!r} is not an ad of this case or its campaign")
        return self.ds.ads[ad_id]

    def reachable_deliveries(self) -> set[str]:
        return set(self.deliveries) | set(self.peer_deliveries)

    def constraint_context(self) -> ConstraintContext:
        rooms = {sid: scope_room(s) for sid, s in self.scopes.items()}
        case_ads = {d["ad_id"] for d in self.deliveries.values()}
        coverage: dict[str, dict[str, str]] = {}      # ad -> scope -> complete only if every delivery is
        for ad in case_ads:
            for did, c in played_coverage(self, ad).items():
                sid = self.deliveries[did]["scope_id"]
                prev = coverage.setdefault(ad, {}).get(sid, "complete")
                coverage[ad][sid] = "complete" if prev == "complete" and c["status"] == "complete" else "incomplete"
        notes = [(ad, sid, lim.max_spend, lim.limit["reason"])
                 for sid, (binding, _) in self.current_limits.items() for ad, lim in binding.items()]
        return ConstraintContext([self.req.question] + self.current_limit_texts, self.scopes, case_ads,
                                 self.reachable_deliveries(), rooms, self.req.secondary_operator,
                                 self.req.secondary_limit_pct, set(self.ledger.sources), notes, coverage)


# ======================================================================= tools
def get_request(ctx: CaseContext, case_id: str) -> dict:
    ctx.need_case(case_id)
    r = ctx.req
    mode = rules.booking_mode(r.question)
    out = {
        "case_id": r.case_id, "campaign_id": r.campaign_id, "question": r.question, "as_of": r.as_of,
        "decision_deadline": r.decision_deadline, "budget_usd": r.budget_usd, "objective": r.objective,
        "success_event": r.success_event, "outcome_value_usd": r.outcome_value_usd,
        "incentive_cost_usd": r.incentive_cost_usd,
        "secondary": {"metric": r.secondary_metric, "operator": r.secondary_operator,
                      "limit_pct": r.secondary_limit_pct},
        "booking_mode": {"exclusive_single_reservation": mode.exclusive, "floor_projection": mode.floor_projection},
        "per_ad_unit_values_usd": rules.per_ad_unit_values(r.question),
        "recognised_request_constraints": {
            "enforced": [c.to_json() for c in ctx.request_constraints],
            "note": "Parsed deterministically from the question and already enforced by run_allocator and the "
                    "verifier; do not record them again. Other terms in the question (conditional test rules, "
                    "reference extracts, creative requirements) are not recognised here: record them yourself "
                    "with set_constraints where they apply.",
            "parser_notes": ctx.request_constraint_notes},
        "test_pricing": ctx.test_pricing() | {
            "note": "If priced and you propose a test, call estimate_test_cost (arms = your number of arms) before "
                    "submit_plan; cost and budget fields are copied from it. Unpriced tests need no estimate."},
        "source_ids": [r.case_id],
    }
    ctx.ledger.add_source(r.case_id, "request")
    ctx.ledger.record_numbers({k: out[k] for k in ("budget_usd", "outcome_value_usd", "incentive_cost_usd",
                                                   "secondary", "per_ad_unit_values_usd")}, "request", r.case_id)
    return out


def get_brief(ctx: CaseContext, campaign_id: str) -> dict:
    if campaign_id != ctx.req.campaign_id:
        raise ToolError(f"campaign_id {campaign_id!r} is not this case's campaign")
    brief = ctx.ds.briefs.get(campaign_id)
    if brief is None:
        raise ToolError(f"no brief for {campaign_id}")
    ctx.ledger.add_source(campaign_id, "brief")
    ctx.ledger.add_source(brief["path"], "brief")
    text = brief["text"]
    ctx.ledger.record_numbers([float(x) for x in re.findall(r"USD\s*([\d,]+(?:\.\d+)?)", text.replace(",", ""))],
                              "brief", campaign_id)
    return {"campaign_id": campaign_id, "path": brief["path"], "text": text[:BRIEF_CHARS],
            "source_ids": [campaign_id]}


def get_scopes(ctx: CaseContext, case_id: str) -> dict:
    ctx.need_case(case_id)
    scopes = []
    for sid, s in sorted(ctx.scopes.items()):
        binding, ignored = ctx.current_limits[sid]
        entry = {
            "scope_id": sid, "market": f"{s['country']}/{s['region']}", "audience": s["audience"],
            "channel": s["channel"], "platform": s["platform"], "device": s["device"], "os": s["os"],
            "language": s["language"], "age_band": s["age_band"], "eligible": bool(s["eligible"]),
            "cap_usd": s["max_spend_usd"], "room_usd": None if scope_room(s) == math.inf else scope_room(s),
            "ads_delivered": sorted({d["ad_id"] for d in ctx.ds.scope_deliveries(sid, ctx.req.as_of)}),
            "current_ad_limits": [{"limit_id": l.limit["limit_id"], "ad_id": a, "max_spend_usd": l.limit["max_spend_usd"],
                                   "label": l.rule.kind, "reason": l.limit["reason"][:400]}
                                  for a, l in sorted(binding.items())],
            "ignored_limits": [{"limit_id": l["limit_id"], "ad_id": l["ad_id"], "why": why} for l, why in ignored],
        }
        scopes.append(entry)
        ctx.ledger.add_source(sid, "scope")
        ctx.ledger.add_sources([x["limit_id"] for x in entry["current_ad_limits"]], "ad_limit")
        ctx.ledger.add_sources([x["limit_id"] for x in entry["ignored_limits"]], "ad_limit_ignored")
        ctx.ledger.record_numbers({k: entry[k] for k in ("cap_usd", "room_usd", "current_ad_limits")}, "scope", sid)
    peers = [{"delivery_id": d["delivery_id"], "ad_id": d["ad_id"], "brand": ctx.ds.ads[d["ad_id"]]["brand"],
              "scope_id": d["scope_id"], "delivery_date": d["delivery_date"]}
             for d in sorted(ctx.peer_deliveries.values(), key=lambda x: x["delivery_id"])]
    ctx.ledger.add_sources([p["delivery_id"] for p in peers], "peer_delivery")
    return {"scopes": scopes, "peer_benchmark_deliveries": peers,
            "source_ids": [s["scope_id"] for s in scopes]}


def _delivery_detail(ctx: CaseContext, d: dict) -> dict:
    as_of = ctx.req.as_of
    outs = [o for o in ctx.ds.outcomes_by_delivery.get(d["delivery_id"], []) if o["reported_on"] <= as_of]
    secs = [s for s in ctx.ds.secondary_by_delivery.get(d["delivery_id"], []) if s["reported_on"] <= as_of]
    pending_after = sorted({r.get("report_id") for r in ctx.ds.future_reports(d["delivery_id"], as_of)})
    detail = {
        "delivery_id": d["delivery_id"], "scope_id": d["scope_id"], "ad_id": d["ad_id"],
        "ad_source": ctx.ds.ads[d["ad_id"]]["ad_source"], "delivery_date": d["delivery_date"],
        "spend_usd": d["spend_usd"], "impressions": d["impressions"], "clicks": d["clicks"],
        "interactions": d["interactions"], "video_starts": d["video_starts"],
        "outcome_reports": [{"report_id": o["report_id"], "event": o["event"], "stage": o["stage"], "count": o["count"],
                             "reported_on": o["reported_on"], "settles_on": o["settles_on"],
                             "definition": o["measurement_definition"],
                             "definition_label": rules.classify_definition(o["measurement_definition"])}
                            for o in sorted(outs, key=lambda x: (x["event"], x["reported_on"]))],
        "secondary_reports": [{"report_id": s["report_id"], "metric": s["metric"], "numerator": s["numerator"],
                               "denominator": s["denominator"], "window_days": s["window_days"],
                               "reported_on": s["reported_on"], "settles_on": s["settles_on"]}
                              for s in sorted(secs, key=lambda x: (x["metric"], x["reported_on"]))],
        "reports_published_after_cutoff": len(pending_after),
    }
    led = ctx.ledger
    led.add_source(d["delivery_id"], "delivery")
    led.add_sources([o["report_id"] for o in detail["outcome_reports"]], "outcome_report")
    led.add_sources([s["report_id"] for s in detail["secondary_reports"]], "secondary_report")
    led.record_numbers({k: detail[k] for k in ("spend_usd", "impressions", "clicks", "interactions", "video_starts")},
                       "delivery", d["delivery_id"])
    for o in detail["outcome_reports"]:
        led.add_value(o["count"], f"{o['event']} count", o["report_id"])
    for s in detail["secondary_reports"]:
        led.add_value(s["numerator"], f"{s['metric']} numerator", s["report_id"])
        led.add_value(s["denominator"], f"{s['metric']} denominator", s["report_id"])
        if s["numerator"] is not None and s["denominator"]:
            led.add_derived(100.0 * s["numerator"] / s["denominator"], f"{s['metric']} rate %",
                            "100*numerator/denominator", [s["report_id"]])
    if d["clicks"] is not None and d["impressions"]:
        led.add_derived(100.0 * d["clicks"] / d["impressions"], "CTR %", "100*clicks/impressions", [d["delivery_id"]])
    return detail


def query_performance(ctx: CaseContext, scope_id: str | None = None, ad_id: str | None = None,
                      delivery_id: str | None = None) -> dict:
    if delivery_id:
        return {"delivery": _delivery_detail(ctx, ctx.need_delivery(delivery_id)), "source_ids": [delivery_id]}
    scope = ctx.need_scope(scope_id)
    if ad_id is not None:
        ctx.need_ad(ad_id)
    _, _, finance = resolve_ad_limits(ctx.ds, scope_id, ctx.req.as_of)
    cands = [c for c in build_candidates(ctx.ds, ctx.req, scope, finance) if ad_id is None or c.ad_id == ad_id]
    rows = []
    for c in cands:
        m = c.to_decision_metric()
        reason = c.block_reason()
        if reason:
            m["not_fundable_reason"] = reason
        m["delivery_ids"] = [d["delivery_id"] for d in c.deliveries]
        m["report_ids"] = [x for x in c.source_ids() if not x.startswith("delivery_")]
        rows.append(m)
        ctx.ledger.add_sources(m["delivery_ids"], "delivery")
        ctx.ledger.add_sources(m["report_ids"], "report")
        ctx.ledger.record_numbers({k: m[k] for k in ("spend_usd", "qualifying_outcomes", "primary", "secondary")},
                                  f"perf {c.ad_id}/{scope_id}", m["delivery_ids"][0] if m["delivery_ids"] else None)
    ctx.ledger.add_source(scope_id, "scope")
    return {"scope_id": scope_id, "eligible": bool(scope["eligible"]), "candidates": rows,
            "source_ids": [scope_id] + [d for r in rows for d in r["delivery_ids"]]}


def get_ab_tests(ctx: CaseContext, case_id: str) -> dict:
    ctx.need_case(case_id)
    out = []
    for cid in sorted(ctx.comparisons):
        comp = analyse_comparison(ctx.ds, ctx.req, cid)
        if not comp.completed:
            out.append({"comparison_id": cid, "completed_by_cutoff": False, "reported_on": comp.reported_on})
            continue
        j = comp.to_json()
        out.append(j)
        led = ctx.ledger
        led.add_source(cid, "ab_test")
        for a in comp.arms:
            led.add_sources(a.deliveries, "delivery")
            led.add_sources([d for d, _ in a.excluded], "delivery_excluded")
            led.add_sources(a.report_ids, "report")
        led.record_numbers(j["arms"], f"ab {cid}", cid)
        arms = [a for a in comp.arms if a.cost_per_outcome is not None]
        if len(arms) == 2:
            a, b = arms
            led.add_derived(b.cost_per_outcome - a.cost_per_outcome, f"{cid} CPO difference (arm2-arm1)", "b-a")
            led.add_derived(b.outcomes - a.outcomes, f"{cid} outcome difference", "b-a")
            if a.outcomes:
                led.add_derived(100.0 * (b.outcomes - a.outcomes) / a.outcomes, f"{cid} outcome lift %", "100*(b-a)/a")
                led.add_derived(100.0 * (a.outcomes - b.outcomes) / b.outcomes if b.outcomes else None,
                                f"{cid} outcome lift % (arm1 vs arm2)", "100*(a-b)/b")
            if a.sec_rate_pct is not None and b.sec_rate_pct is not None:
                led.add_derived(b.sec_rate_pct - a.sec_rate_pct, f"{cid} secondary pp difference", "b-a")
    return {"comparisons": out, "source_ids": sorted(c["comparison_id"] for c in out)}


def get_video_segments(ctx: CaseContext, delivery_id: str) -> dict:
    ctx.need_delivery(delivery_id)
    segs = segment_summary(ctx.ds, delivery_id, ctx.req.as_of)
    ctx.ledger.add_source(delivery_id, "delivery")
    for s in segs:
        ctx.ledger.add_source(s["segment_report_id"], "video_segment")
        ctx.ledger.record_numbers({k: s[k] for k in ("start_ms", "end_ms", "playbacks_at_start", "playbacks_at_end",
                                                     "retention_pct", "cta_clicks", "cta_per_100_starts")},
                                  "segment", s["segment_report_id"])
        ctx.ledger.add_value(s["start_ms"] / 1000, "segment start s", s["segment_report_id"])
        ctx.ledger.add_value(s["end_ms"] / 1000, "segment end s", s["segment_report_id"])
    media = _video_media(ctx, ctx.need_delivery(delivery_id)["ad_id"])
    cache = _segment_frame_cache(ctx)
    out_segs = []
    for s in segs:
        frames = [f for m in media for f in segment_frames.frames_in(cache, m, s["start_ms"], s["end_ms"])]
        for f in frames:
            ctx.ledger.add_value(f["t_s"], "frame timestamp s", s["segment_report_id"])
        out_segs.append({**s, "played_frames": frames})
    windows = [(s["start_ms"], s["end_ms"]) for s in segs]
    cov = segment_frames.coverage(cache, media[0], windows) if media and windows else None
    return {"delivery_id": delivery_id, "segments": out_segs, "visual_coverage": cov,
            "note": "timestamps are measured from the start of the linked original video; played_frames are "
                    "described frames inside each played window",
            "source_ids": [s["segment_report_id"] for s in segs]}


def _video_media(ctx: CaseContext, ad_id: str) -> list[str]:
    ad = ctx.ds.ads.get(ad_id) or {}
    return [p.strip() for p in (ad.get("media_path") or "").splitlines() if p.strip().lower().endswith(".mp4")]


def _segment_frame_cache(ctx: CaseContext) -> dict:
    if getattr(ctx, "_seg_cache", None) is None:
        ctx._seg_cache = segment_frames.load_cache()
    return ctx._seg_cache


def played_coverage(ctx: CaseContext, ad_id: str, scope_id: str | None = None) -> dict[str, dict]:
    """{delivery_id: coverage} for this ad's case deliveries that have segment metrics visible at the cutoff."""
    media = _video_media(ctx, ad_id)
    if not media:
        return {}
    cache, out = _segment_frame_cache(ctx), {}
    for d in ctx.deliveries.values():
        if d["ad_id"] != ad_id or (scope_id and d["scope_id"] != scope_id):
            continue
        segs = segment_summary(ctx.ds, d["delivery_id"], ctx.req.as_of)
        if segs:
            out[d["delivery_id"]] = segment_frames.coverage(cache, media[0], [(x["start_ms"], x["end_ms"]) for x in segs])
    return out


def _creative_cache(ctx: CaseContext) -> dict:
    if ctx.creative_cache is None:
        path = CACHE_DIR / "creative_descriptions.json"
        try:
            ctx.creative_cache = json.loads(path.read_text(encoding="utf-8")) if path.exists() else {}
        except (OSError, json.JSONDecodeError) as exc:
            log.warning("creative cache unreadable: %s", exc)
            ctx.creative_cache = {}
    return ctx.creative_cache


def inspect_creative(ctx: CaseContext, ad_id: str) -> dict:
    ad = ctx.need_ad(ad_id)
    media = [p.strip() for p in (ad.get("media_path") or "").splitlines() if p.strip()]
    cache = _creative_cache(ctx)
    files = []
    for p in media:
        entry = cache.get(p)
        files.append({"media_path": p, "type": "video" if p.endswith(".mp4") else "image",
                      "description": entry.get("description") if entry else None,
                      "frames": entry.get("frames") if entry else None,
                      "status": "described" if entry else "not described yet (precompute pending)"})
        ctx.ledger.add_source(p, "media")
    ctx.ledger.add_source(ad_id, "ad")
    for f in files:  # timestamps in frame descriptions become citable numbers
        for fr in f.get("frames") or []:
            ctx.ledger.add_value(fr.get("t_s"), "frame timestamp s", f["media_path"])
    played = {}
    cache = _segment_frame_cache(ctx)
    for did, cov in played_coverage(ctx, ad_id).items():
        frames = [f for a, b in cov["played_windows_s"] for m in _video_media(ctx, ad_id)
                  for f in segment_frames.frames_in(cache, m, round(a * 1000), round(b * 1000))]
        for f in frames:
            ctx.ledger.add_value(f["t_s"], "frame timestamp s", did)
        played[did] = {"scope_id": ctx.deliveries[did]["scope_id"], "visual_coverage": cov, "played_frames": frames}
    return {"ad_id": ad_id, "brand": ad["brand"], "ad_source": ad["ad_source"], "campaign_id": ad["campaign_id"],
            "ad_copy": ad["ad_copy"], "cta": ad["cta"], "media": files,
            "played_footage_by_delivery": played or None,
            "note": "media frames sample the whole file; played_footage_by_delivery shows the footage that actually "
                    "played in each delivery (from segment timestamps)" if played else None,
            "source_ids": [ad_id] + media}


_OPS: dict[str, Callable[[list[float]], float]] = {
    "ratio": lambda v: v[0] / v[1],
    "difference": lambda v: v[0] - v[1],
    "pct_change": lambda v: 100.0 * (v[1] - v[0]) / v[0],
    "pct_of": lambda v: 100.0 * v[0] / v[1],
    "per_100": lambda v: 100.0 * v[0] / v[1],
    "sum": lambda v: sum(v),
    "product": lambda v: math.prod(v),
    "floor": lambda v: float(math.floor(v[0] + 1e-9)),
    "round2": lambda v: r2(v[0]),
}


def calculate(ctx: CaseContext, op: str, operands: list, label: str = "") -> dict:
    if op not in _OPS:
        raise ToolError(f"op must be one of {sorted(_OPS)}")
    if not isinstance(operands, list) or not operands:
        raise ToolError("operands must be a non-empty list of ledger refs (e.g. 'v12') or ledger numbers")
    values, refs = [], []
    for o in operands:
        if isinstance(o, str) and o.startswith("v"):
            lv = ctx.ledger.get(o)
            if lv is None:
                raise ToolError(f"unknown ledger ref {o!r}")
            values.append(lv.value)
            refs.append(o)
        elif isinstance(o, (int, float)) and not isinstance(o, bool):
            if not ctx.ledger.knows_number(o):
                raise ToolError(f"operand {o} was not returned by any tool; pass a ledger ref or a retrieved number")
            values.append(float(o))
            refs.append(str(o))
        else:
            raise ToolError(f"bad operand {o!r}")
    binary = {"ratio", "difference", "pct_change", "pct_of", "per_100"}
    if op in binary and len(values) != 2:
        raise ToolError(f"{op} needs exactly two operands")
    try:
        result = _OPS[op](values)
    except ZeroDivisionError:
        raise ToolError("division by zero") from None
    ref = ctx.ledger.add_derived(result, label or op, f"{op}({', '.join(refs)})", refs)
    return {"op": op, "result": r2(result), "ref": ref, "source_ids": []}


def set_constraints(ctx: CaseContext, constraints: list) -> dict:
    before = len(ctx.constraints.accepted), len(ctx.constraints.rejected)
    validate_constraints(constraints, ctx.constraint_context(), ctx.constraints)
    new_ok = ctx.constraints.accepted[before[0]:]
    new_bad = ctx.constraints.rejected[before[1]:]
    for c in new_ok:
        ctx.ledger.record_numbers({k: v for k, v in c.data.items() if k in ("max_usd", "limit_pct", "n")},
                                  f"constraint {c.cid}")
    return {"accepted": [c.to_json() for c in new_ok], "rejected": new_bad,
            "all_accepted": [c.to_json() for c in ctx.constraints.accepted], "source_ids": []}


def run_allocator(ctx: CaseContext, case_id: str, exclude_ads: list | None = None, notes: str = "") -> dict:
    ctx.need_case(case_id)
    exclude_ads = list(exclude_ads or [])
    for a in exclude_ads:
        ctx.need_ad(a)
    if exclude_ads and not (notes or "").strip():
        raise ToolError("notes are required when excluding ads (say which evidence justifies it)")
    res = allocate(ctx.ds, ctx.req, ctx.constraints, set(exclude_ads))
    ctx.last_alloc = res
    run_id = f"alloc{len(ctx.alloc_runs) + 1}"
    allocations = [a.to_json() | {"limited_by": a.limited_by} for a in res.allocations]
    projections = [{"ad_variant_id": ad, "scope_id": sid, **p.to_json()} for (ad, sid), p in res.projections.items()]
    ctx.alloc_runs.append({"run_id": run_id, "exclude_ads": exclude_ads, "notes": notes,
                           "allocations": allocations, "unallocated": res.unallocated})
    led = ctx.ledger
    led.record_numbers({"allocations": [a["allocation_usd"] for a in allocations], "unallocated": res.unallocated,
                        "projections": projections}, f"allocator {run_id}")
    for p in projections:
        led.add_source(p.get("source_id"), "ad_limit")
    for state in res.scopes:
        led.add_source(state.scope_id, "scope")
    return {"run_id": run_id, "mode": res.mode, "allocations": allocations, "unallocated_budget_usd": res.unallocated,
            "projections": projections, "constraint_hits": res.constraint_hits, "notes": res.notes[:20],
            "source_ids": sorted({a["scope"]["scope_id"] for a in allocations})}


def estimate_test_cost(ctx: CaseContext, arms: int = 2, price_per_arm: float | None = None,
                       fees: float | None = None, start_date: str | None = None,
                       result_deadline_date: str | None = None, required_per_arm: int | None = None,
                       assign_per_arm_per_day: int | None = None, review_days: int | None = None) -> dict:
    if not isinstance(arms, int) or isinstance(arms, bool) or not 2 <= arms <= 4:
        raise ToolError("arms must be an integer from 2 to 4")
    if ctx.last_alloc is None:
        run_allocator(ctx, ctx.req.case_id)
    available = ctx.last_alloc.unallocated
    texts = [ctx.req.question] + ctx.current_limit_texts
    base = test_feasibility(ctx.req, available, ctx.current_limit_texts, arms=arms) or {}

    def stated(x: float) -> bool:  # an override must be a dollar figure written in the request or a current note
        pat = re.compile(r"\$\s?" + re.escape(f"{x:g}") + r"(?![\d.])")
        return any(pat.search(t) for t in texts)

    for name, val in (("price_per_arm", price_per_arm), ("fees", fees)):
        if val is not None and not (val == 0 or stated(float(val))):
            raise ToolError(f"{name}={val} is not stated as a dollar amount in the request or a current limit note")
    per_arm = price_per_arm if price_per_arm is not None else base.get("per_arm_usd")
    fee = fees if fees is not None else (base.get("fees_usd") or 0.0)
    out = {k: v for k, v in base.items() if k != "terms_source"}
    out.update(arms=arms, available_for_test_usd=r2(available), per_arm_usd=per_arm, fees_usd=r2(fee))
    if per_arm is not None:
        est = per_arm * arms + fee
        out.update(estimated_cost_usd=r2(est), fits_budget=est <= available + 1e-9,
                   shortfall_usd=r2(max(0.0, est - available)))
        if price_per_arm is not None:  # the planner chose one of several quotes explicitly
            out.pop("needs_judgement", None)
    else:
        out["estimated_cost_usd"] = None
        out.setdefault("note", "no per-arm price found; pass price_per_arm quoted from the request or a limit note")
    def stated_int(x: int) -> bool:
        words = {v: k for k, v in rules._NUMBER_WORDS.items()}
        pat = re.compile(r"(?<![\d.$])(" + str(x) + (("|" + words[x]) if x in words else "") + r")(?![\d.])", re.I)
        return any(pat.search(t) for t in texts)

    for name, val in (("required_per_arm", required_per_arm), ("assign_per_arm_per_day", assign_per_arm_per_day),
                      ("review_days", review_days)):
        if val is not None and (not isinstance(val, int) or isinstance(val, bool) or val < 0 or not stated_int(val)):
            raise ToolError(f"{name}={val} is not stated in the request or a current limit note")
    req_n = required_per_arm if required_per_arm is not None else base.get("required_per_arm")
    per_day = assign_per_arm_per_day if assign_per_arm_per_day is not None else None
    rev = review_days if review_days is not None else base.get("review_days")
    start = start_date or base.get("start_date")
    if start is not None:
        try:
            date.fromisoformat(start)
        except ValueError:
            raise ToolError("start_date must be YYYY-MM-DD") from None
    if per_day is None and base.get("delivery_days") is not None and required_per_arm is None:
        delivery_days = base["delivery_days"]
    elif req_n and per_day:
        delivery_days = math.ceil(req_n / per_day)
    else:
        delivery_days = None
    if start and delivery_days is not None and rev is not None:
        rd = date.fromisoformat(start) + timedelta(days=delivery_days + rev)
        out.update(start_date=start, delivery_days=delivery_days, review_days=rev, result_date=rd.isoformat())
    deadline = result_deadline_date or out.get("result_deadline") or result_deadline(ctx.req.question,
                                                                                    int(ctx.req.as_of[:4]))
    if deadline and out.get("result_date"):
        out.update(result_deadline=deadline, fits_deadline=out["result_date"] <= deadline)
    ctx.last_test_cost = out
    for k in ("estimated_cost_usd", "available_for_test_usd", "shortfall_usd", "per_arm_usd", "fees_usd"):
        ctx.ledger.add_derived(out.get(k), f"test {k}", "estimate_test_cost")
    ctx.ledger.record_numbers({k: out.get(k) for k in ("delivery_days", "review_days", "required_per_arm",
                                                       "available_per_arm")}, "test terms")
    return out | {"source_ids": []}


# ================================================================== registry
TOOLS: dict[str, Callable[..., dict]] = {
    "get_request": get_request, "get_brief": get_brief, "get_scopes": get_scopes,
    "query_performance": query_performance, "get_ab_tests": get_ab_tests,
    "get_video_segments": get_video_segments, "inspect_creative": inspect_creative, "calculate": calculate,
    "set_constraints": set_constraints, "run_allocator": run_allocator, "estimate_test_cost": estimate_test_cost,
}


def dispatch(ctx: CaseContext, name: str, args: dict | str | None) -> dict:
    """Run one tool call; never raises for model mistakes (returns {"error": ...})."""
    if isinstance(args, str):
        try:
            args = json.loads(args or "{}")
        except json.JSONDecodeError as exc:
            ctx.ledger.log_call(name, {"raw": args[:200]}, False, f"bad JSON: {exc}")
            return {"error": f"arguments are not valid JSON: {exc}"}
    args = args or {}
    fn = TOOLS.get(name)
    if fn is None:
        ctx.ledger.log_call(name, args, False, "unknown tool")
        return {"error": f"unknown tool {name!r}"}
    try:
        result = fn(ctx, **args)
    except ToolError as exc:
        ctx.ledger.log_call(name, args, False, str(exc))
        return {"error": str(exc)}
    except TypeError as exc:  # wrong/missing argument names
        ctx.ledger.log_call(name, args, False, f"bad arguments: {exc}")
        return {"error": f"bad arguments: {exc}"}
    ctx.ledger.log_call(name, args, True, json.dumps(result.get("source_ids", []))[:300])
    return result

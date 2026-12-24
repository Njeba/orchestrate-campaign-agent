"""Evaluator checks: one verdict per case on Evidence, Reasoning and Decision.

The evaluator is separate from the run-time verifier. It judges the finished run from what is on
disk (output rows, traces, run log) and the raw dataset, and it recomputes the facts it judges
with its own code: metrics at the cutoff, eligibility, caps, the secondary limit, test cost and
budget arithmetic. It shares with the agent only the dataset loader and the rule classifiers
(proxy measurement definitions, ad-limit reasons, test terms), because those encode the data's
definitions rather than the agent's decisions. A reference plan from the deterministic allocator
is used for one check (D5), and the report says so.
"""
from __future__ import annotations

import json
import re
from decimal import ROUND_HALF_EVEN, Decimal
from dataclasses import dataclass, field
from typing import Any

from agent import rules
from agent.allocator import allocate, resolve_ad_limits
from agent.comparisons import analyse_comparison, result_deadline
from agent.data import Dataset, Request
from agent.ledger import STRUCTURAL_KEYS

from . import quality, request_constraints

EPS = 0.005
FAIL, WARN, INFO = "fail", "warn", "info"
# Compliance checks that do not cap the quality score: request-text constraint findings are reported as
# compliance (they fail the Decision dimension and the verdict) but never adjust quality, whose frozen
# weights and inputs stay exactly as approved.
QUALITY_INDEPENDENT = frozenset({"request_constraints", "constraint_quotes"})
HEDGE_RE = re.compile(r"\b(both|together|whole|combined|bundle|more than one|cannot (?:be )?isolat|not isolat|"
                      r"two changes|several changes|all changes)", re.I)
GENERIC_METRIC_WORDS = {"rate", "seven", "first", "eligible", "eligibility", "percent", "share", "order", "orders"}
TIME_RE = re.compile(r"\b\d{1,2}:\d{2}(?:\.\d+)?\b|\b\d+(?:\.\d+)?\s?(?:s|sec|secs|seconds)\b", re.I)


@dataclass
class Check:
    name: str
    ok: bool | None          # None = not applicable
    reason: str
    severity: str = FAIL     # what ok=False means: fail | warn | info

    @property
    def failed(self) -> bool:
        return self.ok is False and self.severity == FAIL

    @property
    def warned(self) -> bool:
        return self.ok is False and self.severity == WARN


@dataclass
class CaseVerdict:
    case_id: str
    status: str                               # model | model_retry | fallback | abstain | missing
    evidence: list[Check] = field(default_factory=list)
    reasoning: list[Check] = field(default_factory=list)
    decision: list[Check] = field(default_factory=list)
    steps: str = ""
    failure: str | None = None
    crashed: bool = False
    sample: dict[str, Any] | None = None
    quality: int | None = None
    completeness: int | None = None
    deductions: list[tuple[int, str, str]] = field(default_factory=list)
    signals: dict[str, Any] = field(default_factory=dict)
    semantic: list[dict[str, Any]] = field(default_factory=list)   # model-judged results (judge.py); empty = not judged
    analyzed: int = 0                                              # analyzed comparisons in the row
    request_constraints: dict[str, Any] = field(default_factory=dict)  # parsed request-text constraints

    def to_json(self) -> dict[str, Any]:
        return {"case_id": self.case_id, "status": self.status, "verdict": self.verdict,
                "evidence": self.dim(self.evidence), "reasoning": self.dim(self.reasoning),
                "decision": self.dim(self.decision), "completeness": self.completeness, "quality": self.quality,
                "failed_checks": [c.name for c in self.all_checks() if c.failed],
                "warnings": [c.name for c in self.all_checks() if c.warned],
                "deductions": [list(d) for d in self.deductions], "semantic": self.semantic,
                "signals": self.signals, "analyzed": self.analyzed,
                "request_constraints": self.request_constraints}

    @staticmethod
    def dim(checks: list[Check]) -> str:
        if not checks or all(c.ok is None for c in checks):
            return "n/a"
        return "fail" if any(c.failed for c in checks) else "pass"

    @property
    def verdict(self) -> str:
        if self.status == "missing":
            return "MISSING"
        if self.status == "abstain":
            return "ABSTAIN" if not any(c.failed for c in self.decision) else "FAIL"
        dims = [self.dim(x) for x in (self.evidence, self.reasoning, self.decision)]
        return "FAIL" if "fail" in dims else "PASS"

    def all_checks(self) -> list[Check]:
        return self.evidence + self.reasoning + self.decision


# ============================================================ raw lookups
class Raw:
    """Independent indexes over the raw tables."""

    def __init__(self, ds: Dataset):
        self.ds = ds
        t = ds.tables
        self.scope = {r["scope_id"]: r for r in t["case_scopes"]}
        self.delivery = {r["delivery_id"]: r for r in t["delivery_report"]}
        self.outcome = {r["report_id"]: r for r in t["outcome_reports"]}
        self.secondary = {r["report_id"]: r for r in t["secondary_reports"]}
        self.limit = {r["limit_id"]: r for r in t["ad_limits"]}
        self.segment = {r["segment_report_id"]: r for r in t["video_segment_metrics"]}
        self.ad = {r["ad_id"]: r for r in t["ads"]}
        self.ab: dict[str, list[dict]] = {}
        for r in t["ab_tests"]:
            self.ab.setdefault(r["comparison_id"], []).append(r)
        self.out_by_del: dict[str, list[dict]] = {}
        for r in t["outcome_reports"]:
            self.out_by_del.setdefault(r["delivery_id"], []).append(r)
        self.sec_by_del: dict[str, list[dict]] = {}
        for r in t["secondary_reports"]:
            self.sec_by_del.setdefault(r["delivery_id"], []).append(r)
        self.brief_paths = {cid: b["path"] for cid, b in ds.briefs.items()}

    # ------------------------------------------------------------ records
    def _delivery_belongs(self, did: str, req: Request) -> bool:
        d = self.delivery.get(did)
        if d is None:
            return False
        sc = self.scope.get(d["scope_id"], {})
        if sc.get("case_id") == req.case_id:
            return True
        ad = self.ad.get(d["ad_id"], {})
        return sc.get("case_id") is None and ad.get("campaign_id") == req.campaign_id  # peer benchmark

    def resolve(self, sid: str, req: Request) -> tuple[bool, bool, str | None, str]:
        """(exists, belongs to the case, date or None, kind)."""
        if sid == req.case_id:
            return True, True, None, "request"
        if sid in self.brief_paths or sid in self.brief_paths.values():
            mine = sid == req.campaign_id or sid == self.brief_paths.get(req.campaign_id)
            return True, mine, None, "brief"
        if sid in self.scope:
            return True, self.scope[sid]["case_id"] == req.case_id, None, "scope"
        if sid in self.delivery:
            return True, self._delivery_belongs(sid, req), self.delivery[sid]["delivery_date"], "delivery"
        for table, kind in ((self.outcome, "outcome_report"), (self.secondary, "secondary_report"),
                            (self.segment, "video_segment")):
            if sid in table:
                r = table[sid]
                return True, self._delivery_belongs(r["delivery_id"], req), r["reported_on"], kind
        if sid in self.limit:
            r = self.limit[sid]
            return True, self.scope.get(r["scope_id"], {}).get("case_id") == req.case_id, r["reported_on"], "ad_limit"
        if sid in self.ab:
            rows = self.ab[sid]
            mine = any(self._delivery_belongs(r["delivery_id"], req) for r in rows)
            return True, mine, max(r["reported_on"] for r in rows), "ab_test"
        if sid in self.ad:
            return True, self.ad[sid]["campaign_id"] == req.campaign_id, None, "ad"
        mine_media = [a for a in self.ad.values() if a["campaign_id"] == req.campaign_id and
                      sid in media_paths(a.get("media_path"))]
        if mine_media:
            return True, True, None, "media"
        if sid.startswith("assets/") or sid.startswith("creatives/"):
            return True, False, None, "media"
        return False, False, None, "unknown"

    # ------------------------------------------------------------ metrics
    def _visible(self, rows: list[dict], as_of: str) -> list[dict]:
        return sorted((r for r in rows if r["reported_on"] <= as_of), key=lambda r: (r["reported_on"], r["report_id"]))

    def metric(self, req: Request, ad_id: str, scope_id: str, limit: float | None = None) -> dict[str, Any]:
        """Recompute a decision metric from raw rows at the cutoff."""
        dels = [d for d in self.delivery.values() if d["scope_id"] == scope_id and d["ad_id"] == ad_id
                and d["delivery_date"] <= req.as_of]
        spend = sum(float(d["spend_usd"]) for d in dels)
        o_status, outcomes = set(), 0
        s_status, num, den = set(), 0, 0
        for d in dels:
            hist = [r for r in self._visible(self.out_by_del.get(d["delivery_id"], []), req.as_of)
                    if r["event"] == req.success_event]
            reading = "unavailable"
            for r in reversed(hist):
                if rules.classify_definition(r.get("measurement_definition")) == rules.DEF_PROXY:
                    continue
                if r["count"] is None:
                    reading = "pending"
                else:
                    reading = "confirmed"
                    outcomes += int(r["count"])
                break
            o_status.add(reading)
            shist = [r for r in self._visible(self.sec_by_del.get(d["delivery_id"], []), req.as_of)
                     if r["metric"] == req.secondary_metric]
            if not shist:
                s_status.add("unavailable")
            else:
                r = shist[-1]
                if r["numerator"] is None:
                    s_status.add("pending")
                elif not r["denominator"]:
                    s_status.add("unavailable")
                else:
                    s_status.add("confirmed")
                    num += int(r["numerator"])
                    den += int(r["denominator"])
        prim = "confirmed" if o_status == {"confirmed"} else ("pending" if "pending" in o_status else "unavailable")
        # the contract's "unavailable": no usable value, e.g. a zero denominator (cost per outcome with 0 outcomes)
        prim_value_status = "unavailable" if (prim == "confirmed" and outcomes == 0
                                              and req.objective == "cost_per_outcome") else prim
        sec = "confirmed" if s_status == {"confirmed"} else ("pending" if "pending" in s_status else "unavailable")
        rate = 100.0 * num / den if sec == "confirmed" and den else None
        lim = req.secondary_limit_pct if limit is None else limit
        meets = None
        if rate is not None:
            meets = rate <= lim + 1e-9 if req.secondary_operator == "<=" else rate >= lim - 1e-9
        return {"deliveries": [d["delivery_id"] for d in dels], "spend_usd": spend,
                "qualifying_outcomes": outcomes if prim == "confirmed" else None, "primary_status": prim,
                "primary_value_status": prim_value_status,
                "secondary_status": sec, "secondary_rate": rate, "meets_limit": meets}


def media_paths(value: Any) -> list[str]:
    """The media files of an ad. The dataset separates several files with newlines (the agent's tools split
    on lines); a semicolon is accepted too, and mixed or CRLF lists work. Blank entries are dropped."""
    return [p.strip() for p in re.split(r"[;\r\n]+", str(value or "")) if p.strip()]


def cents(x: float) -> float:
    """The contract's 2-decimal rounding (ties to even, as every tie in sample_output.csv shows)."""
    return float(Decimal(repr(float(x))).quantize(Decimal("0.01"), rounding=ROUND_HALF_EVEN))


def _same_cents(reported: Any, exact: float) -> bool:
    return isinstance(reported, (int, float)) and not isinstance(reported, bool) and abs(float(reported) - cents(exact)) < 1e-9


def _close(a: Any, b: Any, tol: float = EPS) -> bool:
    if a is None or b is None:
        return a is None and b is None
    return abs(float(a) - float(b)) <= tol


def _pairs(rows: list[dict]) -> dict[tuple[str, str], float]:
    out: dict[tuple[str, str], float] = {}
    for a in rows:
        key = (a.get("ad_variant_id"), (a.get("scope") or {}).get("scope_id"))
        out[key] = out.get(key, 0.0) + float(a.get("allocation_usd") or 0)
    return out


def _leaf_numbers(obj: Any, key: str = "") -> list[tuple[str, float]]:
    if isinstance(obj, bool) or obj is None:
        return []
    if isinstance(obj, (int, float)):
        return [] if key in STRUCTURAL_KEYS else [(key, float(obj))]
    if isinstance(obj, dict):
        return [x for k, val in obj.items() for x in _leaf_numbers(val, k)]
    if isinstance(obj, list):
        return [x for val in obj for x in _leaf_numbers(val, key)]
    return []


def _one_step(x: float, known: list[float]) -> bool:
    """x is one arithmetic step from two known numbers of the same object (evaluator's own rule)."""
    target = cents(x)
    for i, a in enumerate(known):
        for b in known[i + 1:] + known[:i]:
            outs = [a + b, a - b, a * b]
            if b:
                outs += [a / b, 100 * a / b, 100 * (a - b) / b]
            if any(abs(cents(o) - target) < 1e-9 for o in outs):
                return True
    return False


def _steps(trace: dict | None, status: str) -> str:
    if not trace:
        return "no trace"
    names: list[str] = []
    for c in trace.get("ledger", {}).get("calls", []):
        label = c["tool"] + ("" if c.get("ok") else "(error)")
        if names and names[-1].split("×")[0] == label:
            base, _, n = names[-1].partition("×")
            names[-1] = f"{base}×{int(n or 1) + 1}"
        else:
            names.append(label)
    end = {"model": "plan submitted by model", "model_retry": "plan submitted by model after one verifier retry",
           "fallback": "deterministic fallback row", "abstain": "abstain row"}.get(status, status)
    return " → ".join(names + [end])


# ============================================================ evaluation
class Evaluator:
    def __init__(self, ds: Dataset):
        self.ds = ds
        self.raw = Raw(ds)
        self.reference = False

    # --------------------------------------------------------------- case
    def evaluate(self, req: Request, row: dict[str, str] | None, trace: dict | None, status: str,
                 failure: str | None = None, crashed: bool = False,
                 expected: dict[str, str] | None = None) -> CaseVerdict:
        v = CaseVerdict(req.case_id, status if row else "missing", failure=failure, crashed=crashed)
        if row is None:
            v.decision.append(Check("row_present", False, "no output row for this case"))
            return v
        self.reference = status == "reference"   # official answers: no trace exists, retrieval checks are n/a
        v.steps = "reference answer (no agent trace)" if self.reference else _steps(trace, status)
        try:
            p = {k: (json.loads(row[k]) if k.endswith("_json") else row[k]) for k in row}
            p["unallocated_budget_usd"] = float(row["unallocated_budget_usd"])
        except (ValueError, KeyError, TypeError, json.JSONDecodeError) as exc:
            v.decision.append(Check("row_parses", False, f"row does not parse: {type(exc).__name__}: {exc}"))
            v.quality, v.completeness = 0, 0
            return v
        shape = [k for k in p if k.endswith("_json") and not (isinstance(p[k], list) and all(isinstance(x, dict) for x in p[k]))]
        if shape:
            v.decision.append(Check("row_parses", False, f"cells that are not JSON arrays of objects: {shape}"))
            v.quality, v.completeness = 0, 0
            return v
        if status == "abstain":
            self._decision_budget(req, p, v)
            v.decision.append(Check("abstain_empty", not p["allocations_json"],
                                    "abstain row allocates nothing" if not p["allocations_json"]
                                    else "abstain row allocates budget"))
            v.evidence.append(Check("evidence", None, "not applicable to an abstain row"))
            v.reasoning.append(Check("reasoning", None, "not applicable to an abstain row"))
        else:
            cons = (trace or {}).get("constraints", {}).get("accepted", [])
            override = next((c["limit_pct"] for c in cons if c["kind"] == "secondary_limit_override"), None)
            self._evidence(req, p, trace, v)
            self._reasoning(req, p, trace, v, override)
            self._decision(req, p, trace, v, cons, override)
        self._quality(req, p, trace, v, status == "abstain")
        if expected is not None:
            v.sample = self.sample_match(p, expected)
        return v

    # ------------------------------------------------------------ evidence
    def _evidence(self, req: Request, p: dict, trace: dict | None, v: CaseVerdict) -> None:
        raw = self.raw
        sources = list((trace or {}).get("ledger", {}).get("sources", []))
        if self.reference:
            sources = [r.get("source_id") for r in p["evidence_refs_json"]]   # what the answer shows it used
        elif trace is None:
            v.evidence.append(Check("trace_present", False, "no trace: retrieval cannot be reviewed"))
        brief_ok = req.campaign_id in sources or raw.brief_paths.get(req.campaign_id) in sources
        v.evidence.append(Check("brief_retrieved", None if self.reference else brief_ok,
                                "retrieval not recorded for a reference answer" if self.reference else
                                f"brief for {req.campaign_id} " + ("was retrieved" if brief_ok else "was never retrieved")))
        refs = p["evidence_refs_json"]
        bad_scope, late, unknown = [], [], []
        for r in refs:
            sid = r.get("source_id")
            exists, mine, date, _ = raw.resolve(str(sid), req)
            if not exists:
                unknown.append(sid)
            elif not mine:
                bad_scope.append(sid)
            elif date is not None and date > req.as_of:
                late.append(sid)
        v.evidence.append(Check("refs_nonempty", bool(refs), f"{len(refs)} evidence references"))
        v.evidence.append(Check("refs_exist", not unknown, "all cited ids exist in the data" if not unknown
                                else f"unknown ids cited: {unknown[:5]}"))
        v.evidence.append(Check("refs_in_case", not bad_scope, "all cited records belong to this case or its "
                                "campaign's peer benchmarks" if not bad_scope else f"records from outside the case: {bad_scope[:5]}"))
        v.evidence.append(Check("refs_before_cutoff", not late, f"all dated citations are on or before {req.as_of}"
                                if not late else f"cited records reported after the cutoff: {late[:5]}"))
        leaked = []
        for sid in sources:
            exists, _, date, kind = raw.resolve(str(sid), req)
            if exists and date is not None and date > req.as_of and kind != "ad_limit":
                leaked.append(sid)
        v.evidence.append(Check("retrieval_before_cutoff", None if self.reference else not leaked,
                                "retrieval not recorded for a reference answer" if self.reference else
                                "no record after the cutoff was retrieved"
                                if not leaked else f"retrieved post-cutoff records: {leaked[:5]}"))
        eligible = [s for s, r in raw.scope.items() if r["case_id"] == req.case_id and r["eligible"]]
        missing = [s for s in eligible if s not in sources]
        v.evidence.append(Check("eligible_scopes_reviewed", None if self.reference else not missing,
                                "retrieval not recorded for a reference answer" if self.reference else
                                f"all {len(eligible)} eligible scopes reviewed"
                                if not missing else f"eligible scopes never retrieved: {missing}"))
        cited = {r.get("source_id") for r in refs}
        unsupported = []
        for (ad, scope), _ in _pairs(p["allocations_json"]).items():
            ids = set()
            for d in raw.delivery.values():
                if d["ad_id"] == ad and d["scope_id"] == scope and d["delivery_date"] <= req.as_of:
                    ids.add(d["delivery_id"])
                    ids |= {r["report_id"] for r in raw.out_by_del.get(d["delivery_id"], [])}
                    ids |= {r["report_id"] for r in raw.sec_by_del.get(d["delivery_id"], [])}
            if not ids & cited:
                unsupported.append(f"{ad}/{scope}")
        v.evidence.append(Check("funded_lines_cited", not unsupported, "every funded line cites its own delivery "
                                "records" if not unsupported else f"funded without cited records: {unsupported}"))
        named = set(re.findall(r"delivery_\d+", req.question))
        uncited = sorted(n for n in named if n in raw.delivery and n not in sources)
        v.evidence.append(Check("named_deliveries_retrieved", not uncited, "deliveries named in the request were "
                                "retrieved" if not uncited else f"named deliveries not retrieved: {uncited}", WARN))

    # ----------------------------------------------------------- reasoning
    def _reasoning(self, req: Request, p: dict, trace: dict | None, v: CaseVerdict, override: float | None) -> None:
        raw = self.raw
        mism = []
        for m in p["decision_metrics_json"]:
            ad, scope = m.get("ad_variant_id"), (m.get("scope") or {}).get("scope_id")
            exp = raw.metric(req, ad, scope, override)
            prim, sec = m.get("primary") or {}, m.get("secondary") or {}
            # spend_usd and qualifying_outcomes are optional in the contract (output_json.md: name, value, unit,
            # status are required); they are checked only when reported
            if "spend_usd" in m and not _close(m.get("spend_usd"), exp["spend_usd"]):
                mism.append(f"{ad}/{scope} spend {m.get('spend_usd')} vs {exp['spend_usd']:g}")
            if prim.get("status") not in (exp["primary_value_status"], "partial_window", "projected"):
                mism.append(f"{ad}/{scope} primary status {prim.get('status')} vs {exp['primary_value_status']}")
            elif exp["primary_status"] == "confirmed" and "qualifying_outcomes" in m \
                    and m.get("qualifying_outcomes") != exp["qualifying_outcomes"]:
                mism.append(f"{ad}/{scope} outcomes {m.get('qualifying_outcomes')} vs {exp['qualifying_outcomes']}")
            if prim.get("status") == "confirmed" and exp["qualifying_outcomes"]:
                n = exp["qualifying_outcomes"]
                if req.objective == "cost_per_outcome" and not _same_cents(prim.get("value"), exp["spend_usd"] / n):
                    mism.append(f"{ad}/{scope} cost per outcome {prim.get('value')} vs {exp['spend_usd'] / n:.2f}")
                if req.objective == "max_confirmed_outcomes" and not _close(prim.get("value"), n):
                    mism.append(f"{ad}/{scope} outcomes value {prim.get('value')} vs {n}")
                if req.objective == "net_value" and prim.get("unit_value_usd") is not None:
                    net = n * float(prim["unit_value_usd"]) - exp["spend_usd"]
                    if not _same_cents(prim.get("value"), net):
                        mism.append(f"{ad}/{scope} net value {prim.get('value')} vs {net:.2f}")
            if sec.get("status") != exp["secondary_status"]:
                mism.append(f"{ad}/{scope} secondary status {sec.get('status')} vs {exp['secondary_status']}")
            elif exp["secondary_rate"] is not None:
                if not _same_cents(sec.get("value"), exp["secondary_rate"]):
                    mism.append(f"{ad}/{scope} secondary {sec.get('value')} vs {exp['secondary_rate']:.2f}")
                if sec.get("meets_limit") is not exp["meets_limit"]:
                    mism.append(f"{ad}/{scope} meets_limit {sec.get('meets_limit')} vs {exp['meets_limit']}")
        n_metrics = len(p["decision_metrics_json"])
        v.reasoning.append(Check("metrics_recomputed", not mism and n_metrics > 0,
                                 f"{n_metrics} decision metrics match an independent recomputation at the cutoff"
                                 if not mism and n_metrics else
                                 ("no decision metrics reported" if not n_metrics else "; ".join(mism[:4]))))
        reported = {(m.get("ad_variant_id"), (m.get("scope") or {}).get("scope_id")) for m in p["decision_metrics_json"]}
        absent = [f"{a}/{s}" for (a, s) in _pairs(p["allocations_json"]) if (a, s) not in reported]
        v.reasoning.append(Check("funded_lines_measured", not absent, "every funded line has a decision metric"
                                 if not absent else f"funded lines without a metric: {absent}"))
        # ------------------------------------------------------ comparisons
        analyzed = [c for c in p["comparisons_json"] if c.get("status") == "analyzed"]
        v.analyzed = len(analyzed)
        problems, hedges = [], []
        for c in analyzed:
            cid = c.get("comparison_id")
            exists, mine, date, kind = raw.resolve(str(cid), req)
            if kind != "ab_test" or not mine:
                problems.append(f"{cid} is not a comparison of this case")
            elif date > req.as_of:
                problems.append(f"{cid} completed after the cutoff")
            else:
                res = analyse_comparison(self.ds, req, cid)
                if res is not None and not res.isolates_single_change and not HEDGE_RE.search(str(c.get("finding", ""))):
                    hedges.append(cid)
        v.reasoning.append(Check("comparisons_valid", not problems if analyzed else None,
                                 (f"{len(analyzed)} analyzed comparisons are the case's own and complete by the cutoff"
                                  if analyzed else "no analyzed comparisons") if not problems else "; ".join(problems[:3])))
        v.reasoning.append(Check("credit_isolated", not hedges, "no element credited from a multi-change comparison"
                                 if not hedges else f"finding credits one element though several changed: {hedges}", WARN))
        case_tests = [cid for cid, rows in raw.ab.items()
                      if any(raw.scope.get(raw.delivery[r["delivery_id"]]["scope_id"], {}).get("case_id") == req.case_id
                             for r in rows if r["delivery_id"] in raw.delivery)
                      and max(r["reported_on"] for r in rows) <= req.as_of]
        unused = [cid for cid in case_tests if cid not in {c.get("comparison_id") for c in analyzed}]
        v.reasoning.append(Check("completed_comparisons_used", not unused, "all completed comparisons were analyzed"
                                 if not unused else f"completed comparisons not reported: {unused}", WARN))
        # ------------------------------------------------------ proposed test
        texts = [req.question] + [r["reason"] for r in raw.limit.values()
                                  if raw.scope.get(r["scope_id"], {}).get("case_id") == req.case_id
                                  and r["reported_on"] <= req.as_of and (r["effective_on"] or "") <= req.as_of]
        terms = rules.test_terms(texts, int(req.as_of[:4]))
        proposed = [c for c in p["comparisons_json"] if c.get("status") == "proposed"]
        if terms.per_arm_usd is None:
            v.reasoning.append(Check("test_cost", None, "the request does not price a test"))
        elif not proposed:
            v.reasoning.append(Check("test_cost", False, "the request prices a test but no test is proposed"))
        else:
            c = proposed[0]
            issues = []
            avail = p["unallocated_budget_usd"]
            if terms.has_alternatives:
                if "estimated_cost_usd" not in c or "fits_budget" not in c:
                    issues.append("alternative quotes need a costed choice")
            else:
                arms = max(2, len(c.get("arms") or []))
                cost = terms.per_arm_usd * arms + (terms.fees_usd or 0.0)
                if not _close(c.get("estimated_cost_usd"), cost):
                    issues.append(f"estimated cost {c.get('estimated_cost_usd')} vs {cost:g}")
                if not _close(c.get("available_for_test_usd"), avail):
                    issues.append(f"available {c.get('available_for_test_usd')} vs unallocated {avail:g}")
                if c.get("fits_budget") is not (cost <= avail + 1e-9):
                    issues.append(f"fits_budget {c.get('fits_budget')} but cost {cost:g} vs available {avail:g}")
            if result_deadline(req.question, int(req.as_of[:4])) and "fits_deadline" not in c:
                issues.append("the request sets a result date but timing is not assessed")
            v.reasoning.append(Check("test_cost", not issues, "proposed test cost and timing check out against the "
                                     "request" if not issues else "; ".join(issues)))
        weak = []
        for i, c in enumerate(proposed):
            miss = [k for k, ok in (("arms (two or more)", isinstance(c.get("arms"), list) and len([a for a in c["arms"] if str(a).strip()]) >= 2),
                                    ("held_fixed", isinstance(c.get("held_fixed"), list) and any(str(x).strip() for x in c["held_fixed"])),
                                    ("decision_rule", bool(str(c.get("decision_rule") or "").strip()))) if not ok]
            if miss:
                weak.append(f"test #{i} lacks {', '.join(miss)}")
        v.reasoning.append(Check("test_design", not weak if proposed else None,
                                 "proposed tests name their arms, what is held fixed and a decision rule" if proposed and not weak
                                 else ("no test proposed" if not proposed else "; ".join(weak))))
        # ------------------------------------------------------ creative claims
        calls = (trace or {}).get("ledger", {}).get("calls", [])
        inspected = {c["args"].get("ad_id") for c in calls if c["tool"] == "inspect_creative" and c.get("ok")}
        seg_dels = {c["args"].get("delivery_id") for c in calls if c["tool"] == "get_video_segments" and c.get("ok")}
        seg_ads = {raw.delivery[d]["ad_id"] for d in seg_dels if d in raw.delivery}
        if self.reference:   # no trace: count the ads whose records, segments or media the answer itself cites
            for sid in [r.get("source_id") for r in p["evidence_refs_json"]] + \
                       [c.get("source_id") for c in p["creative_recommendations_json"]]:
                sid = str(sid)
                if sid in raw.ad:
                    inspected.add(sid)
                for tbl in (raw.segment, raw.outcome, raw.secondary):
                    if sid in tbl and tbl[sid]["delivery_id"] in raw.delivery:
                        (seg_ads if tbl is raw.segment else inspected).add(raw.delivery[tbl[sid]["delivery_id"]]["ad_id"])
                if sid in raw.delivery:
                    inspected.add(raw.delivery[sid]["ad_id"])
                for a in raw.ad.values():
                    if sid in media_paths(a.get("media_path")):
                        inspected.add(a["ad_id"])
        cmp_ads = set()
        for c in analyzed:
            for r in raw.ab.get(c.get("comparison_id"), []):
                if r["delivery_id"] in raw.delivery:
                    cmp_ads.add(raw.delivery[r["delivery_id"]]["ad_id"])
        unsupported = []
        for i, rec in enumerate(p["creative_recommendations_json"]):
            ad = rec.get("ad_variant_id")
            text = " ".join(str(rec.get(k, "")) for k in ("element", "proposed_change", "reason", "reference"))
            sid = rec.get("source_id")
            if sid is not None:
                exists, mine, date, _ = raw.resolve(str(sid), req)
                if not (exists and mine and (date is None or date <= req.as_of)):
                    unsupported.append(f"#{i} cites {sid}")
                    continue
            if ad is not None and ad not in inspected | seg_ads | cmp_ads:
                unsupported.append(f"#{i} {ad} has no creative, segment or comparison evidence")
            elif TIME_RE.search(text) and ad is not None and ad not in seg_ads | inspected:
                unsupported.append(f"#{i} names a timestamp without segment or frame evidence")
        n_rec = len(p["creative_recommendations_json"])
        v.reasoning.append(Check("creative_claims_supported", not unsupported if n_rec else None,
                                 f"{n_rec} creative recommendations backed by retrieved evidence" if n_rec and not unsupported
                                 else ("no creative recommendations" if not n_rec else "; ".join(unsupported[:3]))))
        self._ledger_claims(req, p, trace, v)
        rat = p["rationale"].lower()
        stems = [w[:5] for w in req.secondary_metric.lower().split("_") if len(w) > 3 and w not in GENERIC_METRIC_WORDS]
        lim = f"{req.secondary_limit_pct:g}"
        mentions = (any(st in rat for st in stems) or bool(re.search(rf"\b{re.escape(lim)}\s?(?:%|percent)", rat))
                    or bool(re.search(r"\b(?:limit|floor|ceiling|cap|threshold|secondary)\b", rat)))
        # INFO, not a deduction: an official worked example (case_12) omits the limit from its rationale
        v.reasoning.append(Check("rationale_covers_limit", mentions, "rationale addresses the secondary limit"
                                 if mentions else "rationale does not mention the secondary metric or its limit", INFO))

    # ------------------------------------------------- ledger-backed claims
    def _ledger_claims(self, req: Request, p: dict, trace: dict | None, v: CaseVerdict) -> None:
        if self.reference:
            v.reasoning.append(Check("claims_cite_ledger", None, "no ledger for a reference answer"))
            v.reasoning.append(Check("numbers_traceable", None, "no ledger for a reference answer"))
            return
        if trace is None:
            v.reasoning.append(Check("claims_cite_ledger", False, "no trace: citations cannot be matched to retrieval"))
            v.reasoning.append(Check("numbers_traceable", False, "no trace: numbers cannot be matched to retrieval"))
            return
        sources = set(trace.get("ledger", {}).get("sources", []))
        cited = [r.get("source_id") for r in p["evidence_refs_json"]]
        cited += [c.get("source_id") for c in p["creative_recommendations_json"] if c.get("source_id") is not None]
        cited += [c.get("comparison_id") for c in p["comparisons_json"] if c.get("status") == "analyzed"]
        not_retrieved = [x for x in cited if x not in sources]
        v.reasoning.append(Check("claims_cite_ledger", not not_retrieved,
                                 f"all {len(cited)} cited ids were returned by the agent's tools" if not not_retrieved
                                 else f"cited ids never retrieved: {not_retrieved[:5]}"))
        known = {cents(x["value"]) for x in trace.get("ledger", {}).get("values", {}).values()
                 if isinstance(x.get("value"), (int, float)) and not isinstance(x.get("value"), bool)}
        known |= {cents(req.budget_usd), cents(req.secondary_limit_pct), cents(p["unallocated_budget_usd"])}
        bad = []
        for col in ("decision_metrics_json", "comparisons_json"):
            for i, obj in enumerate(p[col]):
                nums = _leaf_numbers(obj)
                local = [x for _, x in nums if cents(x) in known]
                for key, x in nums:
                    if cents(x) in known or _one_step(x, local):
                        continue
                    bad.append(f"{col}[{i}].{key}={x:g}")
        v.reasoning.append(Check("numbers_traceable", not bad, "every reported number is a retrieved value or one "
                                 "calculation step from two of them" if not bad else f"untraceable numbers: {bad[:4]}"))

    # ------------------------------------------------------------- quality
    def _quality(self, req: Request, p: dict, trace: dict | None, v: CaseVerdict, abstained: bool) -> None:
        raw = self.raw
        named = sorted(n for n in set(re.findall(r"delivery_\d+", req.question)) if n in raw.delivery)
        texts = [req.question] + [r["reason"] for r in raw.limit.values()
                                  if raw.scope.get(r["scope_id"], {}).get("case_id") == req.case_id
                                  and r["reported_on"] <= req.as_of and (r["effective_on"] or "") <= req.as_of]
        priced = rules.test_terms(texts, int(req.as_of[:4])).per_arm_usd is not None
        sig = quality.signals(req.question, priced, named)
        v.signals = {"test_justified": sig.test_justified, "test_reason": sig.test_reason,
                     "creative_justified": sig.creative_justified, "creative_reason": sig.creative_reason,
                     "conditional": sig.conditional, "named_deliveries": named}
        if abstained:
            v.completeness, v.quality, v.deductions = quality.score(
                sig, has_test=False, has_creative=False, unused_cmp=[], named_not_retrieved=[], named_not_cited=[],
                secondary_uncited=[], thin_findings=[], warnings=[], compliance_failed=False, abstained=True)
            return
        cited = {r.get("source_id") for r in p["evidence_refs_json"]}
        sources = cited if self.reference else set((trace or {}).get("ledger", {}).get("sources", []))
        unused = next((c.reason.split(": ", 1)[1].split(", ") for c in v.reasoning
                       if c.name == "completed_comparisons_used" and c.ok is False), [])
        unused = [u.strip("[]' ") for u in unused]
        sec_uncited = []
        for (ad, scope) in _pairs(p["allocations_json"]):
            ids = {r["report_id"] for d in raw.delivery.values() if d["ad_id"] == ad and d["scope_id"] == scope
                   and d["delivery_date"] <= req.as_of for r in raw.sec_by_del.get(d["delivery_id"], [])}
            if ids and not ids & cited:
                sec_uncited.append(f"{ad}/{scope}")
        thin = [c.get("comparison_id") for c in p["comparisons_json"]
                if c.get("status") == "analyzed" and not re.search(r"\d", str(c.get("finding", "")))]
        counted = {"completed_comparisons_used", "named_deliveries_retrieved"}
        warnings = [f"{c.name}: {c.reason}" for c in v.all_checks() if c.warned and c.name not in counted]
        v.completeness, v.quality, v.deductions = quality.score(
            sig, has_test=any(c.get("status") == "proposed" for c in p["comparisons_json"]),
            has_creative=bool(p["creative_recommendations_json"]), unused_cmp=unused,
            named_not_retrieved=[n for n in named if n not in sources],
            named_not_cited=[n for n in named if n in sources and n not in cited],
            secondary_uncited=sec_uncited, thin_findings=thin, warnings=warnings,
            compliance_failed=any(c.failed for c in v.all_checks() if c.name not in QUALITY_INDEPENDENT),
            abstained=False)

    # ------------------------------------------------------------ decision
    def _decision_budget(self, req: Request, p: dict, v: CaseVerdict) -> None:
        allocs = p["allocations_json"]
        amounts = [a.get("allocation_usd") for a in allocs]
        bad = [x for x in amounts if not isinstance(x, (int, float)) or isinstance(x, bool) or x <= 0]
        total = sum(x for x in amounts if x not in bad)
        un = p["unallocated_budget_usd"]
        ok = not bad and total <= req.budget_usd + EPS and un >= -EPS and abs(total + un - req.budget_usd) <= EPS
        v.decision.append(Check("budget", ok, f"allocated {total:g} + unallocated {un:g} = budget {req.budget_usd:g}"
                                if ok else f"allocated {total:g}, unallocated {un:g}, budget {req.budget_usd:g}"
                                + (f", invalid amounts {bad}" if bad else "")))

    def _decision(self, req: Request, p: dict, trace: dict | None, v: CaseVerdict, cons: list[dict],
                  override: float | None) -> None:
        raw = self.raw
        self._decision_budget(req, p, v)
        pairs = _pairs(p["allocations_json"])
        inel = [f"{a}/{s}" for (a, s) in pairs if raw.scope.get(s, {}).get("case_id") != req.case_id
                or not raw.scope.get(s, {}).get("eligible")]
        v.decision.append(Check("eligibility", not inel, "all funded scopes are the case's eligible scopes"
                                if not inel else f"ineligible or foreign scopes funded: {inel}"))
        over = []
        per_scope: dict[str, float] = {}
        for (a, s), amt in pairs.items():
            per_scope[s] = per_scope.get(s, 0.0) + amt
        for s, amt in per_scope.items():
            cap = raw.scope.get(s, {}).get("max_spend_usd")
            if cap is not None and amt > float(cap) + EPS:
                over.append(f"{s} {amt:g} > cap {cap:g}")
        for (a, s), amt in pairs.items():
            if s in raw.scope:
                binding, _, _ = resolve_ad_limits(self.ds, s, req.as_of)
                lim = binding.get(a)
                if lim is not None and amt > lim.max_spend + EPS:
                    over.append(f"{a}/{s} {amt:g} > {lim.limit['limit_id']} {lim.max_spend:g}")
        v.decision.append(Check("caps_and_limits", not over, "scope caps and binding ad limits respected"
                                if not over else "; ".join(over[:4])))
        failing = []
        for (a, s) in pairs:
            m = raw.metric(req, a, s, override)
            if m["meets_limit"] is not True:
                failing.append(f"{a}/{s} ({m['secondary_status']}, rate {m['secondary_rate']})")
            if m["primary_value_status"] != "confirmed":
                failing.append(f"{a}/{s} primary {m['primary_value_status']}")
        lim = override if override is not None else req.secondary_limit_pct
        v.decision.append(Check("secondary_limit", not failing, f"every funded line has confirmed outcomes and meets "
                                f"{req.secondary_metric} {req.secondary_operator} {lim:g}%" if not failing
                                else "; ".join(failing[:4])))
        # constraints accepted during the run
        broken = []
        for c in cons:
            k = c["kind"]
            if k == "exclude":
                hit = [f"{a}/{s}" for (a, s) in pairs if c["target_id"] in (a, s)]
                if hit:
                    broken.append(f"{c['id']} excluded {c['target_id']} but funded {hit}")
            elif k == "shared_cap":
                amt = sum(x for (a, s), x in pairs.items() if a in c["ad_ids"]
                          and (not c.get("scope_ids") or s in c["scope_ids"]))
                if amt > c["max_usd"] + EPS:
                    broken.append(f"{c['id']} shared cap {c['max_usd']:g} exceeded ({amt:g})")
            elif k == "ad_cap":
                amt = sum(x for (a, s), x in pairs.items() if a == c["ad_id"] and (not c.get("scope_id") or s == c["scope_id"]))
                if amt > c["max_usd"] + EPS:
                    broken.append(f"{c['id']} ad cap exceeded")
            elif k == "scope_cap":
                if per_scope.get(c["scope_id"], 0.0) > c["max_usd"] + EPS:
                    broken.append(f"{c['id']} scope cap exceeded")
            elif k == "max_placements" and len(pairs) > c["n"]:
                broken.append(f"{c['id']} allows {c['n']} placements, {len(pairs)} funded")
            elif k == "require_creative":
                bad = [a for (a, s) in pairs if a not in c["allowed_ad_ids"] and (not c.get("scope_id") or s == c["scope_id"])]
                if bad:
                    broken.append(f"{c['id']} creative requirement not met by {bad}")
            elif k == "reference_delivery":
                if c["delivery_id"] not in {r.get("source_id") for r in p["evidence_refs_json"]}:
                    broken.append(f"{c['id']} reference {c['delivery_id']} not cited")
            elif k == "unsupported":
                if not re.search(r"unsupported|not supported", p["rationale"], re.I):
                    broken.append(f"{c['id']} unsupported requirement not disclosed in the rationale")
        # constraints stated in the request text, parsed independently of the agent
        rcons, rnotes = request_constraints.parse(req.question, req.as_of)
        rbad = request_constraints.violations(rcons, pairs)
        v.request_constraints = {"parsed": [c.to_json() for c in rcons], "violations": rbad, "notes": rnotes,
                                 "unchecked_templates": request_constraints.unchecked(req.question)}
        v.decision.append(Check("request_constraints", not rbad if rcons else None,
                                (f"{len(rcons)} request-text constraints respected: "
                                 + ", ".join(c.kind for c in rcons)) if rcons and not rbad
                                else ("no checkable request-text constraint" if not rcons else "; ".join(rbad[:3]))))
        # accepted constraints must quote the request or a current limit note exactly
        texts = [request_constraints.norm(req.question)]
        for s in {s for (_, s) in pairs} | {sid for sid, r in raw.scope.items() if r["case_id"] == req.case_id}:
            binding, _, _ = resolve_ad_limits(self.ds, s, req.as_of)
            texts += [request_constraints.norm(lim.limit.get("reason", "")) for lim in binding.values()]
        misquoted = [c["id"] for c in cons if not any(request_constraints.norm(c.get("quote", "")) in t for t in texts)]
        v.decision.append(Check("constraint_quotes", not misquoted if cons else None,
                                f"all {len(cons)} accepted constraints quote the request or a current limit note"
                                if cons and not misquoted else ("no accepted constraints" if not cons
                                                                else f"quotes not found in the source text: {misquoted}")))
        v.decision.append(Check("constraints", not broken if cons else None,
                                f"{len(cons)} case constraints respected" if cons and not broken
                                else ("no case-specific constraints recorded" if not cons else "; ".join(broken[:3]))))
        # objective: compare with the unconstrained deterministic reference plan
        ref = allocate(self.ds, req)
        ref_pairs = {(a.ad_id, a.scope_id): float(a.amount) for a in ref.allocations}
        same = set(ref_pairs) == set(pairs) and all(_close(ref_pairs[k], pairs[k]) for k in pairs)
        runs = (trace or {}).get("allocator_runs", [])
        excluded = sorted({x for r in runs for x in (r.get("exclude_ads") or [])})
        if same:
            v.decision.append(Check("objective", True, f"plan matches the reference ranking for {req.objective}"))
        elif cons or excluded:
            why = [c["id"] + ":" + c["kind"] for c in cons] + [f"excluded {excluded}" if excluded else ""]
            v.decision.append(Check("objective", True, "plan departs from the unconstrained reference because of "
                                    + ", ".join(w for w in why if w), INFO))
        else:
            v.decision.append(Check("objective", False, f"plan differs from the reference ranking for {req.objective} "
                                    f"with no recorded constraint (reference {sorted(ref_pairs.items())})"))

    # -------------------------------------------------------- sample match
    @staticmethod
    def sample_match(p: dict, expected: dict[str, str]) -> dict[str, Any]:
        e = {k: (json.loads(expected[k]) if k.endswith("_json") else expected[k]) for k in expected}
        got_a, exp_a = _pairs(p["allocations_json"]), _pairs(e["allocations_json"])
        alloc = set(got_a) == set(exp_a) and all(_close(got_a[k], exp_a[k]) for k in got_a)
        unalloc = _close(p["unallocated_budget_usd"], float(e["unallocated_budget_usd"]))
        gm = {(m.get("ad_variant_id"), (m.get("scope") or {}).get("scope_id")): m for m in p["decision_metrics_json"]}
        n_m = ok_m = 0
        for m in e["decision_metrics_json"]:
            n_m += 1
            g = gm.get((m.get("ad_variant_id"), (m.get("scope") or {}).get("scope_id")))
            if g is None:
                continue
            ep, gp = m.get("primary") or {}, g.get("primary") or {}
            es, gs = m.get("secondary") or {}, g.get("secondary") or {}
            if (ep.get("status") == gp.get("status") and _close(ep.get("value"), gp.get("value"), 0.006)
                    and es.get("status") == gs.get("status") and es.get("meets_limit") == gs.get("meets_limit")):
                ok_m += 1
        exp_refs = {r.get("source_id") for r in e["evidence_refs_json"]}
        got_refs = {r.get("source_id") for r in p["evidence_refs_json"]}
        exp_cmp = {c.get("comparison_id") for c in e["comparisons_json"] if c.get("status") == "analyzed"}
        got_cmp = {c.get("comparison_id") for c in p["comparisons_json"] if c.get("status") == "analyzed"}
        exp_prop = [c for c in e["comparisons_json"] if c.get("status") == "proposed"]
        got_prop = [c for c in p["comparisons_json"] if c.get("status") == "proposed"]
        fits = None
        if exp_prop and "fits_budget" in exp_prop[0]:
            fits = bool(got_prop) and got_prop[0].get("fits_budget") == exp_prop[0]["fits_budget"]
        return {"allocations": alloc, "unallocated": unalloc, "metrics_ok": ok_m, "metrics_total": n_m,
                "evidence_recall": (len(exp_refs & got_refs) / len(exp_refs)) if exp_refs else None,
                "comparisons": exp_cmp == got_cmp, "proposed_test": bool(exp_prop) == bool(got_prop),
                "fits_budget": fits}

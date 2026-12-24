"""Typed, case-specific constraints extracted from free text by the model.

Every constraint must quote an exact substring of the request question or of a
current ad-limit note, and may only tighten the feasible set. The allocator
enforces accepted constraints; the verifier rechecks them on the final row.

Kinds:
  exclude                 target_id (ad or scope)            not fundable
  ad_cap                  ad_id, scope_id?, max_usd          lower cap for an ad
  scope_cap               scope_id, max_usd                  lower cap for a scope
  shared_cap              ad_ids, scope_ids?, max_usd        combined cap across ads
  max_placements          n                                  at most n funded lines
  secondary_limit_override limit_pct                         stricter secondary limit
  require_creative        allowed_ad_ids, scope_id?, requirement, evidence_ids
                                                             only ads judged to satisfy a creative/slot
                                                             requirement may be funded (in that scope)
  reference_delivery      delivery_id, use_for               the named delivery must be retrieved and cited
  unsupported             description                        a case requirement (requirement language) the
                                                             tools cannot check or enforce; disclosed in the
                                                             rationale automatically
"""
from __future__ import annotations

import logging
import re
from dataclasses import dataclass, field
from typing import Any

log = logging.getLogger(__name__)

KINDS = {"exclude", "ad_cap", "scope_cap", "shared_cap", "max_placements", "secondary_limit_override",
         "require_creative", "reference_delivery", "unsupported"}
REFERENCE_USES = {"benchmark", "baseline", "projection", "comparison"}

# Exact fields per kind (one source for the tool schema and the validator): (required, optional).
# "kind" and "quote" are required for every kind. A null value counts as absent.
KIND_FIELDS: dict[str, tuple[tuple[str, ...], tuple[str, ...]]] = {
    "exclude": (("target_id",), ("reason",)),
    "ad_cap": (("ad_id", "max_usd"), ("scope_id",)),
    "scope_cap": (("scope_id", "max_usd"), ()),
    "shared_cap": (("ad_ids", "max_usd"), ("scope_ids",)),
    "max_placements": (("n",), ()),
    "secondary_limit_override": (("limit_pct",), ()),
    "require_creative": (("allowed_ad_ids", "requirement", "evidence_ids"), ("scope_id",)),
    "reference_delivery": (("delivery_id",), ("use_for",)),
    "unsupported": (("description",), ()),
}
FIELD_SCHEMAS: dict[str, dict] = {
    "target_id": {"type": "string", "pattern": "^(ad|scope)_[0-9]+$", "description": "ad_N or scope_N of this case"},
    "reason": {"type": "string"},
    "ad_id": {"type": "string", "pattern": "^ad_[0-9]+$"},
    "scope_id": {"type": "string", "pattern": "^scope_[0-9]+$"},
    "ad_ids": {"type": "array", "items": {"type": "string", "pattern": "^ad_[0-9]+$"}, "minItems": 2, "uniqueItems": True},
    "scope_ids": {"type": "array", "items": {"type": "string", "pattern": "^scope_[0-9]+$"}, "uniqueItems": True},
    "max_usd": {"type": "number", "minimum": 0},
    "n": {"type": "integer", "minimum": 0},
    "limit_pct": {"type": "number", "minimum": 0, "maximum": 100},
    "allowed_ad_ids": {"type": "array", "items": {"type": "string", "pattern": "^ad_[0-9]+$"}, "uniqueItems": True},
    "requirement": {"type": "string", "minLength": 1},
    "evidence_ids": {"type": "array", "items": {"type": "string"}, "minItems": 1},
    "delivery_id": {"type": "string", "pattern": "^delivery_[0-9]+$"},
    "use_for": {"type": "string", "enum": sorted(REFERENCE_USES)},
    "description": {"type": "string", "minLength": 1},
}
_ID_FIELDS = ("target_id", "ad_id", "scope_id", "delivery_id")


def constraint_item_schemas() -> list[dict]:
    """One exact JSON schema per kind (used as anyOf items in the set_constraints tool schema)."""
    out = []
    for kind, (req, opt) in KIND_FIELDS.items():
        props = {"kind": {"type": "string", "enum": [kind]},
                 "quote": {"type": "string", "minLength": 8, "description": "exact text from the request or a current limit note"}}
        props.update({f: FIELD_SCHEMAS[f] for f in req + opt})
        out.append({"type": "object", "properties": props, "required": ["kind", "quote", *req],
                    "additionalProperties": False})
    return out


def _check_shape(kind: str, raw: dict[str, Any]) -> None:
    """Exact fields per kind: required present, nothing that does not apply, ids and enums well formed."""
    req, opt = KIND_FIELDS[kind]
    present = {k for k, v in raw.items() if v is not None and k not in ("kind", "quote")}
    missing = [f for f in req if f not in present]
    if missing:
        raise ValueError(f"{kind} needs {', '.join(missing)}")
    extra = sorted(present - set(req) - set(opt))
    if extra:
        raise ValueError(f"field(s) {', '.join(extra)} do not apply to {kind}")
    for f in _ID_FIELDS:   # membership in this case is checked per kind below
        if f in present and not (isinstance(raw[f], str) and raw[f].strip()):
            raise ValueError(f"{f} must be an id string")
    for f in ("ad_ids", "scope_ids", "allowed_ad_ids", "evidence_ids"):
        if f in present and not (isinstance(raw[f], list) and all(isinstance(x, str) for x in raw[f])):
            raise ValueError(f"{f} must be a list of id strings")
        if f in present and len(set(raw[f])) != len(raw[f]):
            raise ValueError(f"{f} has duplicates")
    if "use_for" in present and raw["use_for"] not in REFERENCE_USES:
        raise ValueError(f"use_for must be one of {sorted(REFERENCE_USES)}")


def _norm(text: str) -> str:
    text = (text or "").replace("“", '"').replace("”", '"').replace("’", "'").replace("‘", "'")
    return re.sub(r"\s+", " ", text).strip().lower()


@dataclass
class Constraint:
    kind: str
    quote: str
    data: dict[str, Any]
    cid: str = ""

    def to_json(self) -> dict[str, Any]:
        return {"id": self.cid, "kind": self.kind, "quote": self.quote, **self.data}


@dataclass
class CaseConstraints:
    accepted: list[Constraint] = field(default_factory=list)
    rejected: list[dict[str, Any]] = field(default_factory=list)

    def of(self, kind: str) -> list[Constraint]:
        return [c for c in self.accepted if c.kind == kind]

    # ----------------------------------------------------- allocator hooks
    def excluded_ads(self) -> set[str]:
        return {c.data["target_id"] for c in self.of("exclude") if c.data["target_id"].startswith("ad_")}

    def excluded_scopes(self) -> set[str]:
        return {c.data["target_id"] for c in self.of("exclude") if c.data["target_id"].startswith("scope_")}

    def secondary_limit(self, default: float, operator: str) -> float:
        vals = [c.data["limit_pct"] for c in self.of("secondary_limit_override")]
        if not vals:
            return default
        return min(vals + [default]) if operator == "<=" else max(vals + [default])

    def max_placements(self) -> int | None:
        vals = [c.data["n"] for c in self.of("max_placements")]
        return min(vals) if vals else None

    def ad_cap(self, ad_id: str, scope_id: str) -> float | None:
        vals = [c.data["max_usd"] for c in self.of("ad_cap")
                if c.data["ad_id"] == ad_id and c.data.get("scope_id") in (None, scope_id)]
        return min(vals) if vals else None

    def scope_cap(self, scope_id: str) -> float | None:
        vals = [c.data["max_usd"] for c in self.of("scope_cap") if c.data["scope_id"] == scope_id]
        return min(vals) if vals else None

    def shared_groups(self, ad_id: str, scope_id: str) -> list[Constraint]:
        return [c for c in self.of("shared_cap") if ad_id in c.data["ad_ids"]
                and (not c.data.get("scope_ids") or scope_id in c.data["scope_ids"])]

    def creative_allows(self, ad_id: str, scope_id: str) -> bool:
        for c in self.of("require_creative"):
            if c.data.get("scope_id") in (None, scope_id) and ad_id not in c.data["allowed_ad_ids"]:
                return False
        return True

    def to_json(self) -> dict[str, Any]:
        return {"accepted": [c.to_json() for c in self.accepted], "rejected": self.rejected}


class ConstraintContext:
    """What validation needs to know about the case (kept small so it is easy to test)."""

    def __init__(self, texts: list[str], case_scopes: dict[str, dict], case_ads: set[str],
                 reachable_deliveries: set[str], scope_room: dict[str, float], operator: str,
                 limit_pct: float, known_sources: set[str],
                 limit_notes: list[tuple[str, str, float, str]] | None = None,
                 visual_coverage: dict[str, dict[str, str]] | None = None):
        self.texts = [_norm(t) for t in texts if t]
        self.case_scopes = case_scopes
        self.case_ads = case_ads
        self.reachable_deliveries = reachable_deliveries
        self.scope_room = scope_room
        self.operator = operator
        self.limit_pct = limit_pct
        self.known_sources = known_sources
        # (ad_id, scope_id, max_spend_usd, note) for the current binding ad limits
        self.limit_notes = [(a, sc, m, _norm(t)) for a, sc, m, t in (limit_notes or [])]
        # ad -> {scope_id: complete|incomplete} for deliveries with played-window segment metrics
        self.visual_coverage = visual_coverage or {}


def _num(v: Any, name: str) -> float:
    if isinstance(v, bool) or not isinstance(v, (int, float)):
        raise ValueError(f"{name} must be a number")
    if v < 0:
        raise ValueError(f"{name} must be >= 0")
    return float(v)


def validate_one(raw: dict[str, Any], ctx: ConstraintContext) -> Constraint:
    """Return an accepted Constraint or raise ValueError with the reason."""
    if not isinstance(raw, dict):
        raise ValueError("constraint must be an object")
    kind = raw.get("kind")
    if kind not in KINDS:
        raise ValueError(f"unknown kind {kind!r}")
    _check_shape(kind, raw)
    quote = str(raw.get("quote") or "").strip()
    if len(quote) < 8:
        raise ValueError("quote must be an exact substring (at least 8 characters) of the request or a current limit note")
    if not any(_norm(quote) in t for t in ctx.texts):
        raise ValueError("quote not found in the request question or a current ad-limit note")
    d: dict[str, Any] = {}

    def need_ad(a: Any) -> str:
        if a not in ctx.case_ads:
            raise ValueError(f"ad {a!r} is not an ad of this case")
        return a

    def need_scope(s: Any, eligible_only: bool = False) -> str:
        if s not in ctx.case_scopes:
            raise ValueError(f"scope {s!r} is not a scope of this case")
        return s

    if kind == "exclude":
        t = raw.get("target_id")
        d["target_id"] = need_ad(t) if str(t).startswith("ad_") else need_scope(t)
        d["reason"] = str(raw.get("reason") or "")[:200]
    elif kind == "ad_cap":
        d["ad_id"] = need_ad(raw.get("ad_id"))
        d["scope_id"] = need_scope(raw["scope_id"]) if raw.get("scope_id") else None
        d["max_usd"] = _num(raw.get("max_usd"), "max_usd")
    elif kind == "scope_cap":
        d["scope_id"] = need_scope(raw.get("scope_id"))
        d["max_usd"] = _num(raw.get("max_usd"), "max_usd")
        if d["max_usd"] > ctx.scope_room.get(d["scope_id"], 0) + 1e-9:
            raise ValueError("scope_cap may only lower the scope's current room")
    elif kind == "shared_cap":
        ads = raw.get("ad_ids")
        if not isinstance(ads, list) or len(ads) < 2:
            raise ValueError("shared_cap needs at least two ad_ids")
        d["ad_ids"] = [need_ad(a) for a in ads]
        d["scope_ids"] = [need_scope(s) for s in raw.get("scope_ids") or []]
        d["max_usd"] = _num(raw.get("max_usd"), "max_usd")
    elif kind == "max_placements":
        n = raw.get("n")
        if isinstance(n, bool) or not isinstance(n, int) or n < 0:
            raise ValueError("n must be a non-negative integer")
        d["n"] = n
    elif kind == "secondary_limit_override":
        lim = _num(raw.get("limit_pct"), "limit_pct")
        stricter = lim <= ctx.limit_pct if ctx.operator == "<=" else lim >= ctx.limit_pct
        if not stricter:
            raise ValueError(f"override must be stricter than {ctx.operator}{ctx.limit_pct:g}")
        d["limit_pct"] = lim
    elif kind == "require_creative":
        allowed = raw.get("allowed_ad_ids")
        if not isinstance(allowed, list):
            raise ValueError("allowed_ad_ids must be a list (may be empty)")
        d["allowed_ad_ids"] = [need_ad(a) for a in allowed]
        d["scope_id"] = need_scope(raw["scope_id"]) if raw.get("scope_id") else None
        d["requirement"] = str(raw.get("requirement") or "")[:300]
        if not d["requirement"]:
            raise ValueError("requirement text is required")
        ev = raw.get("evidence_ids") or []
        if not isinstance(ev, list) or not ev:
            raise ValueError("evidence_ids must cite the creative evidence (ad, media, segment or limit ids)")
        unknown = [e for e in ev if e not in ctx.known_sources]
        if unknown:
            raise ValueError(f"evidence_ids not retrieved by a tool yet: {unknown}")
        d["evidence_ids"] = list(ev)
        # missing visual evidence is not proof that a creative fails: an ad may be left out only when the
        # footage that played for it is fully covered by described frames
        blind = sorted(a for a, by_scope in ctx.visual_coverage.items() if a not in d["allowed_ad_ids"]
                       and any(st != "complete" for sc, st in by_scope.items() if d["scope_id"] in (None, sc)))
        if blind:
            raise ValueError(f"visual coverage of the played footage is incomplete for {blind}: missing frames are "
                             "not evidence that a creative fails the requirement; record it as unsupported or "
                             "decide on the other evidence")
    elif kind == "reference_delivery":
        dlv = raw.get("delivery_id")
        if dlv not in ctx.reachable_deliveries:
            raise ValueError(f"delivery {dlv!r} is not reachable for this case")
        use = raw.get("use_for", "benchmark")
        if use not in REFERENCE_USES:
            raise ValueError(f"use_for must be one of {sorted(REFERENCE_USES)}")
        d["delivery_id"], d["use_for"] = dlv, use
    elif kind == "unsupported":
        d["description"] = str(raw.get("description") or "")[:300]
        if not d["description"]:
            raise ValueError("description is required")
    if kind in ("require_creative", "unsupported"):
        _states_requirement(kind, quote)
    _quote_supports(kind, quote, d, ctx)
    return Constraint(kind, quote, d)


_AMOUNTS = re.compile(r"(?:\$\s?|usd\s?)([\d,]+(?:\.\d+)?)", re.I)
_PCTS = re.compile(r"([\d.]+)\s?(?:%|percent\b)", re.I)
_COUNT_WORDS = {"one": 1, "two": 2, "three": 3, "four": 4, "five": 5, "single": 1}


_REQUIREMENT = re.compile(r"\b(requires?|required|must|only|needs?|needed|mandatory)\b", re.I)
_NOT_A_REQUIREMENT = re.compile(r"\?|\bdraft\b|\bpropos\w*|\bhypothes\w*|\bonly if\b|\brecommend\w*", re.I)
_DIRECTIVE = re.compile(r"^\s*(first\s+)?(book|give|propose|recommend|report|decide|specify|assess|calculate|"
                        r"compare|draft|test|keep|use|look|cite|explain|say|build|fund|count|credit|apply)\b", re.I)


def _states_requirement(kind: str, quote: str) -> None:
    """require_creative and unsupported describe an existing requirement of the case, not the planner's task:
    the quote must use requirement language and must not be a question, a draft, a proposal, a conditional
    test rule or an instruction to the planner."""
    if not _REQUIREMENT.search(quote):
        raise ValueError(f"{kind} quote must state an existing requirement (e.g. 'requires', 'must', 'only')")
    if _NOT_A_REQUIREMENT.search(quote):
        raise ValueError(f"{kind} quote is a question, draft, proposal or conditional test rule, not an existing requirement")
    if kind == "unsupported" and _DIRECTIVE.search(quote):
        raise ValueError("unsupported is only for a case requirement the tools cannot check or enforce, not for an "
                         "instruction to the planner")


def _quote_supports(kind: str, quote: str, d: dict[str, Any], ctx: ConstraintContext) -> None:
    """The quote must state what the constraint encodes, not merely exist in the text:
    caps need their dollar amount (or, for an ad cap, the current limit note of that ad with the same amount),
    an override needs its percentage, an exclusion must name its target, max_placements its count."""
    q = _norm(quote)
    if kind in ("ad_cap", "scope_cap", "shared_cap"):
        amounts = [float(x.replace(",", "")) for x in _AMOUNTS.findall(quote)]
        if any(abs(a - d["max_usd"]) < 0.005 for a in amounts):
            return
        if kind == "ad_cap" and any(a == d["ad_id"] and d.get("scope_id") in (None, sc) and abs(m - d["max_usd"]) < 0.005
                                    and q in note for a, sc, m, note in ctx.limit_notes):
            return
        raise ValueError(f"quote does not state the cap amount ${d['max_usd']:g}")
    if kind == "secondary_limit_override":
        if not any(abs(float(x) - d["limit_pct"]) < 1e-9 for x in _PCTS.findall(quote) if x.replace(".", "", 1).isdigit()):
            raise ValueError(f"quote does not state the {d['limit_pct']:g}% limit")
    elif kind == "exclude":
        t = d["target_id"]
        names = {t.lower()}
        if t.startswith("scope_") and t in ctx.case_scopes:
            market = str(ctx.case_scopes[t].get("market") or "")
            names |= {market.lower(), market.split("/")[-1].strip().lower()} - {""}
        if not any(n in q for n in names):
            raise ValueError(f"quote does not identify the excluded target {t}")
    elif kind == "max_placements":
        nums = {int(x) for x in re.findall(r"\b\d+\b", q)} | {v for w, v in _COUNT_WORDS.items() if re.search(rf"\b{w}\b", q)}
        if d["n"] not in nums:
            raise ValueError(f"quote does not state the placement count {d['n']}")


def validate(raw_list: Any, ctx: ConstraintContext, existing: CaseConstraints | None = None) -> CaseConstraints:
    """Validate a batch; accepted ones are appended to ``existing`` (constraints only accumulate)."""
    out = existing or CaseConstraints()
    if not isinstance(raw_list, list):
        out.rejected.append({"constraint": raw_list, "reason": "constraints must be a list"})
        return out
    for raw in raw_list:
        try:
            c = validate_one(raw, ctx)
        except (ValueError, KeyError, TypeError) as exc:
            out.rejected.append({"constraint": raw, "reason": str(exc)})
            log.info("constraint rejected: %s", exc)
            continue
        c.cid = f"c{len(out.accepted) + 1}"
        out.accepted.append(c)
    return out

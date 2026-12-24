"""Deterministic interpretation of free-text fields.

Two families of text change how numbers may be used:

* ``ad_limits.reason`` - whether a limit binds today, is superseded/provisional,
  belongs to a later window, is an all-or-nothing block, or carries signed
  finance terms (contribution per qualifying outcome).
* ``outcome_reports.measurement_definition`` - whether a count is the
  qualifying outcome or a proxy (dashboard export, placeholder, peer exercise,
  incomplete day) that must not drive a decision.

Unknown phrasings fall back to the conservative default (a limit binds; a
count is usable) and are logged so they can be reviewed.
"""
from __future__ import annotations

import json
import logging
import re
from pathlib import Path
from dataclasses import dataclass

log = logging.getLogger(__name__)

# ---------------------------------------------------------------- ad limits
LIMIT_BINDING = "binding"          # applies to today's booking
LIMIT_NOT_CURRENT = "not_current"  # provisional, superseded, or a later window
LIMIT_BLOCK = "indivisible_block"  # exact amount or nothing
LIMIT_FINANCE = "finance_terms"    # signed contribution terms (+ spend ceiling)

_NOT_CURRENT_PATTERNS = [
    r"\bearlier provisional\b",
    r"\bprovisional (clearance|allocation)\b",
    r"\bsupersed",
    r"\bnext allocation window\b",
    r"\bnext-cycle\b",
    r"\bnot approved for the current\b",
    r"\bnext booking proposal\b",
    r"\bnext release\b",
    r"\bafter the next inventory check\b",
    r"\binitial request was\b",
]
_BLOCK_PATTERNS = [r"\bindivisible\b", r"\bno partial placement\b"]
_CONTRIBUTION_RE = re.compile(
    r"contribution (?:is )?\$(\d+(?:\.\d+)?) per qualifying", re.IGNORECASE
)


@dataclass(frozen=True)
class LimitRule:
    kind: str
    contribution_usd: float | None = None
    before_incentive: bool = False


def limit_match(reason: str | None) -> tuple[str, str | None]:
    """Regex label and the pattern that produced it; pattern None means no pattern matched
    (the conservative default 'binding')."""
    text = (reason or "").strip()
    low = text.lower()
    for p in _NOT_CURRENT_PATTERNS:
        if re.search(p, low):
            return LIMIT_NOT_CURRENT, p
    for p in _BLOCK_PATTERNS:
        if re.search(p, low):
            return LIMIT_BLOCK, p
    if _CONTRIBUTION_RE.search(text):
        return LIMIT_FINANCE, _CONTRIBUTION_RE.pattern
    return LIMIT_BINDING, None


def classify_limit(reason: str | None) -> LimitRule:
    text = (reason or "").strip()
    low = text.lower()
    if any(re.search(p, low) for p in _NOT_CURRENT_PATTERNS):
        return LimitRule(LIMIT_NOT_CURRENT)
    if any(re.search(p, low) for p in _BLOCK_PATTERNS):
        return LimitRule(LIMIT_BLOCK)
    m = _CONTRIBUTION_RE.search(text)
    if m:
        return LimitRule(
            LIMIT_FINANCE,
            contribution_usd=float(m.group(1)),
            before_incentive="before the per-order incentive" in low or "before incentive" in low,
        )
    # no pattern matched: deterministic conservative default. LLM labels never apply here
    # (they are review signals only; see llm_review_label and DECISIONS.md).
    return LimitRule(LIMIT_BINDING)


# ------------------------------------------------------ outcome definitions
DEF_QUALIFYING = "qualifying"
DEF_PENDING_REVIEW = "pending_review"
DEF_PROXY = "proxy"  # must not be used as the qualifying count

_PROXY_PATTERNS = [
    r"dashboard placeholder",
    r"operational dashboard export",
    r"peer exercise",
    r"final day is incomplete",
    r"session denominator",
    r"paid outbound clicks",
    r"includes repeated",
]
_PENDING_PATTERNS = [r"review still open", r"reconciliation pending"]


def definition_match(definition: str | None) -> tuple[str, str | None]:
    """Regex label and the pattern that produced it; pattern None means no pattern matched."""
    low = (definition or "").lower()
    for p in _PROXY_PATTERNS:
        if re.search(p, low):
            return DEF_PROXY, p
    for p in _PENDING_PATTERNS:
        if re.search(p, low):
            return DEF_PENDING_REVIEW, p
    return DEF_QUALIFYING, None


def classify_definition(definition: str | None) -> str:
    if not definition:
        return DEF_QUALIFYING
    low = definition.lower()
    if any(re.search(p, low) for p in _PROXY_PATTERNS):
        return DEF_PROXY
    if any(re.search(p, low) for p in _PENDING_PATTERNS):
        return DEF_PENDING_REVIEW
    return DEF_QUALIFYING


# ------------------------------------------------- LLM labels: review signal only
# Final-label rule (2026-12-12, user-approved correction): the regex label is final for every string,
# including the conservative default when no pattern matched. The LLM cross-check labels in
# cache/label_classification.json are review signals only: nothing in allocation, metrics, tools or the
# verifier reads them. llm_review_label exists for review tooling and reports.
_REVIEW: dict[tuple[str, str], str] | None = None


def llm_review_label(family: str, text: str) -> str | None:
    """The cached LLM label for a string, for review only. Never used to classify."""
    global _REVIEW
    if _REVIEW is None:
        _REVIEW = {}
        path = Path(__file__).resolve().parents[2] / "cache" / "label_classification.json"
        if path.exists():
            try:
                for e in json.loads(path.read_text(encoding="utf-8"))["items"]:
                    if e.get("llm_label"):
                        _REVIEW[(e["family"], e["text"])] = e["llm_label"]
            except (OSError, ValueError, KeyError) as exc:
                log.warning("label cache unreadable: %s", exc)
    return _REVIEW.get((family, (text or "").strip()))


# --------------------------------------------------------- question parsing
_EXCLUSIVE_PATTERNS = [
    r"book at most one complete block",
    r"use at most one",
    r"full-budget alternatives",
    r"no partial blocks",
]
_FLOOR_PROJECTION_PATTERNS = [r"round(?:ing)?(?: the projected count)? down", r"rounding down"]


@dataclass(frozen=True)
class BookingMode:
    exclusive: bool          # at most one complete reservation may be booked
    floor_projection: bool   # project whole outcomes from price x outcomes per $


def booking_mode(question: str) -> BookingMode:
    low = (question or "").lower()
    return BookingMode(
        exclusive=any(re.search(p, low) for p in _EXCLUSIVE_PATTERNS),
        floor_projection=any(re.search(p, low) for p in _FLOOR_PROJECTION_PATTERNS),
    )


_UNIT_VALUE_RE = re.compile(
    r"\$(\d+(?:\.\d+)?)\s*(?:per [a-z ]+?\s)?(?:for|on)\s+(ad_\d+)", re.IGNORECASE
)
_AND_VALUE_RE = re.compile(r"and \$(\d+(?:\.\d+)?)\s+for\s+(ad_\d+)", re.IGNORECASE)


def per_ad_unit_values(question: str) -> dict[str, float]:
    """Extract explicit '$22 per qualifying unit for ad_09 and $25 for ad_11' terms."""
    values: dict[str, float] = {}
    for rx in (_UNIT_VALUE_RE, _AND_VALUE_RE):
        for amount, ad_id in rx.findall(question or ""):
            values.setdefault(ad_id.lower(), float(amount))
    return values


_MONEY = r"\$(\d+(?:\.\d+)?)"
_PER_ARM_RES = [
    re.compile(_MONEY + r"\s*(?:of media\s+)?(?:for each arm|per arm|per-arm|each arm)", re.IGNORECASE),
    re.compile(_MONEY + r"-per-arm", re.IGNORECASE),
    re.compile(r"media (?:floor )?is " + _MONEY + r" (?:for each|per) arm", re.IGNORECASE),
]
_FEE_RES = [
    re.compile(_MONEY + r"\s+(?:one-time\s+|one time\s+|setup\s+|set-up\s+|production\s+|creative\s+)*fee",
               re.IGNORECASE),
    re.compile(r"(?:one-time|setup|set-up|production)\s+fee\s+of\s+" + _MONEY, re.IGNORECASE),
    re.compile(r"(?:setup|set-up|readout|settlement)[^$.]{0,40}?is " + _MONEY + r" once", re.IGNORECASE),
]
_TOTAL_OPTION_RE = re.compile(r"costs " + _MONEY + r" total", re.IGNORECASE)
_NUMBER_WORDS = {"one": 1, "two": 2, "three": 3, "four": 4, "five": 5, "six": 6, "seven": 7,
                 "eight": 8, "nine": 9, "ten": 10}
_NUM = r"(\d+|one|two|three|four|five|six|seven|eight|nine|ten)"
_REQUIRED_RE = re.compile(r"(?:must book|takes|needs)\s+" + _NUM + r"\s+(?:distinct |unique )?(?:eligible )?"
                          r"(?:recipients|people|users|participants|assigned users)?", re.IGNORECASE)
_AVAILABLE_RE = re.compile(_NUM + r" available per arm", re.IGNORECASE)
_PER_DAY_RE = re.compile(r"(?:assign(?:ed)?\s+)?" + _NUM + r"\s+(?:assigned )?per arm (?:per|each) day",
                         re.IGNORECASE)
_REVIEW_RE = re.compile(r"allow " + _NUM + r" (?:more )?days? after delivery", re.IGNORECASE)
_MONTHS = {m: i for i, m in enumerate(["january", "february", "march", "april", "may", "june", "july",
                                         "august", "september", "october", "november", "december"], 1)}
_DATE_RE = re.compile(r"(\d{4}-\d{2}-\d{2})|\b(" + "|".join(_MONTHS) + r")\s+(\d{1,2})\b", re.IGNORECASE)


def _n(tok: str) -> int:
    return int(tok) if tok.isdigit() else _NUMBER_WORDS[tok.lower()]


@dataclass(frozen=True)
class TestTerms:
    """Proposed-test terms parsed from the request and the current ad-limit notes."""

    per_arm_usd: float | None = None
    fees_usd: float = 0.0
    required_per_arm: int | None = None
    available_per_arm: int | None = None
    assign_per_arm_per_day: int | None = None
    review_days: int | None = None
    start_date: str | None = None
    has_alternatives: bool = False   # several mutually exclusive quotes: needs judgement
    source_text: str = ""

    @property
    def found(self) -> bool:
        return self.per_arm_usd is not None or self.fees_usd > 0 or self.has_alternatives


def _first(res: list[re.Pattern], text: str) -> float | None:
    for rx in res:
        m = rx.search(text)
        if m:
            return float(m.group(1))
    return None


def _parse_date(text: str, year: int) -> str | None:
    m = _DATE_RE.search(text)
    if not m:
        return None
    if m.group(1):
        return m.group(1)
    return f"{year:04d}-{_MONTHS[m.group(2).lower()]:02d}-{int(m.group(3)):02d}"


def test_terms(texts: list[str], year: int) -> TestTerms:
    """Parse test price and timing from free text (question first, then limit notes).

    Each field is taken from the first text that states it. When a text offers
    several 'costs $N total' alternatives, the terms are flagged for judgement
    instead of choosing one here.
    """
    fields: dict = {}
    used: list[str] = []
    for text in texts:
        if not text:
            continue
        before = dict(fields)
        if "per_arm_usd" not in fields:
            v = _first(_PER_ARM_RES, text)
            if v is not None:
                fields["per_arm_usd"] = v
        if "fees_usd" not in fields:
            fees = [float(m.group(1)) for rx in _FEE_RES for m in rx.finditer(text)]
            if fees:
                fields["fees_usd"] = sum(fees)
            elif re.search(r"no setup charge|no (?:one-time )?fee", text, re.IGNORECASE):
                fields["fees_usd"] = 0.0
        if len(_TOTAL_OPTION_RE.findall(text)) >= 2:
            fields["has_alternatives"] = True
        for key, rx in (("required_per_arm", _REQUIRED_RE), ("available_per_arm", _AVAILABLE_RE),
                        ("assign_per_arm_per_day", _PER_DAY_RE), ("review_days", _REVIEW_RE)):
            if key not in fields:
                m = rx.search(text)
                if m:
                    fields[key] = _n(m.group(1))
        if fields != before:
            used.append(text)
            if "start_date" not in fields and re.search(r"arm|slot|start", text, re.IGNORECASE):
                d = _parse_date(text, year)
                if d:
                    fields["start_date"] = d
    return TestTerms(**fields, source_text=" | ".join(used))

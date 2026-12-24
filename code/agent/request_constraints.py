"""Deterministic parser for case-specific constraints stated in the request text (RECOGNISED TEMPLATES ONLY).

Used at run time (CaseContext seeds the constraints, so run_allocator and the fallback enforce them; the verifier
rejects any row that breaches them, whether or not the model extracted them) and by the evaluator. Only constraints with an unambiguous allocation meaning are
checked; templates that are not allocation caps are listed in UNCHECKED_TEMPLATES and reported, not scored.

  shared_cap    "The shared cap covers ad_A and ad_B together." + dated "... published and effective on D
                was/is $X" statements: the latest statement effective on or before as_of applies to the sum of
                the named ads' allocations.
  at_most_one   "Book at most one complete block" / "Use at most one": at most one funded line.
  stated_amount "has $X left", "commit the last $X", "the next $X", "split $X", "with $X available",
                "one more $X block": total allocated must not exceed $X.
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field

EPS = 0.005
_AMT = r"\$([\d,]+(?:\.\d+)?)"
SHARED_ADS = re.compile(r"shared cap covers ((?:ad_\d+)(?:(?:,\s*|,?\s+and\s+)ad_\d+)+) together", re.I)
SHARED_AT = re.compile(r"shared cap published and effective on (\d{4}-\d{2}-\d{2}) (?:was|is) " + _AMT, re.I)
AT_MOST_ONE = re.compile(r"\b(book at most one complete block|use at most one)\b", re.I)
STATED = [re.compile(p + _AMT + s, re.I) for p, s in (
    (r"\bhas ", r" left\b"), (r"\bcommit the last ", r""), (r"\bthe next ", r""), (r"\bsplit ", r""),
    (r"\bwith ", r" available\b"), (r"\bone more ", r" block\b"))]
UNCHECKED_TEMPLATES = {
    "conditional follow-up test": r"recommend a follow-up creative test for ad_\d+ only if",
    "reference extract": r"as the reference extract",
    "fixed booking options bought at most once": r"buy each option at most once",
    "reserve one creative": r"must reserve one",
    "worst-case secondary rate before spending": r"worst-case rate",
}


def _money(s: str) -> float:
    return float(s.replace(",", ""))


@dataclass
class RequestConstraint:
    kind: str
    quote: str
    ad_ids: list[str] = field(default_factory=list)
    max_usd: float | None = None
    n: int | None = None

    def to_json(self) -> dict:
        return {k: v for k, v in self.__dict__.items() if v not in (None, [])}


def parse(question: str, as_of: str) -> tuple[list[RequestConstraint], list[str]]:
    """Constraints found in the request text, and notes (e.g. a cap with no statement effective by as_of)."""
    out, notes = [], []
    m = SHARED_ADS.search(question)
    if m:
        ads = re.findall(r"ad_\d+", m.group(1))
        stated = [(d, _money(x), s.group(0)) for s in SHARED_AT.finditer(question) for d, x in [s.groups()]]
        live = [t for t in stated if t[0] <= as_of]
        if live:
            d, cap, quote = max(live)
            out.append(RequestConstraint("shared_cap", quote, ads, cap))
        else:
            notes.append(f"shared cap on {ads} has no statement effective by {as_of}")
    m = AT_MOST_ONE.search(question)
    if m:
        out.append(RequestConstraint("at_most_one", m.group(0), n=1))
    for pat in STATED:
        m = pat.search(question)
        if m:
            out.append(RequestConstraint("stated_amount", m.group(0), max_usd=_money(m.group(1))))
            break
    return out, notes


def unchecked(question: str) -> list[str]:
    return [name for name, pat in UNCHECKED_TEMPLATES.items() if re.search(pat, question, re.I)]


def violations(cons: list[RequestConstraint], pairs: dict[tuple[str, str], float]) -> list[str]:
    """pairs: (ad_id, scope_id) -> allocated usd."""
    bad = []
    total = sum(pairs.values())
    for c in cons:
        if c.kind == "shared_cap":
            amt = sum(x for (a, _), x in pairs.items() if a in c.ad_ids)
            if amt > c.max_usd + EPS:
                bad.append(f"shared cap ${c.max_usd:g} on {'+'.join(c.ad_ids)} exceeded: ${amt:g} allocated "
                           f"(\"{c.quote}\")")
        elif c.kind == "at_most_one" and len(pairs) > 1:
            bad.append(f"request allows one funded line, {len(pairs)} funded (\"{c.quote}\")")
        elif c.kind == "stated_amount" and total > c.max_usd + EPS:
            bad.append(f"total ${total:g} exceeds the ${c.max_usd:g} stated in the request (\"{c.quote}\")")
    return bad


def norm(text: str) -> str:
    text = (text or "").replace("“", '"').replace("”", '"').replace("’", "'").replace("‘", "'")
    return re.sub(r"\s+", " ", text).strip().lower()

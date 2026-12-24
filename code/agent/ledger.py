"""EvidenceLedger: everything a case's tools returned, so every cited id and number can be checked.

One ledger per case (never shared between threads). It stores:

* source ids the tools exposed (scopes, deliveries, reports, limits, tests, segments, ads, media)
* numeric values: ``primitive`` (read from data) and ``derived`` (computed, with formula and input refs)
* the tool call log used for traces
"""
from __future__ import annotations

import itertools
from dataclasses import dataclass, field
from typing import Any, Iterable

from .metrics import r2

# Keys whose integer values are structural (positions, counts of list items), not evidence.
STRUCTURAL_KEYS = {"arms", "rank", "position", "order", "n", "count_of_arms", "window_days", "delivery_days",
                   "review_days", "required_per_arm", "available_per_arm", "max_placements"}


@dataclass
class LedgerValue:
    ref: str
    value: float
    kind: str            # primitive | derived
    label: str
    source_id: str | None = None
    formula: str | None = None
    inputs: tuple[str, ...] = ()


@dataclass
class EvidenceLedger:
    case_id: str
    sources: dict[str, str] = field(default_factory=dict)          # source_id -> kind
    values: dict[str, LedgerValue] = field(default_factory=dict)  # ref -> value
    calls: list[dict[str, Any]] = field(default_factory=list)
    _seq: itertools.count = field(default_factory=lambda: itertools.count(1), repr=False)

    # ------------------------------------------------------------ recording
    def add_source(self, source_id: str | None, kind: str) -> None:
        if source_id:
            self.sources.setdefault(source_id, kind)

    def add_sources(self, ids: Iterable[str | None], kind: str) -> None:
        for i in ids:
            self.add_source(i, kind)

    def add_value(self, value: float | int | None, label: str, source_id: str | None = None) -> str | None:
        if value is None or isinstance(value, bool):
            return None
        ref = f"v{next(self._seq)}"
        self.values[ref] = LedgerValue(ref, float(value), "primitive", label, source_id)
        return ref

    def add_derived(self, value: float | None, label: str, formula: str, inputs: Iterable[str] = ()) -> str | None:
        if value is None:
            return None
        ref = f"v{next(self._seq)}"
        self.values[ref] = LedgerValue(ref, float(value), "derived", label, None, formula, tuple(inputs))
        return ref

    def record_numbers(self, obj: Any, label: str, source_id: str | None = None) -> None:
        """Record every number found in a tool result (recursively) as primitive evidence."""
        if isinstance(obj, bool) or obj is None:
            return
        if isinstance(obj, (int, float)):
            self.add_value(obj, label, source_id)
        elif isinstance(obj, dict):
            for k, v in obj.items():
                self.record_numbers(v, f"{label}.{k}", source_id)
        elif isinstance(obj, (list, tuple)):
            for v in obj:
                self.record_numbers(v, label, source_id)

    def log_call(self, tool: str, args: dict, ok: bool, summary: str) -> None:
        self.calls.append({"tool": tool, "args": args, "ok": ok, "summary": summary[:300]})

    # ------------------------------------------------------------- queries
    def has_source(self, source_id: str) -> bool:
        return source_id in self.sources

    def get(self, ref: str) -> LedgerValue | None:
        return self.values.get(ref)

    def knows_number(self, x: float) -> bool:
        target = r2(float(x))
        return any(r2(v.value) == target for v in self.values.values())

    def numeric_values(self) -> list[float]:
        return [v.value for v in self.values.values()]

    def to_trace(self) -> dict[str, Any]:
        return {
            "case_id": self.case_id,
            "sources": self.sources,
            "values": {r: {"value": v.value, "kind": v.kind, "label": v.label, "source_id": v.source_id,
                           "formula": v.formula, "inputs": list(v.inputs)} for r, v in self.values.items()},
            "calls": self.calls,
        }


# ----------------------------------------------------------- recompute
def _ops(a: float, b: float) -> list[float]:
    out = [a + b, a - b, b - a, a * b]
    if b:
        out += [a / b, 100 * a / b, 100 * (a - b) / b]
    if a:
        out += [b / a, 100 * b / a, 100 * (b - a) / a]
    return out


def recomputable(x: float, known_in_object: list[float]) -> bool:
    """True if x equals (2 dp) a single arithmetic op over two known numbers from the same JSON object."""
    target = r2(float(x))
    for a, b in itertools.permutations(known_in_object, 2):
        if any(r2(v) == target for v in _ops(a, b)):
            return True
    return False

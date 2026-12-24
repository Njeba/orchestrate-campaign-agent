"""Read-only access to the kickoff dataset.

All SQLite databases are opened read-only and loaded into memory once (the whole
dataset is a few MB). Every accessor that returns reports takes an ``as_of`` date
and never returns records published after it.
"""
from __future__ import annotations

import csv
import logging
import sqlite3
from collections import defaultdict
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Iterable

from .config import DATASET_DIR, DB_NAMES

log = logging.getLogger(__name__)

Row = dict[str, Any]

REQUEST_FIELDS = (
    "case_id", "campaign_id", "question", "as_of", "decision_deadline", "budget_usd",
    "objective", "success_event", "outcome_value_usd", "incentive_cost_usd",
    "secondary_metric", "secondary_operator", "secondary_limit_pct",
)
OBJECTIVES = {"cost_per_outcome", "net_value", "max_confirmed_outcomes"}
OPERATORS = {"<=", ">="}


class DataError(RuntimeError):
    """Raised when the dataset is missing, malformed or inconsistent."""


def _opt_float(value: str | None) -> float | None:
    if value is None or str(value).strip() == "":
        return None
    return float(value)


@dataclass(frozen=True)
class Request:
    case_id: str
    campaign_id: str
    question: str
    as_of: str
    decision_deadline: str
    budget_usd: float
    objective: str
    success_event: str
    outcome_value_usd: float | None
    incentive_cost_usd: float | None
    secondary_metric: str
    secondary_operator: str
    secondary_limit_pct: float

    @classmethod
    def from_row(cls, row: Row) -> "Request":
        missing = [f for f in REQUEST_FIELDS if f not in row]
        if missing:
            raise DataError(f"request row missing columns {missing}")
        try:
            req = cls(
                case_id=row["case_id"].strip(),
                campaign_id=row["campaign_id"].strip(),
                question=row["question"],
                as_of=row["as_of"].strip(),
                decision_deadline=row["decision_deadline"].strip(),
                budget_usd=float(row["budget_usd"]),
                objective=row["objective"].strip(),
                success_event=row["success_event"].strip(),
                outcome_value_usd=_opt_float(row["outcome_value_usd"]),
                incentive_cost_usd=_opt_float(row["incentive_cost_usd"]),
                secondary_metric=row["secondary_metric"].strip(),
                secondary_operator=row["secondary_operator"].strip(),
                secondary_limit_pct=float(row["secondary_limit_pct"]),
            )
        except (ValueError, AttributeError) as exc:
            raise DataError(f"bad request row {row.get('case_id')!r}: {exc}") from exc
        if req.objective not in OBJECTIVES:
            log.warning("%s: unknown objective %r", req.case_id, req.objective)
        if req.secondary_operator not in OPERATORS:
            raise DataError(f"{req.case_id}: unsupported operator {req.secondary_operator!r}")
        return req


def load_requests(path: Path | str) -> list[Request]:
    path = Path(path)
    if not path.exists():
        raise DataError(f"requests file not found: {path}")
    with path.open(encoding="utf-8", newline="") as fh:
        rows = list(csv.DictReader(fh))
    requests = [Request.from_row(r) for r in rows]
    ids = [r.case_id for r in requests]
    if len(ids) != len(set(ids)):
        raise DataError(f"duplicate case_id values in {path}")
    log.info("loaded %d requests from %s", len(requests), path.name)
    return requests


@dataclass
class Dataset:
    """In-memory, indexed copy of every kickoff table."""

    root: Path = DATASET_DIR
    tables: dict[str, list[Row]] = field(default_factory=dict)

    def __post_init__(self) -> None:
        self.root = Path(self.root)
        if not self.root.is_dir():
            raise DataError(f"dataset directory not found: {self.root}")
        for name in DB_NAMES:
            self.tables[name] = self._load_table(name)
        self._index()
        self.briefs = self._load_briefs()

    # ------------------------------------------------------------------ loading
    def _load_table(self, name: str) -> list[Row]:
        path = self.root / f"{name}.sqlite"
        if not path.exists():
            raise DataError(f"missing database {path}")
        uri = f"file:{path.as_posix()}?mode=ro"
        try:
            con = sqlite3.connect(uri, uri=True)
            con.row_factory = sqlite3.Row
            try:
                rows = [dict(r) for r in con.execute(f'SELECT * FROM "{name}"')]
            finally:
                con.close()
        except sqlite3.Error as exc:
            raise DataError(f"cannot read {path.name}: {exc}") from exc
        log.debug("loaded %d rows from %s", len(rows), name)
        return rows

    def _load_briefs(self) -> dict[str, Row]:
        """Map campaign_id -> {path, text, brand_slug} from campaign_briefs/*.md."""
        briefs: dict[str, Row] = {}
        brief_dir = self.root / "campaign_briefs"
        for path in sorted(brief_dir.glob("*.md")):
            text = path.read_text(encoding="utf-8")
            marker = "**Campaign ID** `"
            pos = text.find(marker)
            if pos < 0:
                log.warning("brief %s has no campaign id", path.name)
                continue
            cid = text[pos + len(marker):].split("`", 1)[0].strip()
            briefs[cid] = {"path": f"campaign_briefs/{path.name}", "text": text, "slug": path.stem}
        return briefs

    def _index(self) -> None:
        t = self.tables
        self.ads = {r["ad_id"]: r for r in t["ads"]}
        self.scopes = {r["scope_id"]: r for r in t["case_scopes"]}
        self.deliveries = {r["delivery_id"]: r for r in t["delivery_report"]}
        self.scopes_by_case: dict[str, list[Row]] = defaultdict(list)
        for s in t["case_scopes"]:
            if s["case_id"] is not None:
                self.scopes_by_case[s["case_id"]].append(s)
        self.deliveries_by_scope: dict[str, list[Row]] = defaultdict(list)
        for d in t["delivery_report"]:
            self.deliveries_by_scope[d["scope_id"]].append(d)
        self.limits_by_scope: dict[str, list[Row]] = defaultdict(list)
        for lim in t["ad_limits"]:
            self.limits_by_scope[lim["scope_id"]].append(lim)
        self.outcomes_by_delivery: dict[str, list[Row]] = defaultdict(list)
        for o in t["outcome_reports"]:
            self.outcomes_by_delivery[o["delivery_id"]].append(o)
        self.secondary_by_delivery: dict[str, list[Row]] = defaultdict(list)
        for s in t["secondary_reports"]:
            self.secondary_by_delivery[s["delivery_id"]].append(s)
        self.ab_by_delivery: dict[str, list[Row]] = defaultdict(list)
        self.ab_by_comparison: dict[str, list[Row]] = defaultdict(list)
        for a in t["ab_tests"]:
            self.ab_by_delivery[a["delivery_id"]].append(a)
            self.ab_by_comparison[a["comparison_id"]].append(a)
        self.segments_by_delivery: dict[str, list[Row]] = defaultdict(list)
        for v in t["video_segment_metrics"]:
            self.segments_by_delivery[v["delivery_id"]].append(v)
        for rows in self.segments_by_delivery.values():
            rows.sort(key=lambda r: r["segment_start_ms"])
        self._check_integrity()

    def _check_integrity(self) -> None:
        problems = 0
        for d in self.tables["delivery_report"]:
            if d["scope_id"] not in self.scopes:
                log.warning("delivery %s references unknown scope %s", d["delivery_id"], d["scope_id"])
                problems += 1
            if d["ad_id"] not in self.ads:
                log.warning("delivery %s references unknown ad %s", d["delivery_id"], d["ad_id"])
                problems += 1
        for name in ("outcome_reports", "secondary_reports", "ab_tests", "video_segment_metrics"):
            for r in self.tables[name]:
                if r["delivery_id"] not in self.deliveries:
                    log.warning("%s row references unknown delivery %s", name, r["delivery_id"])
                    problems += 1
        if problems:
            log.warning("dataset integrity: %d dangling references", problems)

    # ---------------------------------------------------------------- accessors
    def case_scopes(self, case_id: str) -> list[Row]:
        scopes = self.scopes_by_case.get(case_id, [])
        if not scopes:
            log.warning("%s: no scopes found", case_id)
        return scopes

    def scope_deliveries(self, scope_id: str, as_of: str) -> list[Row]:
        """Deliveries in a scope that ran on or before the cutoff."""
        return [d for d in self.deliveries_by_scope.get(scope_id, []) if d["delivery_date"] <= as_of]

    def visible(self, rows: Iterable[Row], as_of: str, date_key: str = "reported_on") -> list[Row]:
        return sorted((r for r in rows if r[date_key] <= as_of), key=lambda r: r[date_key])

    def outcome_history(self, delivery_id: str, event: str, as_of: str) -> list[Row]:
        rows = [o for o in self.outcomes_by_delivery.get(delivery_id, []) if o["event"] == event]
        return self.visible(rows, as_of)

    def secondary_history(self, delivery_id: str, metric: str, as_of: str) -> list[Row]:
        rows = [s for s in self.secondary_by_delivery.get(delivery_id, []) if s["metric"] == metric]
        return self.visible(rows, as_of)

    def future_reports(self, delivery_id: str, as_of: str) -> list[Row]:
        """Reports published after the cutoff (used only to explain what is pending)."""
        out = [o for o in self.outcomes_by_delivery.get(delivery_id, []) if o["reported_on"] > as_of]
        out += [s for s in self.secondary_by_delivery.get(delivery_id, []) if s["reported_on"] > as_of]
        return out

    def scope_limits(self, scope_id: str) -> list[Row]:
        return list(self.limits_by_scope.get(scope_id, []))

    def media_files(self, ad: Row) -> list[Path]:
        raw = (ad.get("media_path") or "").strip()
        return [self.root / p.strip() for p in raw.splitlines() if p.strip()]

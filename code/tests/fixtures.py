"""Build a tiny synthetic dataset (same schemas as the kickoff SQLite files) in a temp dir."""
from __future__ import annotations

import csv
import sqlite3
import tempfile
from pathlib import Path

SCHEMAS = {
    "ab_tests": "comparison_id TEXT, arm_id TEXT, delivery_id TEXT, assignment_method TEXT, "
                "changed_element TEXT, held_fixed TEXT, reported_on TEXT",
    "ad_limits": "limit_id TEXT, scope_id TEXT, ad_id TEXT, max_spend_usd REAL, remaining_capacity INTEGER, "
                 "effective_on TEXT, reported_on TEXT, reason TEXT",
    "ads": "ad_id TEXT, campaign_id TEXT, ad_copy TEXT, cta TEXT, media_path TEXT, ad_source TEXT, brand TEXT",
    "case_scopes": "scope_id TEXT, case_id TEXT, country TEXT, region TEXT, audience TEXT, platform TEXT, "
                   "channel TEXT, device TEXT, os TEXT, language TEXT, age_band TEXT, eligible INTEGER, "
                   "max_spend_usd REAL",
    "delivery_report": "delivery_id TEXT, scope_id TEXT, delivery_date TEXT, impressions INTEGER, clicks INTEGER, "
                       "interactions INTEGER, video_starts INTEGER, spend_usd REAL, ad_id TEXT",
    "outcome_reports": "report_id TEXT, delivery_id TEXT, event TEXT, stage TEXT, count INTEGER, reported_on TEXT, "
                       "settles_on TEXT, measurement_definition TEXT",
    "secondary_reports": "report_id TEXT, delivery_id TEXT, metric TEXT, numerator INTEGER, denominator INTEGER, "
                         "window_days INTEGER, reported_on TEXT, settles_on TEXT",
    "video_segment_metrics": "segment_report_id TEXT, delivery_id TEXT, segment_start_ms INTEGER, "
                             "segment_end_ms INTEGER, playbacks_at_start INTEGER, playbacks_at_end INTEGER, "
                             "cta_clicks INTEGER, reported_on TEXT",
}

EVENT = "qualifying_order"
METRIC = "return_rate"


def scope(scope_id, case_id="case_t", eligible=1, cap=None, region="R"):
    return dict(scope_id=scope_id, case_id=case_id, country="US", region=region, audience="aud",
                platform="Facebook", channel="facebook_feed", device="mobile", os="iOS", language="en-US",
                age_band="18+", eligible=eligible, max_spend_usd=cap)


def delivery(delivery_id, scope_id, ad_id, spend, date="2026-01-05"):
    return dict(delivery_id=delivery_id, scope_id=scope_id, delivery_date=date, impressions=1000, clicks=50,
                interactions=60, video_starts=None, spend_usd=spend, ad_id=ad_id)


def outcome(report_id, delivery_id, count, reported_on="2026-01-08", settles_on=None, definition=None,
            event=EVENT):
    return dict(report_id=report_id, delivery_id=delivery_id, event=event, stage="outcome", count=count,
                reported_on=reported_on, settles_on=settles_on, measurement_definition=definition)


def secondary(report_id, delivery_id, num, den, reported_on="2026-01-09", settles_on=None):
    return dict(report_id=report_id, delivery_id=delivery_id, metric=METRIC, numerator=num, denominator=den,
                window_days=7, reported_on=reported_on, settles_on=settles_on)


def limit(limit_id, scope_id, ad_id, max_spend, reason="Current signed spend clearance for this placement.",
          effective_on="2026-01-09", reported_on=None):
    return dict(limit_id=limit_id, scope_id=scope_id, ad_id=ad_id, max_spend_usd=max_spend,
                remaining_capacity=None, effective_on=effective_on, reported_on=reported_on or effective_on,
                reason=reason)


def request(question="Where should the budget go?", budget=200, objective="cost_per_outcome", as_of="2026-01-10",
            operator="<=", limit_pct=10, value=None, incentive=None, case_id="case_t"):
    return dict(case_id=case_id, campaign_id="campaign_t", question=question, as_of=as_of,
                decision_deadline="2026-01-12", budget_usd=str(budget), objective=objective, success_event=EVENT,
                outcome_value_usd="" if value is None else str(value),
                incentive_cost_usd="" if incentive is None else str(incentive),
                secondary_metric=METRIC, secondary_operator=operator, secondary_limit_pct=str(limit_pct))


def build(tables: dict[str, list[dict]], requests: list[dict] | None = None) -> Path:
    """Write SQLite files (and optional requests CSV + a brief) to a new temp dir; return the dir."""
    root = Path(tempfile.mkdtemp(prefix="campaign_fixture_"))
    tables = dict(tables)
    if "ads" not in tables:  # one catalog row per ad that delivered
        ad_ids = sorted({d["ad_id"] for d in tables.get("delivery_report", [])})
        tables["ads"] = [dict(ad_id=a, campaign_id="campaign_t", ad_copy="copy", cta="Shop now", media_path="",
                              ad_source="campaign", brand="Test") for a in ad_ids]
    for name, cols in SCHEMAS.items():
        con = sqlite3.connect(root / f"{name}.sqlite")
        con.execute(f'CREATE TABLE "{name}" ({cols})')
        rows = tables.get(name, [])
        if rows:
            keys = list(rows[0])
            con.executemany(f'INSERT INTO "{name}" ({",".join(keys)}) VALUES ({",".join("?" * len(keys))})',
                            [tuple(r[k] for k in keys) for r in rows])
        con.commit()
        con.close()
    (root / "campaign_briefs").mkdir()
    (root / "campaign_briefs" / "test.md").write_text("# Test\n\n- **Campaign ID** `campaign_t`\n", encoding="utf-8")
    if requests:
        with (root / "requests.csv").open("w", encoding="utf-8", newline="") as fh:
            w = csv.DictWriter(fh, fieldnames=list(requests[0]))
            w.writeheader()
            w.writerows(requests)
    return root

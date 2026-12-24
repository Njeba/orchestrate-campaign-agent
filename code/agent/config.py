"""Paths and logging configuration shared by the agent, evaluator and tests."""
from __future__ import annotations

import logging
import os
from pathlib import Path

CODE_DIR = Path(__file__).resolve().parent.parent
REPO_ROOT = CODE_DIR.parent
DATASET_DIR = Path(os.environ.get("CAMPAIGN_DATASET_DIR", REPO_ROOT / "dataset"))

DB_NAMES = (
    "ab_tests",
    "ad_limits",
    "ads",
    "case_scopes",
    "delivery_report",
    "outcome_reports",
    "secondary_reports",
    "video_segment_metrics",
)

_LOG_FORMAT = "%(asctime)s %(levelname)s %(name)s: %(message)s"


def setup_logging(level: str | int | None = None) -> None:
    """Configure root logging once. Level comes from AGENT_LOG_LEVEL (default INFO)."""
    level = level or os.environ.get("AGENT_LOG_LEVEL", "INFO")
    root = logging.getLogger()
    if not root.handlers:
        logging.basicConfig(level=level, format=_LOG_FORMAT)
    else:
        root.setLevel(level)

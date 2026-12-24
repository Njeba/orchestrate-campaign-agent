"""Frames covering the windows of a video that actually played.

For every video delivery with video_segment_metrics, the played windows come from the segment timestamps
(measured from the start of the original video). The precompute describes, for each video, frames at the start
and end of each delivery's played range and at the midpoint of every segment; frames are cached by media path
and timestamp and are never described twice. Tools report the frames inside each segment and the coverage:

  complete  every played segment visible at the cutoff has at least one described frame inside its window
  partial   some do
  none      none do (precompute not run, or the video could not be read)

Missing frames are never evidence that a creative fails a requirement: the constraint validator refuses a
creative requirement that excludes an ad whose played-window coverage is not complete.
"""
from __future__ import annotations

import json
from collections import defaultdict
from pathlib import Path
from typing import Any

from .config import REPO_ROOT

SEGMENT_FRAME_CACHE = REPO_ROOT / "cache" / "segment_frames.json"


def _key(t: float) -> str:
    return f"{t:.1f}"


def stamps_for(windows_ms: list[tuple[int, int]]) -> list[float]:
    """Start and end of the played range plus each segment's midpoint, in seconds at 0.1 s resolution."""
    w = sorted(windows_ms)
    out = {round(w[0][0] / 1000 + 0.05, 1), round(w[-1][1] / 1000 - 0.05, 1)}
    out |= {round((a + b) / 2000, 1) for a, b in w}
    return sorted(out)


def plan(ds) -> dict[str, dict[str, list[tuple[int, int]]]]:
    """{media_path: {delivery_id: [(start_ms, end_ms), ...]}} for every video delivery with segment metrics."""
    deliveries = {d["delivery_id"]: d for d in ds.tables["delivery_report"]}
    out: dict[str, dict[str, list]] = defaultdict(lambda: defaultdict(list))
    for s in ds.tables.get("video_segment_metrics", []):
        d = deliveries.get(s["delivery_id"])
        if d is None:
            continue
        for media in (ds.ads[d["ad_id"]].get("media_path") or "").splitlines():
            if media.strip().lower().endswith(".mp4"):
                out[media.strip()][s["delivery_id"]].append((int(s["segment_start_ms"]), int(s["segment_end_ms"])))
    return {m: {d: sorted(set(w)) for d, w in ds_.items()} for m, ds_ in out.items()}


def needed_stamps(ds) -> dict[str, list[float]]:
    return {m: sorted({t for w in dels.values() for t in stamps_for(w)}) for m, dels in plan(ds).items()}


def load_cache(path: Path | None = None) -> dict[str, Any]:
    path = path or SEGMENT_FRAME_CACHE
    try:
        return json.loads(path.read_text(encoding="utf-8")) if path.exists() else {}
    except (OSError, json.JSONDecodeError):
        return {}


def frames_in(cache: dict, media: str, start_ms: int, end_ms: int) -> list[dict]:
    frames = (cache.get(media) or {}).get("frames") or {}
    return [{"t_s": float(k), "description": v["description"]} for k, v in sorted(frames.items(), key=lambda x: float(x[0]))
            if start_ms / 1000 - 1e-9 <= float(k) <= end_ms / 1000 + 1e-9 and v.get("description")]


def coverage(cache: dict, media: str, windows_ms: list[tuple[int, int]]) -> dict[str, Any]:
    covered = [w for w in windows_ms if frames_in(cache, media, *w)]
    status = "none" if not covered else "complete" if len(covered) == len(windows_ms) else "partial"
    return {"status": status, "segments_covered": len(covered), "segments_played": len(windows_ms),
            "played_windows_s": [[round(a / 1000, 3), round(b / 1000, 3)] for a, b in windows_ms],
            "note": None if status == "complete" else
            "visual coverage of the played footage is incomplete: missing frames are not evidence that the "
            "creative fails a requirement; say so and decide on the other evidence"}

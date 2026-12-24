"""Played-window frames: planning, coverage, tool output, the validator rule that missing frames never exclude a
creative, and the precompute's no-repeat caching. Stubbed vision calls only; no network."""
import json
import shutil
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from agent import precompute, segment_frames as sf  # noqa: E402
from agent.data import Dataset, load_requests  # noqa: E402
from agent.tools import CaseContext, dispatch  # noqa: E402

DATASET = ROOT.parent / "dataset"
DS = Dataset(DATASET)
REQS = {r.case_id: r for r in load_requests(DATASET / "marketing_requests.csv")}
JBL = "media/jbl/soundgear-sisters-training-1022795287549995.mp4"
REQ_192 = {"kind": "require_creative", "allowed_ad_ids": ["ad_201"], "scope_id": "scope_1161",
           "requirement": "side-on view of the clip while moving", "evidence_ids": ["ad_201"],
           "quote": "The fit placement requires a side-on view that makes the position of the blue open-ear clip "
                    "visible while the wearer is moving."}


def full_cache(media=JBL, desc="side view of the wearer"):
    return {media: {"frames": {sf._key(t): {"description": desc} for t in sf.needed_stamps(DS)[media]}}}


class Planning(unittest.TestCase):
    def test_every_video_with_segments_is_planned(self):
        need = sf.needed_stamps(DS)
        self.assertEqual(len(need), 28)
        self.assertEqual(sum(len(v) for v in need.values()), 216)
        self.assertTrue(any(31.7 <= t <= 35.8 for t in need[JBL]))    # ad_201's played window in case_192

    def test_stamps_cover_start_end_and_each_segment(self):
        w = [(31700, 33011), (33011, 34610), (34610, 35800)]
        st = sf.stamps_for(w)
        self.assertEqual(st[0], 31.8)
        self.assertEqual(st[-1], 35.8)
        for a, b in w:
            self.assertTrue(any(a / 1000 <= t <= b / 1000 for t in st))

    def test_coverage_statuses(self):
        w = [(0, 1000), (1000, 2000)]
        self.assertEqual(sf.coverage({}, "v", w)["status"], "none")
        self.assertIn("not evidence", sf.coverage({}, "v", w)["note"])
        part = {"v": {"frames": {"0.5": {"description": "x"}}}}
        self.assertEqual(sf.coverage(part, "v", w)["status"], "partial")
        full = {"v": {"frames": {"0.5": {"description": "x"}, "1.5": {"description": "y"}}}}
        self.assertEqual(sf.coverage(full, "v", w)["status"], "complete")


class ToolsAndValidator(unittest.TestCase):
    def ctx(self, cache):
        c = CaseContext(DS, REQS["case_192"])
        c._seg_cache = cache
        return c

    def test_tools_return_played_frames_and_coverage(self):
        c = self.ctx(full_cache())
        segs = dispatch(c, "get_video_segments", {"delivery_id": "delivery_2073"})
        self.assertEqual(segs["visual_coverage"]["status"], "complete")
        self.assertTrue(all(s["played_frames"] for s in segs["segments"]))
        ins = dispatch(c, "inspect_creative", {"ad_id": "ad_201"})
        self.assertEqual(ins["played_footage_by_delivery"]["delivery_2073"]["visual_coverage"]["status"], "complete")

    def test_missing_frames_never_exclude_a_creative(self):
        c = self.ctx({})                                         # no frames at all
        dispatch(c, "inspect_creative", {"ad_id": "ad_201"})
        res = dispatch(c, "set_constraints", {"constraints": [REQ_192]})
        self.assertEqual(res["accepted"], [])
        self.assertIn("visual coverage of the played footage is incomplete", res["rejected"][0]["reason"])

    def test_requirement_accepted_when_played_footage_is_covered(self):
        c = self.ctx(full_cache())
        dispatch(c, "inspect_creative", {"ad_id": "ad_201"})
        res = dispatch(c, "set_constraints", {"constraints": [REQ_192]})
        self.assertEqual(len(res["accepted"]), 1, res["rejected"])


class PrecomputeCaching(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp(prefix="segtest_"))
        self.addCleanup(shutil.rmtree, self.tmp, ignore_errors=True)

    def test_cached_frames_are_never_described_again(self):
        calls = []

        def fake(client, rel, stamps):
            calls.append((rel, list(stamps)))
            return {sf._key(t): {"description": f"frame {t}", "model": "stub"} for t in stamps}

        with mock.patch.object(sf, "SEGMENT_FRAME_CACHE", self.tmp / "seg.json"), \
                mock.patch.object(precompute, "describe_segment_frames", fake), \
                mock.patch.object(precompute, "_client", lambda: None):
            first = precompute.run_segments(workers=2)
            n_first = len(calls)
            second = precompute.run_segments(workers=2)
            cache = json.loads((self.tmp / "seg.json").read_text(encoding="utf-8"))
        self.assertEqual(n_first, 28)
        self.assertEqual(sum(len(s) for _, s in calls), 216)
        self.assertEqual(len(calls), n_first)                    # second run made no calls
        self.assertEqual(second["calls_made"], 0)
        self.assertEqual(first["delivery_coverage"]["partial"] + first["delivery_coverage"]["none"], 0)
        self.assertIn("coverage", cache[JBL])


if __name__ == "__main__":
    unittest.main()

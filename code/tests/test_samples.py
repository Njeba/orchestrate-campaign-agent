"""Integration checks against the kickoff dataset and the 37 worked sample plans.

Skipped automatically if the dataset directory is not present.
"""
import csv
import json
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from agent.analysis import OUTPUT_COLUMNS, analyse_case  # noqa: E402
from agent.comparisons import analyse_comparison  # noqa: E402
from agent.config import DATASET_DIR  # noqa: E402
from agent.data import Dataset, load_requests  # noqa: E402
import validate_samples  # noqa: E402

HAVE_DATA = (DATASET_DIR / "sample_output.csv").exists()


@unittest.skipUnless(HAVE_DATA, "kickoff dataset not available")
class SampleRegression(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.ds = Dataset(DATASET_DIR)
        cls.reqs = {r.case_id: r for r in load_requests(DATASET_DIR / "sample_marketing_requests.csv")}
        with (DATASET_DIR / "sample_output.csv").open(encoding="utf-8", newline="") as fh:
            cls.expected = {r["case_id"]: r for r in csv.DictReader(fh)}

    def test_all_samples_match_allocations_and_metrics(self):
        for cid, req in self.reqs.items():
            with self.subTest(case=cid):
                out = validate_samples.compare_case(self.ds, req, self.expected[cid])
                self.assertTrue(out["alloc_ok"], f"{out['exp']} != {out['got']}")
                self.assertTrue(out["unalloc_ok"], f"{out['exp_unalloc']} != {out['got_unalloc']}")
                self.assertTrue(out["metrics_ok"], out["metric_issues"][:5])

    def test_baseline_rows_follow_contract(self):
        for cid, req in self.reqs.items():
            with self.subTest(case=cid):
                row = analyse_case(self.ds, req).baseline_row()
                self.assertEqual(tuple(row), OUTPUT_COLUMNS)
                total = 0.0
                for col in OUTPUT_COLUMNS:
                    if col.endswith("_json"):
                        val = json.loads(row[col])
                        self.assertIsInstance(val, list)
                        self.assertTrue(all(isinstance(x, dict) for x in val))
                        self.assertNotIn("\n", row[col])
                for a in json.loads(row["allocations_json"]):
                    total += a["allocation_usd"]
                self.assertAlmostEqual(total + float(row["unallocated_budget_usd"]), req.budget_usd, places=2)

    def test_completed_comparison_numbers(self):
        a = analyse_case(self.ds, self.reqs["case_01"])
        comp = {c.comparison_id: c for c in a.comparisons}["ab-test_01"]
        arms = {x.arm_id: x for x in comp.arms}
        self.assertEqual((arms["arm_01"].cost_per_outcome, arms["arm_01"].sec_rate_pct), (6.0, 12.0))
        self.assertEqual((arms["arm_02"].cost_per_outcome, arms["arm_02"].sec_rate_pct), (9.0, 4.0))
        self.assertEqual(comp.winner(), "arm_02")

    def test_multi_change_comparison_not_credited_to_one_element(self):
        a = analyse_case(self.ds, self.reqs["case_32"])
        comp = {c.comparison_id: c for c in a.comparisons}["ab-test_32"]
        self.assertFalse(comp.isolates_single_change)

    def test_test_cost_against_post_rollout_balance(self):
        fits = analyse_case(self.ds, self.reqs["case_636"]).test_cost
        short = analyse_case(self.ds, self.reqs["case_637"]).test_cost
        self.assertEqual((fits["estimated_cost_usd"], fits["available_for_test_usd"], fits["fits_budget"]),
                         (50.0, 60.0, True))
        self.assertEqual((short["available_for_test_usd"], short["fits_budget"], short["shortfall_usd"]),
                         (30.0, False, 20.0))

    def test_video_segment_rates(self):
        segs = analyse_case(self.ds, self.reqs["case_34"]).segments
        flat = {s["segment_report_id"]: s for v in segs.values() for s in v}
        self.assertEqual(flat["video-segment_473"]["cta_per_100_starts"], 5.28)
        self.assertEqual(flat["video-segment_473"]["window"], "00:04–00:07.8")

    def test_refill_delivery_excluded_from_pooled_arm(self):
        # ab-test_219: the refill delivery ran in a separate scope and must not be pooled
        req = self.reqs["case_01"]  # any request works for pooling structure; metrics follow its event names
        comp = analyse_comparison(self.ds, req, "ab-test_219")
        arm = {a.arm_id: a for a in comp.arms}["arm_02"]
        self.assertIn("delivery_541", [d for d, _ in arm.excluded])
        self.assertNotIn("delivery_541", arm.deliveries)


if __name__ == "__main__":
    unittest.main()

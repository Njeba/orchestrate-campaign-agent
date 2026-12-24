"""Tools: case binding, cutoff, ledger recording, calculate and test-cost guards."""
import shutil
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from agent.config import DATASET_DIR  # noqa: E402
from agent.data import Dataset, load_requests  # noqa: E402
from agent.tools import CaseContext, dispatch  # noqa: E402
from tests import fixtures as fx  # noqa: E402

HAVE_DATA = (DATASET_DIR / "marketing_requests.csv").exists()


class SyntheticTools(unittest.TestCase):
    def setUp(self):
        tables = {
            "case_scopes": [fx.scope("s1", cap=80), fx.scope("s2", cap=50, case_id="case_other")],
            "delivery_report": [fx.delivery("d1", "s1", "ad_a", 60), fx.delivery("d2", "s2", "ad_b", 60),
                                fx.delivery("d9", "s1", "ad_a", 60, date="2026-01-20")],
            "outcome_reports": [fx.outcome("o1", "d1", 20), fx.outcome("o1late", "d1", 3, reported_on="2026-01-15"),
                                fx.outcome("o2", "d2", 10)],
            "secondary_reports": [fx.secondary("x1", "d1", 1, 20),
                                  fx.secondary("x1late", "d1", 9, 20, reported_on="2026-01-15")],
        }
        root = fx.build(tables, [fx.request()])
        self.addCleanup(shutil.rmtree, root, ignore_errors=True)
        self.ds = Dataset(root)
        self.req = load_requests(root / "requests.csv")[0]
        self.ctx = CaseContext(self.ds, self.req)

    def test_rejects_ids_from_other_cases(self):
        c = self.ctx
        self.assertIn("error", dispatch(c, "get_request", {"case_id": "case_other"}))
        self.assertIn("error", dispatch(c, "get_brief", {"campaign_id": "campaign_other"}))
        self.assertIn("error", dispatch(c, "get_scopes", {"case_id": "case_other"}))
        self.assertIn("error", dispatch(c, "query_performance", {"scope_id": "s2"}))
        self.assertIn("error", dispatch(c, "query_performance", {"delivery_id": "d2"}))
        self.assertIn("error", dispatch(c, "get_video_segments", {"delivery_id": "d2"}))
        self.assertIn("error", dispatch(c, "inspect_creative", {"ad_id": "ad_zz"}))
        self.assertIn("error", dispatch(c, "run_allocator", {"case_id": "case_other"}))
        self.assertIn("error", dispatch(c, "get_ab_tests", {"case_id": "case_other"}))
        self.assertFalse(c.ledger.has_source("s2"))

    def test_bad_calls_return_errors_not_exceptions(self):
        self.assertIn("error", dispatch(self.ctx, "no_such_tool", {}))
        self.assertIn("error", dispatch(self.ctx, "get_request", "{not json"))
        self.assertIn("error", dispatch(self.ctx, "get_request", {"wrong_arg": 1}))
        self.assertTrue(all(not call["ok"] for call in self.ctx.ledger.calls))

    def test_cutoff_applies_to_tool_results(self):
        res = dispatch(self.ctx, "query_performance", {"scope_id": "s1"})
        cand = res["candidates"][0]
        self.assertEqual(cand["qualifying_outcomes"], 20)            # not the post-cutoff 3
        self.assertEqual(cand["secondary"]["numerator"], 1)          # not the post-cutoff 9
        self.assertEqual(cand["delivery_ids"], ["d1"])               # d9 ran after the cutoff
        detail = dispatch(self.ctx, "query_performance", {"delivery_id": "d1"})["delivery"]
        self.assertEqual([o["report_id"] for o in detail["outcome_reports"]], ["o1"])
        self.assertFalse(self.ctx.ledger.has_source("o1late"))
        self.assertIn("error", dispatch(self.ctx, "query_performance", {"delivery_id": "d9"}))

    def test_ledger_records_ids_and_numbers(self):
        dispatch(self.ctx, "query_performance", {"scope_id": "s1"})
        self.assertTrue(self.ctx.ledger.has_source("o1") and self.ctx.ledger.has_source("x1"))
        self.assertTrue(self.ctx.ledger.knows_number(3.0))  # $60 / 20 outcomes
        self.assertTrue(self.ctx.ledger.knows_number(5.0))  # 1/20 = 5%

    def test_calculate_only_on_retrieved_numbers(self):
        dispatch(self.ctx, "query_performance", {"scope_id": "s1"})
        ok = dispatch(self.ctx, "calculate", {"op": "ratio", "operands": [60, 20], "label": "cpo"})
        self.assertEqual(ok["result"], 3.0)
        self.assertIn("error", dispatch(self.ctx, "calculate", {"op": "ratio", "operands": [61, 20]}))
        self.assertIn("error", dispatch(self.ctx, "calculate", {"op": "ratio", "operands": [60, 0]}))
        self.assertIn("error", dispatch(self.ctx, "calculate", {"op": "evil", "operands": [60, 20]}))
        ref = ok["ref"]
        chained = dispatch(self.ctx, "calculate", {"op": "product", "operands": [ref, 20]})
        self.assertEqual(chained["result"], 60.0)

    def test_run_allocator_and_exclusion_needs_notes(self):
        res = dispatch(self.ctx, "run_allocator", {"case_id": "case_t"})
        self.assertEqual(res["allocations"][0]["allocation_usd"], 80)
        self.assertIn("error", dispatch(self.ctx, "run_allocator", {"case_id": "case_t", "exclude_ads": ["ad_a"]}))
        res = dispatch(self.ctx, "run_allocator", {"case_id": "case_t", "exclude_ads": ["ad_a"],
                                                   "notes": "creative names the wrong store"})
        self.assertEqual(res["allocations"], [])
        self.assertEqual(len(self.ctx.alloc_runs), 2)

    def test_test_cost_overrides_must_be_stated(self):
        root = fx.build({"case_scopes": [fx.scope("s1", cap=80)],
                         "delivery_report": [fx.delivery("d1", "s1", "ad_a", 60)],
                         "outcome_reports": [fx.outcome("o1", "d1", 20)],
                         "secondary_reports": [fx.secondary("x1", "d1", 1, 20)]},
                        [fx.request(question="Test two arms at $25 per arm before Jan 30.", budget=150)])
        self.addCleanup(shutil.rmtree, root, ignore_errors=True)
        ds = Dataset(root)
        ctx = CaseContext(ds, load_requests(root / "requests.csv")[0])
        res = dispatch(ctx, "estimate_test_cost", {})
        self.assertEqual((res["estimated_cost_usd"], res["available_for_test_usd"], res["fits_budget"]),
                         (50.0, 70.0, True))
        self.assertIn("error", dispatch(ctx, "estimate_test_cost", {"price_per_arm": 10}))  # not stated anywhere
        self.assertIn("error", dispatch(ctx, "estimate_test_cost", {"arms": 9}))


@unittest.skipUnless(HAVE_DATA, "kickoff dataset not available")
class RealDataTools(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.ds = Dataset(DATASET_DIR)
        cls.reqs = {r.case_id: r for r in load_requests(DATASET_DIR / "marketing_requests.csv")}

    def test_peer_reference_delivery_is_reachable_but_not_fundable(self):
        ctx = CaseContext(self.ds, self.reqs["case_68"])  # names peer delivery_1977 (New Balance)
        res = dispatch(ctx, "query_performance", {"delivery_id": "delivery_1977"})
        self.assertNotIn("error", res)
        self.assertEqual(res["delivery"]["ad_source"], "peer")
        self.assertNotIn(res["delivery"]["scope_id"], ctx.scopes)  # benchmark only: never an allocator scope
        alloc = dispatch(ctx, "run_allocator", {"case_id": "case_68"})
        self.assertNotIn("ad_95", {a["ad_variant_id"] for a in alloc["allocations"]})

    def test_own_reference_delivery_in_ineligible_scope(self):
        ctx = CaseContext(self.ds, self.reqs["case_46"])  # names delivery_1963 in an ineligible own scope
        res = dispatch(ctx, "query_performance", {"delivery_id": "delivery_1963"})
        self.assertNotIn("error", res)
        self.assertFalse(ctx.scopes[res["delivery"]["scope_id"]]["eligible"])

    def test_other_campaign_delivery_rejected(self):
        ctx = CaseContext(self.ds, self.reqs["case_46"])
        other = next(d for d in self.ds.tables["delivery_report"]
                     if d["delivery_id"] not in ctx.deliveries and d["delivery_id"] not in ctx.peer_deliveries)
        self.assertIn("error", dispatch(ctx, "query_performance", {"delivery_id": other["delivery_id"]}))

    def test_test_terms_from_limit_note(self):
        ctx = CaseContext(self.ds, self.reqs["case_88"])
        res = dispatch(ctx, "estimate_test_cost", {})
        self.assertEqual((res["estimated_cost_usd"], res["available_for_test_usd"], res["fits_budget"],
                          res["result_date"], res["fits_deadline"]), (50.0, 17.0, False, "2026-01-31", True))


if __name__ == "__main__":
    unittest.main()

"""Allocation rules on small synthetic datasets (no kickoff data needed)."""
import shutil
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from agent.allocator import allocate  # noqa: E402
from agent.data import Dataset, DataError, Request, load_requests  # noqa: E402
from tests import fixtures as fx  # noqa: E402


class SyntheticCase(unittest.TestCase):
    def make(self, tables, **req_kwargs):
        root = fx.build(tables, [fx.request(**req_kwargs)])
        self.addCleanup(shutil.rmtree, root, ignore_errors=True)
        ds = Dataset(root)
        req = load_requests(root / "requests.csv")[0]
        return ds, req

    @staticmethod
    def alloc(result):
        return sorted((a.ad_id, a.scope_id, a.amount) for a in result.allocations)


class AllocationTests(SyntheticCase):
    def base_tables(self):
        return {
            "case_scopes": [fx.scope("s1", cap=80), fx.scope("s2", cap=50), fx.scope("s3", eligible=0)],
            "delivery_report": [fx.delivery("d1", "s1", "ad_a", 60), fx.delivery("d2", "s1", "ad_b", 60),
                                fx.delivery("d3", "s2", "ad_a", 40), fx.delivery("d4", "s3", "ad_a", 10)],
            "outcome_reports": [fx.outcome("o1", "d1", 20), fx.outcome("o2", "d2", 10),
                                fx.outcome("o3", "d3", 8), fx.outcome("o4", "d4", 100)],
            "secondary_reports": [fx.secondary("x1", "d1", 1, 20), fx.secondary("x2", "d2", 1, 10),
                                  fx.secondary("x3", "d3", 0, 8), fx.secondary("x4", "d4", 0, 100)],
        }

    def test_fills_caps_by_efficiency_and_skips_ineligible(self):
        ds, req = self.make(self.base_tables())
        res = allocate(ds, req)
        # ad_a/s1 $3 per outcome (best), ad_a/s2 $5; s3 is ineligible despite huge counts
        self.assertEqual(self.alloc(res), [("ad_a", "s1", 80.0), ("ad_a", "s2", 50.0)])
        self.assertEqual(res.unallocated, 70.0)

    def test_budget_binds(self):
        ds, req = self.make(self.base_tables(), budget=100)
        self.assertEqual(self.alloc(allocate(ds, req)), [("ad_a", "s1", 80.0), ("ad_a", "s2", 20.0)])

    def test_failing_secondary_is_not_funded(self):
        t = self.base_tables()
        t["secondary_reports"][0] = fx.secondary("x1", "d1", 5, 20)  # 25% > 10%
        res = allocate(*self.make(t))
        self.assertEqual(self.alloc(res), [("ad_a", "s2", 50.0), ("ad_b", "s1", 80.0)])

    def test_pending_secondary_and_future_reports(self):
        t = self.base_tables()
        # latest visible secondary for d1 is pending; the settled value arrives after the cutoff
        t["secondary_reports"][0] = fx.secondary("x1", "d1", None, 20, reported_on="2026-01-09", settles_on="2026-01-12")
        t["secondary_reports"].append(fx.secondary("x1b", "d1", 0, 20, reported_on="2026-01-12"))
        res = allocate(*self.make(t))
        cand = {(c.ad_id, c.scope_id): c for c in res.candidates()}[("ad_a", "s1")]
        self.assertEqual(cand.secondary_status, "pending")
        self.assertNotIn(("ad_a", "s1", 80.0), self.alloc(res))

    def test_latest_visible_outcome_wins(self):
        t = self.base_tables()
        t["outcome_reports"].append(fx.outcome("o1b", "d1", 6, reported_on="2026-01-09",
                                               definition="Signed review replacing the cumulative snapshot."))
        res = allocate(*self.make(t))
        cand = {(c.ad_id, c.scope_id): c for c in res.candidates()}[("ad_a", "s1")]
        self.assertEqual(cand.qualifying_outcomes, 6)

    def test_proxy_report_is_skipped(self):
        t = self.base_tables()
        t["outcome_reports"].append(fx.outcome("o1p", "d1", 99, reported_on="2026-01-09",
                                               definition="Operational dashboard export. Includes repeated submissions."))
        res = allocate(*self.make(t))
        cand = {(c.ad_id, c.scope_id): c for c in res.candidates()}[("ad_a", "s1")]
        self.assertEqual(cand.qualifying_outcomes, 20)

    def test_ad_limit_then_next_best_fills_scope(self):
        t = self.base_tables()
        t["ad_limits"] = [fx.limit("l1", "s1", "ad_a", 30)]
        res = allocate(*self.make(t))
        self.assertEqual(self.alloc(res), [("ad_a", "s1", 30.0), ("ad_a", "s2", 50.0), ("ad_b", "s1", 50.0)])

    def test_provisional_and_future_limits_ignored(self):
        t = self.base_tables()
        t["ad_limits"] = [fx.limit("l1", "s1", "ad_a", 10, reason="Earlier provisional allocation limit."),
                          fx.limit("l2", "s1", "ad_a", 5, effective_on="2026-01-20")]
        res = allocate(*self.make(t))
        self.assertIn(("ad_a", "s1", 80.0), self.alloc(res))

    def test_later_binding_limit_replaces_earlier(self):
        t = self.base_tables()
        t["ad_limits"] = [fx.limit("l1", "s1", "ad_a", 70, effective_on="2026-01-05"),
                          fx.limit("l2", "s1", "ad_a", 25, effective_on="2026-01-09")]
        self.assertIn(("ad_a", "s1", 25.0), self.alloc(allocate(*self.make(t))))

    def test_zero_cap_scope_gets_nothing(self):
        t = self.base_tables()
        t["case_scopes"][0] = fx.scope("s1", cap=0)
        self.assertEqual(self.alloc(allocate(*self.make(t))), [("ad_a", "s2", 50.0)])

    def test_uncapped_scope_is_budget_bound(self):
        t = self.base_tables()
        t["case_scopes"][0] = fx.scope("s1", cap=None)
        res = allocate(*self.make(t, budget=150))
        self.assertEqual(self.alloc(res), [("ad_a", "s1", 150.0)])
        self.assertEqual(res.unallocated, 0)

    def test_floor_operator(self):
        t = self.base_tables()
        t["secondary_reports"] = [fx.secondary("x1", "d1", 47, 50), fx.secondary("x2", "d2", 40, 50),
                                  fx.secondary("x3", "d3", 46, 50), fx.secondary("x4", "d4", 50, 50)]
        res = allocate(*self.make(t, operator=">=", limit_pct=94))
        self.assertEqual(self.alloc(res), [("ad_a", "s1", 80.0)])  # 94% passes, 92% fails

    def test_net_value_needs_positive_contribution(self):
        t = self.base_tables()
        res = allocate(*self.make(t, objective="net_value", value=2.0))  # 20 x $2 < $60 spend everywhere
        self.assertEqual(res.allocations, [])
        res = allocate(*self.make(t, objective="net_value", value=10.0))
        self.assertTrue(res.allocations)


class ExclusiveModeTests(SyntheticCase):
    QUESTION = ("Book at most one complete block at its signed amount. No partial blocks. For each block, divide "
                "its quoted budget by the historical spend on that ad and multiply by the qualifying outcomes "
                "from that same delivery. Round the projected count down to a whole outcome.")

    def tables(self):
        block = "Signed indivisible booking for the next flight: ${} total. No partial placement."
        return {
            "case_scopes": [fx.scope("s1", cap=None)],
            "delivery_report": [fx.delivery("d1", "s1", "ad_a", 400), fx.delivery("d2", "s1", "ad_b", 400)],
            "outcome_reports": [fx.outcome("o1", "d1", 48), fx.outcome("o2", "d2", 64)],
            "secondary_reports": [fx.secondary("x1", "d1", 1, 50), fx.secondary("x2", "d2", 1, 50)],
            "ad_limits": [fx.limit("l1", "s1", "ad_a", 130, reason=block.format(130)),
                          fx.limit("l2", "s1", "ad_b", 60, reason=block.format(60))],
        }

    def test_picks_larger_projected_count_not_better_rate(self):
        ds, req = self.make(self.tables(), question=self.QUESTION, objective="max_confirmed_outcomes", budget=145)
        res = allocate(ds, req)
        # ad_a: floor(130*48/400)=15 ; ad_b: floor(60*64/400)=9 although ad_b has the better rate
        self.assertEqual(res.mode, "exclusive")
        self.assertEqual(self.alloc(res), [("ad_a", "s1", 130.0)])
        self.assertEqual(res.projections[("ad_a", "s1")].projected_outcomes, 15)
        self.assertEqual(res.unallocated, 15.0)

    def test_block_that_does_not_fit_is_skipped(self):
        ds, req = self.make(self.tables(), question=self.QUESTION, objective="max_confirmed_outcomes", budget=100)
        self.assertEqual(self.alloc(allocate(ds, req)), [("ad_b", "s1", 60.0)])


class DataErrorTests(unittest.TestCase):
    def test_missing_directory(self):
        with self.assertRaises(DataError):
            Dataset(Path("does/not/exist"))

    def test_bad_operator(self):
        row = fx.request(operator="<")
        with self.assertRaises(DataError):
            Request.from_row(row)

    def test_bad_number(self):
        row = fx.request()
        row["budget_usd"] = "abc"
        with self.assertRaises(DataError):
            Request.from_row(row)


if __name__ == "__main__":
    unittest.main()

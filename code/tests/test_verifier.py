"""Verifier, constraints, fallback and abstain rows (no model)."""
import json
import shutil
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from agent.config import DATASET_DIR  # noqa: E402
from agent.data import Dataset, load_requests  # noqa: E402
from agent.fallback import abstain_row, fallback_row  # noqa: E402
from agent.tools import CaseContext, dispatch  # noqa: E402
from agent.verifier import verify  # noqa: E402
from tests import fixtures as fx  # noqa: E402

HAVE_DATA = (DATASET_DIR / "sample_output.csv").exists()


def edit(row, col, fn):
    new = dict(row)
    new[col] = json.dumps(fn(json.loads(row[col])), separators=(",", ":"))
    return new


def codes(errors):
    return {e.code for e in errors}


class Synthetic(unittest.TestCase):
    QUESTION = ("Split the budget. The shared cap covers ad_a and ad_b together at $70 in total. "
                "Only the cut that shows the pickup screen may run.")

    def make(self, question=None, budget=200):
        tables = {
            "case_scopes": [fx.scope("s1", cap=80), fx.scope("s2", cap=60), fx.scope("s3", eligible=0)],
            "delivery_report": [fx.delivery("d1", "s1", "ad_a", 60), fx.delivery("d2", "s1", "ad_b", 60),
                                fx.delivery("d3", "s2", "ad_b", 40), fx.delivery("d4", "s3", "ad_a", 10)],
            "outcome_reports": [fx.outcome("o1", "d1", 20), fx.outcome("o2", "d2", 12), fx.outcome("o3", "d3", 10),
                                fx.outcome("o4", "d4", 50)],
            "secondary_reports": [fx.secondary("x1", "d1", 1, 20), fx.secondary("x2", "d2", 1, 12),
                                  fx.secondary("x3", "d3", 0, 10), fx.secondary("x4", "d4", 0, 50)],
        }
        root = fx.build(tables, [fx.request(question=question or self.QUESTION, budget=budget)])
        self.addCleanup(shutil.rmtree, root, ignore_errors=True)
        ds = Dataset(root)
        return CaseContext(ds, load_requests(root / "requests.csv")[0])

    # ---------------------------------------------------------- full checks
    def test_fallback_row_passes(self):
        ctx = self.make()
        row = fallback_row(ctx, "test")
        self.assertEqual(verify(row, ctx), [])

    def test_detects_budget_and_lock_violations(self):
        ctx = self.make()
        row = fallback_row(ctx, "test")
        bad = edit(row, "allocations_json", lambda a: [dict(a[0], allocation_usd=a[0]["allocation_usd"] + 5)] + a[1:])
        self.assertTrue({"budget", "lock"} <= codes(verify(bad, ctx)))
        bad = dict(row, unallocated_budget_usd="999")
        self.assertIn("budget", codes(verify(bad, ctx)))

    def test_detects_ineligible_scope_and_foreign_ids(self):
        ctx = self.make()
        row = fallback_row(ctx, "test")
        bad = edit(row, "allocations_json", lambda a: a + [{"ad_variant_id": "ad_a", "scope": {"scope_id": "s3"},
                                                            "allocation_usd": 1}])
        self.assertIn("eligibility", codes(verify(bad, ctx)))
        bad = edit(row, "evidence_refs_json", lambda r: r + [{"source_id": "outcome-report_999", "detail": "x"}])
        self.assertIn("evidence", codes(verify(bad, ctx)))

    def test_detects_invented_numbers_but_accepts_derived(self):
        ctx = self.make()
        row = fallback_row(ctx, "test")
        bad = edit(row, "decision_metrics_json", lambda m: [dict(m[0], spend_usd=61.37)] + m[1:])
        self.assertIn("number", codes(verify(bad, ctx)))
        # 60 / 20 = 3 is derivable from two numbers in the same object
        ok = edit(row, "comparisons_json", lambda c: c + [{"status": "proposed", "comparison_id": None,
                                                           "arms": ["a", "b"], "varied": ["x"], "held_fixed": ["y"],
                                                           "decision_rule": "switch if cheaper", "spend": 60,
                                                           "outcomes": 20, "cpo": 3}])
        self.assertNotIn("number", codes(verify(ok, ctx)))

    def test_detects_schema_errors(self):
        ctx = self.make()
        row = fallback_row(ctx, "test")
        self.assertIn("json", codes(verify(dict(row, comparisons_json="{}"), ctx)))
        self.assertIn("json", codes(verify(dict(row, comparisons_json="[1, 2]"), ctx)))
        self.assertIn("columns", codes(verify({k: row[k] for k in list(row)[:-1]}, ctx)))
        self.assertIn("rationale", codes(verify(dict(row, rationale=" "), ctx)))

    def test_secondary_meets_limit_must_be_consistent(self):
        ctx = self.make()
        row = fallback_row(ctx, "test")
        bad = edit(row, "decision_metrics_json",
                   lambda m: [dict(m[0], secondary=dict(m[0]["secondary"], meets_limit=False))] + m[1:])
        self.assertIn("metrics", codes(verify(bad, ctx)))

    # ---------------------------------------------------------- constraints
    def test_constraint_quote_and_tighten_rules(self):
        ctx = self.make()
        res = dispatch(ctx, "set_constraints", {"constraints": [
            {"kind": "shared_cap", "ad_ids": ["ad_a", "ad_b"], "max_usd": 70,
             "quote": "shared cap covers ad_a and ad_b together at $70"},
            {"kind": "scope_cap", "scope_id": "s1", "max_usd": 500, "quote": "Split the budget."},   # widens
            {"kind": "exclude", "target_id": "ad_a", "quote": "this sentence is not in the request"},
            {"kind": "secondary_limit_override", "limit_pct": 15, "quote": "Split the budget."},    # looser
            {"kind": "exclude", "target_id": "ad_zz", "quote": "Split the budget."},                # foreign id
        ]})
        self.assertEqual(len(res["accepted"]), 1)
        self.assertEqual(len(res["rejected"]), 4)

    def test_shared_cap_enforced_and_verified(self):
        ctx = self.make()
        dispatch(ctx, "set_constraints", {"constraints": [
            {"kind": "shared_cap", "ad_ids": ["ad_a", "ad_b"], "max_usd": 70,
             "quote": "shared cap covers ad_a and ad_b together at $70"}]})
        row = fallback_row(ctx, "test")
        total = sum(a["allocation_usd"] for a in json.loads(row["allocations_json"]))
        self.assertEqual(total, 70)
        self.assertEqual(verify(row, ctx), [])
        # forcing more spend past the shared cap is caught even if the lock were bypassed
        ctx.last_alloc.allocations[0].amount += 10
        bad = edit(row, "allocations_json", lambda a: [dict(a[0], allocation_usd=a[0]["allocation_usd"] + 10)] + a[1:])
        bad = dict(bad, unallocated_budget_usd=str(float(row["unallocated_budget_usd"]) - 10))
        self.assertIn("constraint", codes(verify(bad, ctx)))

    def test_creative_requirement_enforced(self):
        ctx = self.make()
        dispatch(ctx, "inspect_creative", {"ad_id": "ad_b"})
        res = dispatch(ctx, "set_constraints", {"constraints": [
            {"kind": "require_creative", "allowed_ad_ids": ["ad_b"], "requirement": "pickup screen visible",
             "evidence_ids": ["ad_b"], "quote": "Only the cut that shows the pickup screen may run."}]})
        self.assertEqual(len(res["accepted"]), 1, res["rejected"])
        row = fallback_row(ctx, "test")
        funded = {a["ad_variant_id"] for a in json.loads(row["allocations_json"])}
        self.assertEqual(funded, {"ad_b"})
        self.assertEqual(verify(row, ctx), [])

    def test_creative_requirement_needs_retrieved_evidence(self):
        ctx = self.make()
        res = dispatch(ctx, "set_constraints", {"constraints": [
            {"kind": "require_creative", "allowed_ad_ids": ["ad_b"], "requirement": "pickup screen visible",
             "evidence_ids": ["ad_b"], "quote": "Only the cut that shows the pickup screen may run."}]})
        self.assertEqual(len(res["accepted"]), 0)  # evidence not retrieved yet

    def test_max_placements_and_unsupported(self):
        ctx = self.make(question=self.QUESTION + " Book one placement only.")
        dispatch(ctx, "set_constraints", {"constraints": [
            {"kind": "max_placements", "n": 1, "quote": "Book one placement only."},
            {"kind": "unsupported", "description": "pickup screen check", "quote": "Only the cut that shows"}]})
        row = fallback_row(ctx, "test")
        self.assertEqual(len(json.loads(row["allocations_json"])), 1)
        self.assertEqual(verify(row, ctx), [])
        bad = dict(row, rationale="Fund the best ad.")
        self.assertIn("constraint", codes(verify(bad, ctx)))

    # -------------------------------------------------------------- abstain
    def test_abstain_row_reduced_checks(self):
        ctx = self.make()
        row = abstain_row(ctx, "model and fallback both failed verification")
        self.assertEqual(verify(row, ctx, abstain=True), [])
        self.assertEqual(json.loads(row["allocations_json"]), [])
        self.assertEqual(float(row["unallocated_budget_usd"]), 200.0)
        bad = edit(row, "allocations_json", lambda a: [{"ad_variant_id": "ad_a", "scope": {"scope_id": "s1"},
                                                        "allocation_usd": 5}])
        self.assertIn("abstain", codes(verify(bad, ctx, abstain=True)))
        self.assertIn("abstain", codes(verify(dict(row, rationale="nothing"), ctx, abstain=True)))
        self.assertIn("abstain", codes(verify(dict(row, unallocated_budget_usd="10"), ctx, abstain=True)))
        # an abstain row never passes the full check set (empty evidence, no lock)
        self.assertTrue(verify(row, ctx))


@unittest.skipUnless(HAVE_DATA, "kickoff dataset not available")
class RealDataVerifier(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.ds = Dataset(DATASET_DIR)
        cls.samples = {r.case_id: r for r in load_requests(DATASET_DIR / "sample_marketing_requests.csv")}
        cls.scored = {r.case_id: r for r in load_requests(DATASET_DIR / "marketing_requests.csv")}

    def test_reference_delivery_must_be_cited(self):
        req = self.scored["case_46"]
        ctx = CaseContext(self.ds, req)
        dispatch(ctx, "query_performance", {"delivery_id": "delivery_1963"})
        res = dispatch(ctx, "set_constraints", {"constraints": [
            {"kind": "reference_delivery", "delivery_id": "delivery_1963", "use_for": "benchmark",
             "quote": "Use delivery_1963 as the reference extract for this review."}]})
        self.assertEqual(len(res["accepted"]), 1, res["rejected"])
        row = fallback_row(ctx, "test")
        self.assertEqual(verify(row, ctx), [])
        bad = edit(row, "evidence_refs_json", lambda r: [x for x in r if x["source_id"] != "delivery_1963"])
        self.assertIn("constraint", codes(verify(bad, ctx)))

    def test_priced_test_requires_cost_fields(self):
        ctx = CaseContext(self.ds, self.samples["case_637"])
        row = fallback_row(ctx, "test")
        self.assertEqual(verify(row, ctx), [])
        bad = edit(row, "comparisons_json", lambda c: [{k: v for k, v in x.items() if k != "fits_budget"} for x in c])
        self.assertIn("test_cost", codes(verify(bad, ctx)))
        bad = edit(row, "comparisons_json", lambda c: [dict(x, fits_budget=True) if x.get("status") == "proposed"
                                                       else x for x in c])
        self.assertIn("test_cost", codes(verify(bad, ctx)))


if __name__ == "__main__":
    unittest.main()

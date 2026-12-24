"""Request-text constraint checks in the evaluator, partial-run comparison, and the separation between
compliance findings and the quality score. Real dataset text; no network."""
import copy
import csv
import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from agent.data import Dataset, load_requests  # noqa: E402
from evaluation import request_constraints as rc  # noqa: E402
from evaluation.checks import Evaluator  # noqa: E402
from evaluation.main import compare  # noqa: E402

DATASET = ROOT.parent / "dataset"
BASELINE_CSV = ROOT.parent / "runs" / "stepb-nollm-scored2" / "output.csv"
REQS = {r.case_id: r for r in load_requests(DATASET / "marketing_requests.csv")}


class Parse(unittest.TestCase):
    def test_case_82_latest_shared_cap_and_stated_amount(self):
        r = REQS["case_82"]
        cons, notes = rc.parse(r.question, r.as_of)
        by = {c.kind: c for c in cons}
        self.assertEqual(by["shared_cap"].ad_ids, ["ad_135", "ad_136"])
        self.assertEqual(by["shared_cap"].max_usd, 110)          # 2026-10-05 statement, not the 2026-09-29 $133
        self.assertIn("2026-10-05 is $110", by["shared_cap"].quote)
        self.assertEqual(by["stated_amount"].max_usd, 125)
        self.assertEqual(notes, [])

    def test_earlier_cutoff_uses_the_earlier_statement_and_none_before_both(self):
        q = REQS["case_82"].question
        self.assertEqual(next(c for c in rc.parse(q, "2026-10-01")[0] if c.kind == "shared_cap").max_usd, 133)
        cons, notes = rc.parse(q, "2026-09-01")
        self.assertFalse([c for c in cons if c.kind == "shared_cap"])
        self.assertTrue(notes)

    def test_every_shared_cap_request_parses(self):
        hits = [r for r in REQS.values() if "shared cap covers" in r.question]
        self.assertGreater(len(hits), 10)
        for r in hits:
            cons, _ = rc.parse(r.question, r.as_of)
            sc = [c for c in cons if c.kind == "shared_cap"]
            self.assertEqual(len(sc), 1, r.case_id)
            self.assertEqual(len(sc[0].ad_ids), 2, r.case_id)

    def test_at_most_one_and_unchecked_templates(self):
        one = next(r for r in REQS.values() if "Book at most one complete block" in r.question)
        self.assertIn("at_most_one", [c.kind for c in rc.parse(one.question, one.as_of)[0]])
        ref = REQS["case_46"]
        self.assertIn("reference extract", rc.unchecked(ref.question))


class Violations(unittest.TestCase):
    def test_case_82_baseline_125_flagged_and_corrected_110_passes(self):
        r = REQS["case_82"]
        cons, _ = rc.parse(r.question, r.as_of)
        baseline = {("ad_135", "scope_1381"): 72.0, ("ad_136", "scope_1382"): 53.0}
        corrected = {("ad_135", "scope_1381"): 72.0, ("ad_136", "scope_1382"): 38.0}
        bad = rc.violations(cons, baseline)
        self.assertEqual(len(bad), 1)
        self.assertIn("shared cap $110", bad[0])
        self.assertIn("$125 allocated", bad[0])
        self.assertEqual(rc.violations(cons, corrected), [])

    def test_at_most_one_and_stated_amount(self):
        cons = [rc.RequestConstraint("at_most_one", "Use at most one", n=1),
                rc.RequestConstraint("stated_amount", "has $100 left", max_usd=100)]
        self.assertEqual(rc.violations(cons, {("a", "s"): 60.0}), [])
        self.assertEqual(len(rc.violations(cons, {("a", "s"): 60.0, ("b", "s"): 50.0})), 2)


@unittest.skipUnless(BASELINE_CSV.exists(), "baseline run not present")
class EvaluatorCase82(unittest.TestCase):
    """End to end through the evaluator on the real baseline row."""

    @classmethod
    def setUpClass(cls):
        cls.ev = Evaluator(Dataset(DATASET))
        with BASELINE_CSV.open(encoding="utf-8", newline="") as fh:
            cls.row = next(r for r in csv.DictReader(fh) if r["case_id"] == "case_82")
        tr = ROOT.parent / "runs" / "stepb-nollm-scored2" / "traces" / "case_82.json"
        cls.trace = json.loads(tr.read_text(encoding="utf-8")) if tr.exists() else None

    def check(self, v, name):
        return next(c for c in v.decision if c.name == name)

    def corrected_row(self):
        row = copy.deepcopy(self.row)
        allocs = json.loads(row["allocations_json"])
        for a in allocs:
            if a["ad_variant_id"] == "ad_136":
                a["allocation_usd"] = 38
        row["allocations_json"] = json.dumps(allocs)
        row["unallocated_budget_usd"] = "15"
        return row

    def test_baseline_fails_decision_but_quality_is_not_adjusted(self):
        v = self.ev.evaluate(REQS["case_82"], self.row, self.trace, "fallback")
        self.assertIs(self.check(v, "request_constraints").ok, False)
        self.assertEqual(v.dim(v.decision), "fail")
        self.assertEqual(v.verdict, "FAIL")
        self.assertNotIn("compliance", [d[1] for d in v.deductions])   # quality not capped by this finding
        self.assertEqual(v.quality, 60)

    def test_corrected_allocation_passes(self):
        v = self.ev.evaluate(REQS["case_82"], self.corrected_row(), self.trace, "fallback")
        self.assertIs(self.check(v, "request_constraints").ok, True)
        self.assertNotIn("request_constraints", [c.name for c in v.all_checks() if c.failed])

    def test_misquoted_accepted_constraint_is_flagged(self):
        trace = copy.deepcopy(self.trace) or {}
        trace.setdefault("constraints", {})["accepted"] = [{
            "id": "c1", "kind": "shared_cap", "quote": "The shared cap is $999", "ad_ids": ["ad_135", "ad_136"],
            "max_usd": 999}]
        v = self.ev.evaluate(REQS["case_82"], self.corrected_row(), trace, "model")
        self.assertIs(self.check(v, "constraint_quotes").ok, False)
        trace["constraints"]["accepted"][0]["quote"] = "The shared cap published and effective on 2026-10-05 is $110"
        trace["constraints"]["accepted"][0]["max_usd"] = 110
        v = self.ev.evaluate(REQS["case_82"], self.corrected_row(), trace, "model")
        self.assertIs(self.check(v, "constraint_quotes").ok, True)
        self.assertIs(self.check(v, "constraints").ok, True)          # enforced in the final allocation


class PartialCompare(unittest.TestCase):
    def rec(self, cid, status="model", d="pass", q=80):
        return {"case_id": cid, "status": status, "verdict": "PASS", "evidence": d, "reasoning": d,
                "decision": d, "completeness": 100, "quality": q}

    def test_missing_cases_are_not_regressions(self):
        cur = [self.rec("a", q=90), self.rec("b", status="missing", d="n/a", q=None)]
        base = [self.rec("a"), self.rec("b"), self.rec("c")]
        out = compare(cur, base)
        self.assertEqual(out["matched"], 1)
        self.assertEqual(out["not_compared"], 1)
        self.assertEqual(out["summary"]["quality"], {"improved": 1})
        self.assertFalse(any(v.get("worse") for v in out["summary"].values()))


if __name__ == "__main__":
    unittest.main()

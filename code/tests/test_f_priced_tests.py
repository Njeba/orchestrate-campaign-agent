"""Priced follow-up tests: the agent must call estimate_test_cost, cost and budget-fit fields come from it,
budget fit uses the estimate and the final unallocated budget, and deadlines are never invented.
Cases are found by searching the dataset, not by id (the fix is general); one test replays run E2's case_426."""
import csv
import json
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from agent import rules  # noqa: E402
from agent.comparisons import result_deadline  # noqa: E402
from agent.data import Dataset, load_requests  # noqa: E402
from agent.fallback import fallback_row  # noqa: E402
from agent.orchestrator import deadline_note, normalise_comparisons, run_case  # noqa: E402
from agent.tools import CaseContext, dispatch  # noqa: E402
from agent.verifier import verify  # noqa: E402

DATASET = ROOT.parent / "dataset"
DS = Dataset(DATASET)
REQS = list(load_requests(DATASET / "marketing_requests.csv"))
BY_ID = {r.case_id: r for r in REQS}
E2 = ROOT.parent / "runs" / "e2-luna-scored"


def find(pred):
    for r in REQS:
        ctx = CaseContext(DS, r)
        if pred(r, ctx):
            return r
    raise AssertionError("no case matches")


def pricing(ctx):
    return ctx.test_pricing()


NOTE_PRICED = find(lambda r, c: pricing(c) == {"priced": True, "source": "current limit note"})
Q_PRICED = find(lambda r, c: pricing(c)["source"] == "question")
UNPRICED = find(lambda r, c: not pricing(c)["priced"] and not rules.test_terms([r.question] + c.current_limit_texts,
                                                                              int(r.as_of[:4])).found)
TEST = {"status": "proposed", "comparison_id": None, "arms": ["current version", "changed version"],
        "varied": ["one element"], "held_fixed": ["audience", "placement", "objective"],
        "decision_rule": "Adopt the change only if cost per outcome improves and the secondary limit holds."}


def cost_errors(errs):
    return [str(e) for e in errs if e.code == "test_cost"]


def row_with(row, comparisons):
    return dict(row, comparisons_json=json.dumps(comparisons))


class PricedTestRequiresEstimate(unittest.TestCase):
    def test_pricing_reads_limit_notes_as_well_as_the_question(self):
        self.assertTrue(CaseContext(DS, NOTE_PRICED).test_pricing()["priced"])
        self.assertIsNone(rules.test_terms([NOTE_PRICED.question], int(NOTE_PRICED.as_of[:4])).per_arm_usd)
        out = dispatch(CaseContext(DS, NOTE_PRICED), "get_request", {"case_id": NOTE_PRICED.case_id})
        self.assertEqual(out["test_pricing"]["source"], "current limit note")

    def test_priced_test_without_an_estimate_is_rejected(self):
        for req in (NOTE_PRICED, Q_PRICED):
            ctx = CaseContext(DS, req)
            dispatch(ctx, "run_allocator", {"case_id": req.case_id})
            row = dict(fallback_row(CaseContext(DS, req), "x"))      # any well-formed row for this case
            comps = normalise_comparisons(ctx, [dict(TEST)])            # no estimate in this context
            self.assertNotIn("estimated_cost_usd", comps[0])           # nothing is filled in silently
            errs = cost_errors(verify(row_with(row, comps), ctx))
            self.assertTrue(any("call estimate_test_cost" in e for e in errs), (req.case_id, errs))

    def test_missing_cost_or_budget_fields_are_rejected(self):
        ctx = CaseContext(DS, NOTE_PRICED)
        row = fallback_row(ctx, "x")                                    # calls the estimate itself
        comps = [c for c in json.loads(row["comparisons_json"]) if c.get("status") == "proposed"]
        self.assertTrue(comps and "estimated_cost_usd" in comps[0])
        for key in ("estimated_cost_usd", "available_for_test_usd", "fits_budget"):
            broken = [{k: v for k, v in comps[0].items() if k != key}]
            errs = cost_errors(verify(row_with(row, broken), ctx))
            self.assertTrue(any(f"lacks {key}" in e for e in errs), (key, errs))

    def test_wrong_budget_fit_and_wrong_cost_are_rejected(self):
        ctx = CaseContext(DS, NOTE_PRICED)
        row = fallback_row(ctx, "x")
        c = [x for x in json.loads(row["comparisons_json"]) if x.get("status") == "proposed"][0]
        errs = cost_errors(verify(row_with(row, [dict(c, fits_budget=not c["fits_budget"])]), ctx))
        self.assertTrue(any("fits_budget" in e for e in errs), errs)
        errs = cost_errors(verify(row_with(row, [dict(c, estimated_cost_usd=c["estimated_cost_usd"] + 7)]), ctx))
        self.assertTrue(any("differs from estimate_test_cost" in e for e in errs), errs)

    def test_affordable_test_passes_with_fields_from_the_estimate(self):
        ctx = CaseContext(DS, NOTE_PRICED)
        row = fallback_row(ctx, "x")
        c = [x for x in json.loads(row["comparisons_json"]) if x.get("status") == "proposed"][0]
        tc = ctx.last_test_cost
        self.assertEqual((c["estimated_cost_usd"], c["available_for_test_usd"], c["fits_budget"]),
                         (tc["estimated_cost_usd"], tc["available_for_test_usd"], tc["fits_budget"]))
        self.assertEqual(c["fits_budget"], tc["estimated_cost_usd"] <= float(row["unallocated_budget_usd"]) + 1e-9)
        self.assertEqual(cost_errors(verify(row, ctx)), [])

    def test_arm_count_must_match_the_estimate(self):
        ctx = CaseContext(DS, NOTE_PRICED)
        row = fallback_row(ctx, "x")
        c = [x for x in json.loads(row["comparisons_json"]) if x.get("status") == "proposed"][0]
        three = dict(c, arms=["a", "b", "c"])
        errs = cost_errors(verify(row_with(row, [three]), ctx))
        self.assertTrue(any("arms=3" in e for e in errs), errs)

    def test_unpriced_test_needs_no_estimate(self):
        ctx = CaseContext(DS, UNPRICED)
        row = fallback_row(ctx, "x")
        self.assertIsNone(ctx.last_test_cost)
        comps = normalise_comparisons(ctx, [dict(TEST)])
        self.assertNotIn("estimated_cost_usd", comps[0])
        self.assertEqual(cost_errors(verify(row_with(row, comps), ctx)), [])


class Deadlines(unittest.TestCase):
    def test_no_deadline_supplied_says_so_and_asserts_nothing(self):
        req = find(lambda r, c: c.test_pricing()["priced"] and not result_deadline(r.question, int(r.as_of[:4]))
                   and "by" not in r.question.lower().split("result")[-1][:0] and
                   not __import__("agent.comparisons").comparisons._RESULT_DEADLINE_RE.search(r.question))
        ctx = CaseContext(DS, req)
        row = fallback_row(ctx, "x")
        c = [x for x in json.loads(row["comparisons_json"]) if x.get("status") == "proposed"][0]
        self.assertNotIn("fits_deadline", c)
        self.assertEqual(c["deadline_check"], "no deadline provided")

    def test_a_stated_or_implied_result_date_is_never_called_missing(self):
        year = lambda r: int(r.as_of[:4])
        stated = {"result_deadline": None}
        r1 = find(lambda r, c: bool(result_deadline(r.question, year(r))))
        note = deadline_note(CaseContext(DS, r1), stated)
        self.assertIn(result_deadline(r1.question, year(r1)), note)
        self.assertNotIn("no deadline provided", note)
        from agent.comparisons import _RESULT_DEADLINE_RE
        r2 = find(lambda r, c: _RESULT_DEADLINE_RE.search(r.question) and not result_deadline(r.question, year(r)))
        note = deadline_note(CaseContext(DS, r2), stated)
        self.assertIn("does not date explicitly", note)

    def test_fits_deadline_is_copied_only_from_the_estimate(self):
        ctx = CaseContext(DS, Q_PRICED)
        dispatch(ctx, "run_allocator", {"case_id": Q_PRICED.case_id})
        comps = normalise_comparisons(ctx, [dict(TEST, fits_deadline=True)])
        self.assertNotIn("fits_deadline", comps[0])                     # model claim dropped without an estimate
        dispatch(ctx, "estimate_test_cost", {})
        comps = normalise_comparisons(ctx, [dict(TEST, fits_deadline=True)])
        tc = ctx.last_test_cost
        self.assertEqual(comps[0].get("fits_deadline"), tc.get("fits_deadline"))


class ModelLoop(unittest.TestCase):
    """The single retry: a priced test submitted without the estimate is sent back once with the reason."""

    def test_missing_estimate_uses_the_retry_and_the_estimate_fixes_it(self):
        from tests.test_llm_runner import Script, resp, TmpDir   # existing scripted-model helpers
        req = NOTE_PRICED
        ctx0 = CaseContext(DS, req)
        start = [resp([("get_request", {"case_id": req.case_id}), ("get_scopes", {"case_id": req.case_id}),
                       ("get_brief", {"campaign_id": req.campaign_id})]),
                 resp([("query_performance", {"scope_id": s}) for s in sorted(ctx0.scopes)]),
                 resp([("run_allocator", {"case_id": req.case_id})])]
        plan = {"creative_recommendations": [], "comparisons": [TEST], "evidence_refs": [],
                "rationale": "Fund the eligible confirmed line within its limit and keep the rest for the priced test."}
        items = start + [resp([("submit_plan", plan)]), resp([("estimate_test_cost", {})]),
                         resp([("submit_plan", plan)])]
        helper = TmpDir()
        helper.setUp()
        try:
            llm, _ = helper.client(Script(items))
            out = run_case(DS, req, llm)
        finally:
            helper.tearDown()
        first = out.verifier_errors[0]
        self.assertTrue(any("call estimate_test_cost" in e for e in first), first)
        self.assertIn(out.status, ("model_retry", "fallback"))
        if out.status == "model_retry":
            c = [x for x in json.loads(out.row["comparisons_json"]) if x.get("status") == "proposed"][0]
            self.assertIn("estimated_cost_usd", c)


@unittest.skipUnless((E2 / "traces" / "case_426.json").exists(), "run E2 not present")
class RunE2Replay(unittest.TestCase):
    def test_e2_case_426_row_is_now_rejected(self):
        ctx = CaseContext(DS, BY_ID["case_426"])
        trace = json.loads((E2 / "traces" / "case_426.json").read_text(encoding="utf-8"))
        for c in trace["ledger"]["calls"]:
            dispatch(ctx, c["tool"], c["args"] if isinstance(c["args"], (dict, str)) else {})
        with (E2 / "output.csv").open(encoding="utf-8", newline="") as fh:
            row = next(r for r in csv.DictReader(fh) if r["case_id"] == "case_426")
        errs = cost_errors(verify(row, ctx))
        self.assertTrue(any("current limit note prices a test: call estimate_test_cost" in e for e in errs), errs)


if __name__ == "__main__":
    unittest.main()

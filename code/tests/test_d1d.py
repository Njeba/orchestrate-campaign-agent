"""D1d residual fixes on the real dataset: requirement language for creative requirements and unsupported items,
automatic disclosure of unsupported items, deadline fields copied from the estimate, and internal references
rejected as evidence. Stub transports only; no network."""
import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from agent import segment_frames as sf  # noqa: E402
from agent.data import Dataset, load_requests  # noqa: E402
from agent.fallback import fallback_row  # noqa: E402
from agent.orchestrator import normalise_comparisons, run_case  # noqa: E402
from agent.prompts import CREATIVE_ITEM, EVIDENCE_ITEM  # noqa: E402
from agent.tools import CaseContext, dispatch  # noqa: E402
from agent.verifier import verify  # noqa: E402
from tests.test_llm_runner import Script, TmpDir, resp  # noqa: E402

DATASET = ROOT.parent / "dataset"
DS = Dataset(DATASET)
REQS = {r.case_id: r for r in load_requests(DATASET / "marketing_requests.csv")}
REQS.update({r.case_id: r for r in load_requests(DATASET / "sample_marketing_requests.csv")})
JBL = "media/jbl/soundgear-sisters-training-1022795287549995.mp4"


def ctx_for(cid, covered=True):
    c = CaseContext(DS, REQS[cid])
    c._seg_cache = {m: {"frames": {sf._key(t): {"description": "frame"} for t in ts}}
                    for m, ts in sf.needed_stamps(DS).items()} if covered else {}
    return c


def creative(cid, quote, allowed, scope=None):
    c = ctx_for(cid)
    ev = [allowed[0]] if allowed else [cid]
    dispatch(c, "inspect_creative", {"ad_id": ev[0]}) if allowed else None
    return dispatch(c, "set_constraints", {"constraints": [{
        "kind": "require_creative", "allowed_ad_ids": allowed, "scope_id": scope, "requirement": "x",
        "evidence_ids": ev, "quote": quote}]})


class CreativeRequirementLanguage(unittest.TestCase):
    def test_draft_question_and_proposed_test_are_rejected(self):
        q82 = next(s for s in REQS["case_82"].question.split(". ") if "draft creative question" in s)
        res = creative("case_82", q82, ["ad_135"])
        self.assertEqual(res["accepted"], [])
        self.assertIn("requirement", res["rejected"][0]["reason"])
        res = creative("case_01", "propose a single opening-shot test with a timestamp", ["ad_13"])
        self.assertEqual(res["accepted"], [])

    def test_conditional_test_rule_is_rejected(self):
        q = next(s for s in REQS["case_55"].question.split(". ") if "only if" in s)
        res = creative("case_55", q, ["ad_46"])
        self.assertEqual(res["accepted"], [])
        self.assertIn("conditional test rule", res["rejected"][0]["reason"])

    def test_real_requirement_is_accepted(self):
        res = creative("case_192", "The fit placement requires a side-on view that makes the position of the blue "
                                   "open-ear clip visible while the wearer is moving.", ["ad_201"], "scope_1161")
        self.assertEqual(len(res["accepted"]), 1, res["rejected"])


class Unsupported(TmpDir):
    def test_planner_instructions_are_rejected(self):
        c = ctx_for("case_636")
        q = REQS["case_636"].question
        first = next(s for s in q.split(". ") if s.strip().startswith("First book"))
        draft = next(s for s in q.split(". ") if s.strip().startswith("Draft"))
        res = dispatch(c, "set_constraints", {"constraints": [
            {"kind": "unsupported", "description": "book first", "quote": first},
            {"kind": "unsupported", "description": "draft a test", "quote": draft}]})
        self.assertEqual(res["accepted"], [], res)

    def test_accepted_unsupported_item_is_disclosed_automatically(self):
        q = ("The fit placement requires a side-on view that makes the position of the blue open-ear clip visible "
             "while the wearer is moving.")
        unsupported = {"constraints": [{"kind": "unsupported", "description": "Moving side-on clip view cannot be "
                                        "verified automatically", "quote": q}]}
        plan = {"creative_recommendations": [], "comparisons": [], "evidence_refs": [],
                "rationale": "Fund the trial winner within the placement cap."}
        items = [resp([("get_request", {"case_id": "case_192"}), ("get_scopes", {"case_id": "case_192"}),
                       ("get_brief", {"campaign_id": REQS["case_192"].campaign_id})]),
                 resp([("query_performance", {"scope_id": "scope_1161"}), ("query_performance", {"scope_id": "scope_1162"})]),
                 resp([("set_constraints", unsupported)]), resp([("run_allocator", {"case_id": "case_192"})]),
                 resp([("submit_plan", plan)])]
        llm, _ = self.client(Script(items))
        out = run_case(DS, REQS["case_192"], llm)
        self.assertEqual(len(out.trace["constraints"]["accepted"]), 1, out.trace["constraints"])
        self.assertEqual(out.status, "model", out.verifier_errors)
        self.assertIn("Not supported by the automated plan: Moving side-on clip view", out.row["rationale"])


class DeadlineFields(unittest.TestCase):
    PROPOSED = {"status": "proposed", "comparison_id": None, "arms": ["a", "b"], "varied": ["x"],
                "held_fixed": ["y"], "decision_rule": "switch if better", "fits_deadline": True}

    def test_no_deadline_in_the_estimate_is_recorded_and_never_asserted(self):
        c = ctx_for("case_636")
        dispatch(c, "estimate_test_cost", {})
        self.assertNotIn("fits_deadline", c.last_test_cost)
        out = normalise_comparisons(c, [dict(self.PROPOSED)])[0]
        self.assertNotIn("fits_deadline", out)
        self.assertEqual(out["deadline_check"], "no deadline provided")
        self.assertEqual((out["estimated_cost_usd"], out["fits_budget"]), (50.0, True))

    def test_deadline_verdict_is_copied_from_the_estimate(self):
        c = ctx_for("case_636")
        dispatch(c, "estimate_test_cost", {})
        c.last_test_cost = dict(c.last_test_cost, fits_deadline=False)
        out = normalise_comparisons(c, [dict(self.PROPOSED)])[0]
        self.assertIs(out["fits_deadline"], False)
        self.assertNotIn("deadline_check", out)

    def test_fallback_proposed_test_records_the_deadline_state(self):
        c = ctx_for("case_636")
        row = fallback_row(c, "test")
        cmp = [x for x in json.loads(row["comparisons_json"]) if x.get("status") == "proposed"]
        self.assertTrue(cmp)
        self.assertEqual(cmp[0].get("deadline_check"), "no deadline provided")
        self.assertEqual(verify(row, c), [])


class InternalReferences(unittest.TestCase):
    def test_verifier_rejects_calc_and_allocator_refs(self):
        c = ctx_for("case_01")
        row = fallback_row(c, "test")
        refs = json.loads(row["evidence_refs_json"])
        for bad in ("v12", "alloc1", "allocator_run_1", "calc3"):
            r2 = dict(row, evidence_refs_json=json.dumps(refs + [{"source_id": bad, "detail": "x"}]))
            errs = [str(e) for e in verify(r2, c)]
            self.assertTrue(any("internal calculation or allocator reference" in e for e in errs), (bad, errs))
        self.assertEqual(verify(row, c), [])

    def test_schema_says_source_records_only(self):
        for item in (EVIDENCE_ITEM, CREATIVE_ITEM):
            self.assertIn("never a calculate/ledger ref", item["properties"]["source_id"]["description"])


if __name__ == "__main__":
    unittest.main()

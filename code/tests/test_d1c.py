"""D1c fixes on the real dataset: recognised request-text constraints enforced at run time, the exact submit_plan
schema with shape-only normalisation, quote validation by constraint type, and funded-line citations.
Stub transports only; no network."""
import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from agent.data import Dataset, load_requests  # noqa: E402
from agent.fallback import fallback_row  # noqa: E402
from agent.orchestrator import run_case  # noqa: E402
from agent.prompts import COMPARISON_ITEM, SUBMIT_PLAN  # noqa: E402
from agent.request_constraints import parse, violations  # noqa: E402
from agent.tools import CaseContext, dispatch  # noqa: E402
from agent.verifier import verify  # noqa: E402
from tests.test_llm_runner import Script, TmpDir, resp  # noqa: E402

DATASET = ROOT.parent / "dataset"
DS = Dataset(DATASET)
REQS = {r.case_id: r for r in load_requests(DATASET / "marketing_requests.csv")}
REQS.update({r.case_id: r for r in load_requests(DATASET / "sample_marketing_requests.csv")})
KNOWN_VIOLATIONS = ["case_82", "case_207", "case_221", "case_332", "case_333", "case_375", "case_392",
                    "case_416", "case_523"]


def pairs(row):
    return {(a["ad_variant_id"], a["scope"]["scope_id"]): a["allocation_usd"] for a in json.loads(row["allocations_json"])}


def codes(errors):
    return [e.code for e in errors]


class RequestConstraintsAtRunTime(unittest.TestCase):
    def test_case_82_cap_is_seeded_shown_and_enforced_by_the_allocator(self):
        ctx = CaseContext(DS, REQS["case_82"])
        seeded = [c for c in ctx.constraints.accepted if c.data.get("origin") == "request_text"]
        self.assertEqual([(c.kind, c.data["max_usd"]) for c in seeded], [("shared_cap", 110.0)])
        req = dispatch(ctx, "get_request", {"case_id": "case_82"})
        self.assertEqual(req["recognised_request_constraints"]["enforced"][0]["max_usd"], 110.0)
        dispatch(ctx, "run_allocator", {"case_id": "case_82"})
        booked = {a.ad_id: float(a.amount) for a in ctx.last_alloc.allocations}
        self.assertEqual(booked, {"ad_135": 72.0, "ad_136": 38.0})
        self.assertAlmostEqual(ctx.last_alloc.unallocated, 15.0)

    def test_verifier_rejects_a_breach_even_if_no_constraint_was_extracted(self):
        ctx = CaseContext(DS, REQS["case_82"])
        ctx.constraints.accepted.clear()            # as if the cap had never been extracted
        row = fallback_row(ctx, "test")             # the allocator now books the full $125
        self.assertEqual(sum(pairs(row).values()), 125)
        errs = verify(row, ctx)
        self.assertIn("request_constraint", codes(errs))
        self.assertTrue(any("shared cap $110" in str(e) for e in errs))

    def test_all_nine_known_violations_are_fixed_in_the_fallback(self):
        for cid in KNOWN_VIOLATIONS:
            out = run_case(DS, REQS[cid], None)
            req = REQS[cid]
            self.assertEqual(out.status, "fallback", (cid, out.verifier_errors))
            self.assertEqual(violations(parse(req.question, req.as_of)[0], pairs(out.row)), [], cid)
            self.assertEqual(float(out.row["unallocated_budget_usd"]), 15.0, cid)

    def test_conditional_rules_and_reference_extracts_are_not_spending_limits(self):
        for cid in ("case_46", "case_55", "case_83"):
            ctx = CaseContext(DS, REQS[cid])
            self.assertFalse([c for c in ctx.constraints.accepted if c.data.get("origin")], cid)

    def test_at_most_one_is_seeded_as_one_placement(self):
        cid = next(c for c, r in REQS.items() if "Book at most one complete block" in r.question)
        ctx = CaseContext(DS, REQS[cid])
        self.assertEqual(ctx.constraints.max_placements(), 1)


class SubmitSchema(TmpDir):
    def test_schema_is_exact(self):
        props = COMPARISON_ITEM["properties"]
        for key in ("arms", "varied", "held_fixed"):
            self.assertEqual(props[key]["type"], "array")
            self.assertEqual(props[key]["items"], {"type": "string"})
        for key in ("estimated_cost_usd", "available_for_test_usd", "fits_budget", "fits_deadline"):
            self.assertIn(key, props)
        self.assertEqual(props["status"]["enum"], ["analyzed", "proposed"])
        self.assertFalse(COMPARISON_ITEM["additionalProperties"])
        items = SUBMIT_PLAN["function"]["parameters"]["properties"]["comparisons"]["items"]
        self.assertIs(items, COMPARISON_ITEM)

    def run_636(self, comparison, second=None, estimate=True):
        start = [resp([("get_request", {"case_id": "case_636"}), ("get_scopes", {"case_id": "case_636"}),
                       ("get_brief", {"campaign_id": REQS["case_636"].campaign_id})]),
                 resp([("query_performance", {"scope_id": s}) for s in sorted(CaseContext(DS, REQS["case_636"]).scopes)]),
                 resp([("run_allocator", {"case_id": "case_636"})])]
        if estimate:   # case_636 prices a test: the agent must call the estimate itself
            start.append(resp([("estimate_test_cost", {})]))
        plan = {"creative_recommendations": [], "comparisons": [comparison], "evidence_refs": [],
                "rationale": "Book the confirmed ad up to its limit and keep the rest for the priced test."}
        items = start + [resp([("submit_plan", plan)])]
        if second is not None:
            items.append(resp([("submit_plan", {**plan, "comparisons": [second]})]))
        llm, _ = self.client(Script(items))
        return run_case(DS, REQS["case_636"], llm)

    def test_valid_plan_with_string_fields_and_no_cost_fields_is_not_rejected(self):
        loose = {"status": "proposed", "comparison_id": None, "arms": ["current copy", "copy with one added sentence"],
                 "varied": "one added sentence", "held_fixed": "everything else",
                 "decision_rule": "Switch only if primary cost improves and the secondary limit holds."}
        out = self.run_636(loose)
        self.assertEqual(out.status, "model", out.verifier_errors)      # no retry spent on format
        # cost fields absent from the plan are copied from the agent's own estimate
        cmp = json.loads(out.row["comparisons_json"])[0]
        self.assertEqual(cmp["varied"], ["one added sentence"])
        self.assertEqual(cmp["held_fixed"], ["everything else"])
        self.assertEqual((cmp["estimated_cost_usd"], cmp["available_for_test_usd"], cmp["fits_budget"]), (50, 60, True))

    def test_substantive_error_still_uses_the_retry(self):
        bad = {"status": "analyzed", "comparison_id": "ab-test_99999", "arms": ["a", "b"], "varied": ["x"],
               "held_fixed": ["y"], "finding": "invented"}
        good = {"status": "proposed", "comparison_id": None, "arms": ["a", "b"], "varied": ["x"], "held_fixed": ["y"],
                "decision_rule": "Switch only if primary cost improves and the secondary limit holds."}
        out = self.run_636(bad, good)
        self.assertEqual(out.status, "model_retry")
        self.assertTrue(any("unretrieved comparison" in e for e in out.verifier_errors[0]))


class QuoteValidation(unittest.TestCase):
    def set(self, cid, cons):
        ctx = CaseContext(DS, REQS[cid])
        return dispatch(ctx, "set_constraints", {"constraints": cons})

    def test_case_192_unsupported_quotes_are_rejected(self):
        res = self.set("case_192", [
            {"kind": "secondary_limit_override", "limit_pct": 10.0, "quote": "Count an eligible Soundgear Clips "
             "order once it is paid, fulfilled, and kept through the return window."},
            {"kind": "exclude", "target_id": "scope_1162", "quote": "JBL has one California open-ear placement."},
            {"kind": "scope_cap", "scope_id": "scope_1161", "max_usd": 150.0,
             "quote": "JBL has one California open-ear placement."}])
        self.assertEqual(res["accepted"], [])
        reasons = " | ".join(r["reason"] for r in res["rejected"])
        self.assertIn("does not state the 10% limit", reasons)
        self.assertIn("does not identify the excluded target scope_1162", reasons)
        self.assertIn("does not state the cap amount $150", reasons)

    def test_supported_quotes_are_accepted(self):
        res = self.set("case_82", [
            {"kind": "shared_cap", "ad_ids": ["ad_135", "ad_136"], "max_usd": 110,
             "quote": "The shared cap published and effective on 2026-10-05 is $110."},
            {"kind": "ad_cap", "ad_id": "ad_135", "max_usd": 72, "quote": "Current signed spend clearance for this placement."}])
        self.assertEqual(len(res["accepted"]), 2, res["rejected"])
        self.assertEqual(len(self.set("case_192", [{"kind": "max_placements", "n": 1,
                                                     "quote": "JBL has one California open-ear placement."}])["accepted"]), 1)

    def test_limit_note_with_the_wrong_amount_is_rejected(self):
        res = self.set("case_82", [{"kind": "ad_cap", "ad_id": "ad_135", "max_usd": 60,
                                    "quote": "Current signed spend clearance for this placement."}])
        self.assertEqual(res["accepted"], [])


class FundedLineCitations(unittest.TestCase):
    def test_fallback_cites_delivery_and_secondary_report_for_every_funded_line(self):
        for cid in ("case_01", "case_82", "case_46"):
            ctx = CaseContext(DS, REQS[cid])
            row = fallback_row(ctx, "test")
            refs = {r["source_id"] for r in json.loads(row["evidence_refs_json"])}
            for (ad, scope) in pairs(row):
                dels = [d for d in ctx.deliveries.values() if d["ad_id"] == ad and d["scope_id"] == scope]
                sec = {x["report_id"] for d in dels for x in DS.secondary_by_delivery.get(d["delivery_id"], [])
                       if ctx.ledger.has_source(x["report_id"])}
                self.assertTrue({d["delivery_id"] for d in dels} & refs, (cid, ad))
                self.assertTrue(sec and sec <= refs, (cid, ad, sec - refs))
            self.assertEqual(verify(row, ctx), [], cid)

    def test_verifier_rejects_a_funded_line_without_its_secondary_report(self):
        ctx = CaseContext(DS, REQS["case_01"])
        row = fallback_row(ctx, "test")
        sec = {x["report_id"] for xs in DS.secondary_by_delivery.values() for x in xs}
        refs = [r for r in json.loads(row["evidence_refs_json"]) if r["source_id"] not in sec]
        errs = [str(e) for e in verify(dict(row, evidence_refs_json=json.dumps(refs)), ctx)]
        self.assertTrue(any("cites none of its secondary reports" in e for e in errs), errs)


if __name__ == "__main__":
    unittest.main()

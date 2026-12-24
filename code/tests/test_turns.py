"""Turn management (12 turns, forced submit_plan on the last turn, retry kept), history compaction that keeps
key results, and duplicate-call notes. Stub transports only; no network."""
import copy
import json
import shutil
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from agent.orchestrator import MAX_TURNS, PINNED_TOOLS, compact_history, run_case  # noqa: E402
from tests import test_llm_runner as base  # noqa: E402
from tests.test_llm_runner import Script, TmpDir, resp  # noqa: E402

FORCED = {"type": "function", "function": {"name": "submit_plan"}}


class Recorder(Script):
    def __init__(self, items):
        super().__init__(items)
        self.sent = []

    def __call__(self, **kw):
        self.sent.append(copy.deepcopy(kw))
        return super().__call__(**kw)


class Case(TmpDir):
    GOOD = base.Ladder.GOOD

    def setUp(self):
        super().setUp()
        fx = base.fx
        tables = {
            "case_scopes": [fx.scope("s1", cap=80)],
            "delivery_report": [fx.delivery("d1", "s1", "ad_a", 60), fx.delivery("d2", "s1", "ad_b", 60)],
            "outcome_reports": [fx.outcome("o1", "d1", 20), fx.outcome("o2", "d2", 10)],
            "secondary_reports": [fx.secondary("x1", "d1", 1, 20), fx.secondary("x2", "d2", 1, 10)],
        }
        root = fx.build(tables, [fx.request(question="Where should the budget go? Keep ad_a at or below $50.",
                                            budget=100)])
        self.addCleanup(shutil.rmtree, root, ignore_errors=True)
        self.ds = base.Dataset(root)
        self.req = base.load_requests(root / "requests.csv")[0]


class TurnManagement(Case):
    def test_default_is_twelve_turns(self):
        self.assertEqual(MAX_TURNS, 12)

    def test_last_turn_forces_submit_plan_and_plan_is_verified(self):
        # the model only retrieves; on turn 4 (last) submit_plan is forced and the stub submits a good plan
        items = [resp([("get_request", {"case_id": "case_t"})]),
                 resp([("query_performance", {"scope_id": "s1"})]),
                 resp([("get_scopes", {"case_id": "case_t"})]),
                 resp([("submit_plan", self.GOOD)])]
        rec = Recorder(items)
        llm, _ = self.client(rec)
        out = run_case(self.ds, self.req, llm, max_turns=4)
        self.assertEqual(out.status, "model", out.verifier_errors)
        self.assertEqual([k.get("tool_choice") for k in rec.sent], [None, None, None, FORCED])
        self.assertEqual(out.trace["forced_turns"], [4])
        self.assertIn("Final turn", rec.sent[3]["messages"][-1]["content"])
        self.assertEqual(out.verifier_errors, [[]])          # verified, not bypassed
        alloc = json.loads(out.row["allocations_json"])
        self.assertEqual([(a["ad_variant_id"], a["allocation_usd"]) for a in alloc], [("ad_a", 80)])

    def test_forced_plan_uses_accepted_constraints(self):
        cons = {"constraints": [{"kind": "ad_cap", "ad_id": "ad_a", "scope_id": "s1", "max_usd": 50,
                                 "quote": "Keep ad_a at or below $50."}]}
        items = [resp([("get_request", {"case_id": "case_t"})]), resp([("set_constraints", cons)]),
                 resp([("submit_plan", dict(self.GOOD, rationale="Fund ad_a up to the accepted $50 cap, then ad_b.",
                                            evidence_refs=[{"source_id": "o1", "detail": "ad_a outcomes"},
                                                           {"source_id": "o2", "detail": "ad_b outcomes"}]))])]
        rec = Recorder(items)
        llm, _ = self.client(rec)
        out = run_case(self.ds, self.req, llm, max_turns=3)
        self.assertEqual(len(out.trace["constraints"]["accepted"]), 1, out.trace["constraints"])
        self.assertEqual(out.status, "model", out.verifier_errors)
        alloc = json.loads(out.row["allocations_json"])   # allocator ran automatically with the constraint
        self.assertEqual(sorted((a["ad_variant_id"], a["allocation_usd"]) for a in alloc), [("ad_a", 50), ("ad_b", 30)])
        self.assertEqual(rec.sent[-1].get("tool_choice"), FORCED)

    def test_failed_forced_submission_gets_one_extra_forced_retry(self):
        bad = dict(self.GOOD, evidence_refs=[{"source_id": "outcome-report_404", "detail": "invented"}])
        items = [resp([("get_request", {"case_id": "case_t"})]), resp([("submit_plan", bad)]),
                 resp([("submit_plan", self.GOOD)])]
        rec = Recorder(items)
        llm, _ = self.client(rec)
        out = run_case(self.ds, self.req, llm, max_turns=2)
        self.assertEqual(out.status, "model_retry")
        self.assertEqual(len(rec.sent), 3)
        self.assertEqual([k.get("tool_choice") for k in rec.sent], [None, FORCED, FORCED])
        self.assertTrue(out.verifier_errors[0] and not out.verifier_errors[1])

    def test_still_failing_after_retry_falls_back_verified(self):
        bad = dict(self.GOOD, evidence_refs=[{"source_id": "outcome-report_404", "detail": "invented"}])
        items = [resp([("submit_plan", bad)]), resp([("submit_plan", bad)])]
        llm, _ = self.client(Recorder(items))
        out = run_case(self.ds, self.req, llm, max_turns=1)
        self.assertEqual(out.status, "fallback")
        self.assertIn("failed verification twice", out.failure)
        self.assertEqual(out.verifier_errors[-1], [])          # the fallback row itself was verified

    def test_model_ignoring_forced_choice_falls_back(self):
        items = [resp([("get_request", {"case_id": "case_t"})]) for _ in range(3)]
        llm, _ = self.client(Recorder(items))
        out = run_case(self.ds, self.req, llm, max_turns=3)
        self.assertEqual(out.status, "fallback")
        self.assertIn("within 3 turns", out.failure)


class Compaction(unittest.TestCase):
    @staticmethod
    def history(names):
        msgs = [{"role": "system", "content": "s"}]
        for i, n in enumerate(names):
            msgs.append({"role": "assistant", "content": None, "tool_calls": [
                {"id": f"c{i}", "type": "function", "function": {"name": n, "arguments": "{}"}}]})
            msgs.append({"role": "tool", "tool_call_id": f"c{i}",
                         "content": json.dumps({"source_ids": [f"id{i}"], "big": "x" * 4000})})
        return msgs

    def test_below_threshold_nothing_is_compacted(self):
        msgs = self.history(["get_request", "query_performance", "inspect_creative"])
        self.assertEqual(compact_history(msgs, keep_recent=0), 0)
        self.assertFalse(any(m.get("content", "").startswith('{"digest"') for m in msgs if m["role"] == "tool"))

    def test_pinned_results_survive_and_others_compact_oldest_first(self):
        names = ["get_request", "get_brief", "get_scopes", "get_ab_tests", "query_performance",
                 "inspect_creative", "get_video_segments", "query_performance"]
        msgs = self.history(names)
        n = compact_history(msgs, keep_recent=1, token_threshold=0)
        tools = {m["tool_call_id"]: m["content"] for m in msgs if m["role"] == "tool"}
        for i, name in enumerate(names):
            digested = tools[f"c{i}"].startswith('{"digest"')
            if name in PINNED_TOOLS or i == len(names) - 1:
                self.assertFalse(digested, name)
            else:
                self.assertTrue(digested, name)
        self.assertEqual(n, 3)
        self.assertIn("id4", tools["c4"])                     # digest keeps the source ids

    def test_compaction_stops_once_under_threshold(self):
        msgs = self.history(["query_performance"] * 6)
        from agent.llm import estimate_tokens
        threshold = estimate_tokens(msgs) - 500               # one digest is enough
        self.assertEqual(compact_history(msgs, keep_recent=0, token_threshold=threshold), 1)


class DuplicateCalls(Case):
    def test_identical_call_is_answered_with_a_pointer(self):
        items = [resp([("get_request", {"case_id": "case_t"})]), resp([("get_request", {"case_id": "case_t"})]),
                 resp([("submit_plan", self.GOOD)])]
        rec = Recorder(items)
        llm, _ = self.client(rec)
        out = run_case(self.ds, self.req, llm, max_turns=3)
        self.assertEqual(out.status, "model", out.verifier_errors)
        tool_msgs = [m for m in rec.sent[2]["messages"] if m.get("role") == "tool"]
        self.assertIn("identical call already answered", tool_msgs[1]["content"])
        self.assertIn('"question"', tool_msgs[0]["content"])   # the first full result is still there


if __name__ == "__main__":
    unittest.main()

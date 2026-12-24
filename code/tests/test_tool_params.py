"""Request parameters sent for tool calls (gpt-6-luna needs reasoning_effort="none" on chat completions).
Stub transports only; no network."""
import copy
import json
import shutil
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from agent.llm import TOOL_REASONING_EFFORT, LLMClient, SpendLedger, UsageLog  # noqa: E402
from agent.orchestrator import run_case  # noqa: E402
from agent.prompts import ALL_TOOLS  # noqa: E402
from tests import test_llm_runner as base  # noqa: E402
from tests.test_llm_runner import Script, TmpDir, resp  # noqa: E402


class Recorder(Script):
    """Script transport that also records every request's keyword arguments."""

    def __init__(self, items):
        super().__init__(items)
        self.sent: list[dict] = []

    def __call__(self, **kw):
        self.sent.append(copy.deepcopy(kw))  # snapshot: the orchestrator keeps appending to messages
        return super().__call__(**kw)


TOOL = {"type": "function", "function": {"name": "echo", "description": "Echo.", "parameters": {
    "type": "object", "properties": {"word": {"type": "string"}}, "required": ["word"], "additionalProperties": False}}}


class ToolParams(TmpDir):
    def make(self, model, transport):
        return LLMClient(model, UsageLog(self.tmp / "usage.jsonl"), SpendLedger(self.tmp / "spend.jsonl", hard_stop=1.0),
                         transport=transport, sleep=lambda s: None)

    def test_luna_tool_call_sends_reasoning_effort_none(self):
        rec = Recorder([resp([("echo", {"word": "ok"})], inp=128, out=16)])
        comp = self.make("gpt-6-luna", rec).complete([{"role": "user", "content": "x"}], [TOOL], "case_x")
        kw = rec.sent[0]
        self.assertEqual(kw["reasoning_effort"], "none")
        self.assertEqual(kw["model"], "gpt-6-luna")
        self.assertEqual(kw["tools"], [TOOL])
        self.assertTrue(kw["parallel_tool_calls"])
        self.assertIn("max_completion_tokens", kw)
        self.assertIn("prompt_cache_key", kw)
        # the tool call is parsed and returned, and the call is metered
        self.assertEqual(comp.tool_calls[0]["name"], "echo")
        self.assertEqual(json.loads(comp.tool_calls[0]["arguments"]), {"word": "ok"})
        self.assertEqual(comp.message["tool_calls"][0]["function"]["name"], "echo")
        usage = [json.loads(x) for x in (self.tmp / "usage.jsonl").read_text().splitlines()]
        self.assertEqual([u["status"] for u in usage], ["ok"])
        self.assertAlmostEqual(SpendLedger(self.tmp / "spend.jsonl").committed(), comp.cost_usd)

    def test_no_tools_means_no_tool_params(self):
        rec = Recorder([resp(content="hi")])
        self.make("gpt-6-luna", rec).complete([{"role": "user", "content": "x"}], [], "case_x")
        for k in ("tools", "parallel_tool_calls", "reasoning_effort"):
            self.assertNotIn(k, rec.sent[0])

    def test_unverified_model_gets_no_reasoning_effort(self):
        self.assertNotIn("gpt-6.2-sol", TOOL_REASONING_EFFORT)
        rec = Recorder([resp([("echo", {"word": "ok"})])])
        self.make("gpt-6.2-sol", rec).complete([{"role": "user", "content": "x"}], [TOOL], "case_x")
        self.assertNotIn("reasoning_effort", rec.sent[0])

    def test_request_defaults_and_explicit_override(self):
        rec = Recorder([resp([("echo", {"word": "ok"})]), resp(content="{}"), resp([("echo", {"word": "ok"})])])
        llm = self.make("gpt-6-luna", rec)
        llm.request([{"role": "user", "content": "x"}], "c", tools=[TOOL], tool_choice="required")
        llm.request([{"role": "user", "content": "x"}], "c", response_format={"type": "json_object"})
        llm.request([{"role": "user", "content": "x"}], "c", tools=[TOOL], reasoning_effort="low")
        self.assertEqual(rec.sent[0]["reasoning_effort"], "none")
        self.assertEqual(rec.sent[0]["tool_choice"], "required")
        self.assertNotIn("reasoning_effort", rec.sent[1])   # structured output without tools: model default
        self.assertEqual(rec.sent[2]["reasoning_effort"], "low")


class OrchestratorSendsLunaParams(TmpDir):
    GOOD = base.Ladder.GOOD            # same synthetic case as the failure-ladder tests

    def setUp(self):
        super().setUp()
        fx = base.fx
        tables = {
            "case_scopes": [fx.scope("s1", cap=80)],
            "delivery_report": [fx.delivery("d1", "s1", "ad_a", 60), fx.delivery("d2", "s1", "ad_b", 60)],
            "outcome_reports": [fx.outcome("o1", "d1", 20), fx.outcome("o2", "d2", 10)],
            "secondary_reports": [fx.secondary("x1", "d1", 1, 20), fx.secondary("x2", "d2", 1, 10)],
        }
        root = fx.build(tables, [fx.request(budget=100)])
        self.addCleanup(shutil.rmtree, root, ignore_errors=True)
        self.ds = base.Dataset(root)
        self.req = base.load_requests(root / "requests.csv")[0]

    def test_every_agent_turn_sends_reasoning_effort_none_and_tools_run(self):
        rec = Recorder([resp([("get_request", {"case_id": "case_t"}), ("query_performance", {"scope_id": "s1"})]),
                        resp([("run_allocator", {"case_id": "case_t"})]),
                        resp([("submit_plan", self.GOOD)])])
        llm, _ = self.client(rec)
        out = run_case(self.ds, self.req, llm)
        self.assertEqual(out.status, "model", out.verifier_errors)
        self.assertEqual(len(rec.sent), 3)
        for kw in rec.sent:
            self.assertEqual(kw["reasoning_effort"], "none")
            self.assertEqual(len(kw["tools"]), len(ALL_TOOLS))
        # tool results from turn 1 were fed back before turn 2
        tool_msgs = [m for m in rec.sent[1]["messages"] if m.get("role") == "tool"]
        self.assertEqual(len(tool_msgs), 2)
        alloc = json.loads(out.row["allocations_json"])
        self.assertEqual([(a["ad_variant_id"], a["allocation_usd"]) for a in alloc], [("ad_a", 80)])


if __name__ == "__main__":
    unittest.main()

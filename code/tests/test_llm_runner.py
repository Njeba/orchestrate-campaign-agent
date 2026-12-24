"""Cost meter, orchestrator failure ladder and runner resume, with stub transports (no network)."""
import json
import shutil
import sys
import tempfile
import threading
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from agent.data import Dataset, load_requests  # noqa: E402
from agent.llm import (BudgetExceeded, LLMClient, LLMFatal, SpendLedger, UsageLog, cost_usd,  # noqa: E402
                       hard_stop_usd, scrub)
from agent.orchestrator import compact_history, run_case  # noqa: E402
from agent.runner import RunConfig, load_row, run_batch  # noqa: E402
from tests import fixtures as fx  # noqa: E402


class RateLimitError(Exception):
    pass


class APITimeoutError(Exception):
    pass


class AuthenticationError(Exception):
    pass


def resp(tool_calls=(), content=None, inp=1000, cached=0, out=100):
    return {"choices": [{"message": {"content": content, "tool_calls": [
        {"id": f"c{i}", "function": {"name": n, "arguments": json.dumps(a)}} for i, (n, a) in enumerate(tool_calls)]}}],
        "usage": {"prompt_tokens": inp, "completion_tokens": out, "prompt_tokens_details": {"cached_tokens": cached}}}


class Script:
    """Transport returning queued responses (or raising queued exceptions)."""

    def __init__(self, items):
        self.items, self.calls = list(items), 0

    def __call__(self, **kw):
        self.calls += 1
        item = self.items.pop(0) if self.items else resp([("submit_plan", {})])
        if isinstance(item, Exception):
            raise item
        return item(kw) if callable(item) else item


class TmpDir(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp(prefix="llmtest_"))
        self.addCleanup(shutil.rmtree, self.tmp, ignore_errors=True)

    def client(self, transport, hard_stop=1.0, **kw):
        spend = SpendLedger(self.tmp / "spend.jsonl", hard_stop=hard_stop)
        return LLMClient("gpt-6-luna", UsageLog(self.tmp / "usage.jsonl"), spend, transport=transport,
                         sleep=lambda s: None, **kw), spend

    def usage(self):
        return [json.loads(x) for x in (self.tmp / "usage.jsonl").read_text().splitlines()]


class SpendMeter(TmpDir):
    def test_hard_stop_cannot_be_raised(self):
        self.assertLessEqual(hard_stop_usd(), 13.50)
        self.assertEqual(SpendLedger(self.tmp / "s.jsonl", hard_stop=99).hard_stop, 13.50)

    def test_reservations_prevent_parallel_overshoot(self):
        spend = SpendLedger(self.tmp / "s.jsonl", hard_stop=1.0)
        granted, refused = [], []

        def worker():
            for _ in range(10):
                try:
                    granted.append(spend.reserve(0.03, {}))
                except BudgetExceeded:
                    refused.append(1)

        threads = [threading.Thread(target=worker) for _ in range(8)]
        [t.start() for t in threads]
        [t.join() for t in threads]
        self.assertEqual(len(granted), 33)            # floor(1.0 / 0.03)
        self.assertLessEqual(spend.committed(), 1.0 + 1e-9)
        for rid in granted:                          # settle below the reservation: room frees up again
            spend.settle(rid, 0.01, {})
        self.assertAlmostEqual(spend.committed(), 0.33, places=6)

    def test_ledger_persists_across_instances(self):
        a = SpendLedger(self.tmp / "s.jsonl", hard_stop=1.0)
        a.settle(a.reserve(0.9, {}), 0.9, {})
        b = SpendLedger(self.tmp / "s.jsonl", hard_stop=1.0)
        with self.assertRaises(BudgetExceeded):
            b.reserve(0.2, {})

    def test_call_cost_settled_and_logged(self):
        llm, spend = self.client(Script([resp(inp=10_000, cached=6_000, out=1_000)]))
        comp = llm.complete([{"role": "user", "content": "x"}], [], "case_x")
        self.assertAlmostEqual(comp.cost_usd, cost_usd("gpt-6-luna", 10_000, 6_000, 1_000))
        self.assertAlmostEqual(spend.committed(), comp.cost_usd)
        self.assertEqual(self.usage()[0]["status"], "ok")

    def test_rate_limit_not_billed_but_logged(self):
        llm, spend = self.client(Script([RateLimitError("429"), RateLimitError("429"), resp()]))
        llm.complete([{"role": "user", "content": "x"}], [], "case_x")
        rows = self.usage()
        self.assertEqual([r["status"] for r in rows], ["rate_limited", "rate_limited", "ok"])
        self.assertEqual([r["billed"] for r in rows], [False, False, True])
        self.assertAlmostEqual(spend.committed(), rows[-1]["cost_usd"], places=6)

    def test_timeout_counted_conservatively(self):
        llm, spend = self.client(Script([APITimeoutError("t"), resp()]))
        llm.complete([{"role": "user", "content": "x"}], [], "case_x")
        rows = self.usage()
        self.assertTrue(rows[0]["billed"] and rows[0]["estimated"])
        self.assertGreater(spend.committed(), rows[1]["cost_usd"])

    def test_fatal_error_stops_and_key_is_scrubbed(self):
        llm, _ = self.client(Script([AuthenticationError("bad key sk-abcdefghijklmnop1234")]))
        with self.assertRaises(LLMFatal) as cm:
            llm.complete([{"role": "user", "content": "x"}], [], "case_x")
        self.assertNotIn("abcdefghijklmnop", str(cm.exception))
        self.assertNotIn("abcdefghijklmnop", (self.tmp / "usage.jsonl").read_text())
        self.assertEqual(scrub("sk-proj-ABCDEFGH12345678"), "sk-***")

    def test_budget_exceeded_before_any_call(self):
        transport = Script([resp()])
        llm, _ = self.client(transport, hard_stop=0.000001)
        with self.assertRaises(BudgetExceeded):
            llm.complete([{"role": "user", "content": "x"}], [], "case_x")
        self.assertEqual(transport.calls, 0)

    def test_unknown_model_refused(self):
        with self.assertRaises(LLMFatal):
            LLMClient("gpt-unknown", UsageLog(self.tmp / "u.jsonl"), SpendLedger(self.tmp / "s.jsonl"))


class Ladder(TmpDir):
    def setUp(self):
        super().setUp()
        tables = {
            "case_scopes": [fx.scope("s1", cap=80)],
            "delivery_report": [fx.delivery("d1", "s1", "ad_a", 60), fx.delivery("d2", "s1", "ad_b", 60)],
            "outcome_reports": [fx.outcome("o1", "d1", 20), fx.outcome("o2", "d2", 10)],
            "secondary_reports": [fx.secondary("x1", "d1", 1, 20), fx.secondary("x2", "d2", 1, 10)],
        }
        root = fx.build(tables, [fx.request(budget=100)])
        self.addCleanup(shutil.rmtree, root, ignore_errors=True)
        self.ds = Dataset(root)
        self.req = load_requests(root / "requests.csv")[0]

    GOOD = {"creative_recommendations": [], "comparisons": [],
            "evidence_refs": [{"source_id": "o1", "detail": "20 qualifying outcomes"}],
            "rationale": "Fund ad_a in s1 with $80; $20 stays unallocated because the scope cap binds."}

    def test_model_answer_with_allocation_lock(self):
        script = Script([resp([("get_request", {"case_id": "case_t"}), ("query_performance", {"scope_id": "s1"})]),
                         resp([("run_allocator", {"case_id": "case_t"})]),
                         resp([("submit_plan", self.GOOD)])])
        llm, _ = self.client(script)
        out = run_case(self.ds, self.req, llm)
        self.assertEqual(out.status, "model", out.verifier_errors)
        alloc = json.loads(out.row["allocations_json"])
        self.assertEqual([(a["ad_variant_id"], a["allocation_usd"]) for a in alloc], [("ad_a", 80)])

    def test_retry_then_success(self):
        bad = dict(self.GOOD, evidence_refs=[{"source_id": "outcome-report_404", "detail": "invented"}])
        script = Script([resp([("query_performance", {"scope_id": "s1"})]),
                         resp([("submit_plan", bad)]),
                         resp([("submit_plan", self.GOOD)])])
        llm, _ = self.client(script)
        out = run_case(self.ds, self.req, llm)
        self.assertEqual(out.status, "model_retry")
        self.assertTrue(out.verifier_errors[0] and not out.verifier_errors[1])
        retry_msg = [m for m in out.trace["messages"] if m.get("role") == "tool" and "verifier rejected" in m["content"]]
        self.assertEqual(len(retry_msg), 1)

    def test_two_failures_fall_back(self):
        bad = dict(self.GOOD, rationale="")
        llm, _ = self.client(Script([resp([("submit_plan", bad)]), resp([("submit_plan", bad)])]))
        out = run_case(self.ds, self.req, llm)
        self.assertEqual(out.status, "fallback")
        self.assertIn("failed verification twice", out.failure)
        self.assertEqual(json.loads(out.row["allocations_json"])[0]["allocation_usd"], 80)

    def test_turn_cap_falls_back(self):
        loop = [resp([("get_request", {"case_id": "case_t"})]) for _ in range(3)]
        llm, _ = self.client(Script(loop))
        out = run_case(self.ds, self.req, llm, max_turns=3)
        self.assertEqual(out.status, "fallback")
        self.assertIn("within 3 turns", out.failure)

    def test_internal_crash_is_flagged_and_falls_back(self):
        from agent import orchestrator  # make our own code crash inside the model loop
        real = orchestrator.dispatch
        orchestrator.dispatch = lambda *a, **k: 1 / 0
        try:
            llm, _ = self.client(Script([resp([("get_request", {"case_id": "case_t"})])]))
            out = run_case(self.ds, self.req, llm)
        finally:
            orchestrator.dispatch = real
        self.assertTrue(out.crashed)
        self.assertEqual(out.status, "fallback")

    def test_fallback_failure_abstains(self):
        from agent import orchestrator
        real = orchestrator.fallback_row
        orchestrator.fallback_row = lambda ctx, reason: (_ for _ in ()).throw(RuntimeError("fallback bug"))
        try:
            out = run_case(self.ds, self.req, None)
        finally:
            orchestrator.fallback_row = real
        self.assertEqual(out.status, "abstain")
        self.assertTrue(out.row["rationale"].startswith("ABSTAIN"))
        self.assertEqual(float(out.row["unallocated_budget_usd"]), 100.0)

    def test_budget_stop_propagates(self):
        llm, _ = self.client(Script([resp()]), hard_stop=0.0000001)
        with self.assertRaises(BudgetExceeded):
            run_case(self.ds, self.req, llm)

    def test_compaction_keeps_recent_results(self):
        msgs = [{"role": "tool", "content": json.dumps({"source_ids": [f"s{i}"], "big": "x" * 100})} for i in range(5)]
        compact_history(msgs, keep_recent=2, token_threshold=0)
        self.assertTrue(all(m["content"].startswith('{"digest"') for m in msgs[:3]))
        self.assertIn("big", msgs[4]["content"])


class Runner(TmpDir):
    def setUp(self):
        super().setUp()
        tables = {"case_scopes": [fx.scope("s1", cap=80), fx.scope("s2", cap=50, case_id="case_u")],
                  "delivery_report": [fx.delivery("d1", "s1", "ad_a", 60), fx.delivery("d2", "s2", "ad_b", 50)],
                  "outcome_reports": [fx.outcome("o1", "d1", 20), fx.outcome("o2", "d2", 10)],
                  "secondary_reports": [fx.secondary("x1", "d1", 1, 20), fx.secondary("x2", "d2", 1, 10)]}
        root = fx.build(tables, [fx.request(), fx.request(case_id="case_u")])
        self.addCleanup(shutil.rmtree, root, ignore_errors=True)
        self.ds = Dataset(root)
        self.reqs = load_requests(root / "requests.csv")

    def test_parallel_run_resume_and_output(self):
        run_dir = self.tmp / "run"
        out_csv = self.tmp / "output.csv"
        cfg = RunConfig(run_dir=run_dir, model=None, workers=2, output_csv=out_csv)
        s1 = run_batch(self.ds, self.reqs[:1], RunConfig(run_dir=run_dir, model=None, workers=2), None)
        self.assertEqual(s1.done, 1)
        # corrupt partial file for case_u must be ignored and rerun
        (run_dir / "rows" / "case_u.json").write_text('{"row": {"case_id"', encoding="utf-8")
        s2 = run_batch(self.ds, self.reqs, cfg, None)
        self.assertEqual((s2.skipped_resume, s2.done), (1, 1))
        self.assertEqual(s2.output_written, out_csv)
        import csv
        with out_csv.open(encoding="utf-8", newline="") as fh:
            rows = list(csv.DictReader(fh))
        self.assertEqual([r["case_id"] for r in rows], ["case_t", "case_u"])  # request order, no duplicates
        self.assertIsNotNone(load_row(run_dir / "rows" / "case_u.json", "case_u"))
        self.assertTrue((run_dir / "traces" / "case_u.json").exists())

    def test_no_output_when_cases_missing(self):
        cfg = RunConfig(run_dir=self.tmp / "run2", model=None, workers=1, output_csv=self.tmp / "o.csv")
        from agent import runner
        real = runner.run_case

        def flaky(ds, req, llm, turns):
            if req.case_id == "case_u":
                raise BudgetExceeded("stop")
            return real(ds, req, llm, turns)
        runner.run_case = flaky
        try:
            s = run_batch(self.ds, self.reqs, cfg, None)
        finally:
            runner.run_case = real
        self.assertIn("hard stop", s.stopped)
        self.assertEqual(s.missing, ["case_u"])
        self.assertIsNone(s.output_written)
        self.assertFalse((self.tmp / "o.csv").exists())


if __name__ == "__main__":
    unittest.main()

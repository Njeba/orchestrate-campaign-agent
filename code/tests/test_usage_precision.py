"""Aggregate cost precision: totals come from token counts x verified prices (unrounded), never from summing
the 6-decimal per-record cost_usd field. Projections stay separate from recorded spend."""
import json
import shutil
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from agent.config import REPO_ROOT  # noqa: E402
from agent.llm import PRICES, SpendLedger, cost_usd  # noqa: E402
from evaluation.usage import record_cost, render, spend_ledger_total, summarise  # noqa: E402


def rec(inp, cached, out, model="gpt-6-luna", billed=True, **kw):
    exact = cost_usd(model, inp, cached, out) if model in PRICES else 0.0
    return {"model": model, "case_id": "c", "status": "ok", "billed": billed, "input_tokens": inp,
            "cached_tokens": cached, "output_tokens": out, "cost_usd": round(exact, 6), **kw}


class Precision(unittest.TestCase):
    def test_total_is_unrounded_sum_not_sum_of_rounded(self):
        # 1 input token at $0.10/M = $0.0000001 per call: each record rounds to 0.0 at 6 dp
        recs = [rec(1, 0, 0) for _ in range(1000)]
        self.assertEqual(sum(r["cost_usd"] for r in recs), 0.0)
        self.assertAlmostEqual(summarise(recs)["gpt-6-luna"].cost_usd, 1000 * 0.1 / 1e6, places=12)

    def test_matches_ledger_formula_exactly(self):
        recs = [rec(632, 0, 385), rec(1453, 200, 537), rec(128, 0, 16)]
        exact = sum(cost_usd("gpt-6-luna", r["input_tokens"], r["cached_tokens"], r["output_tokens"]) for r in recs)
        self.assertAlmostEqual(summarise(recs)["gpt-6-luna"].cost_usd, exact, places=15)  # float order only

    def test_unbilled_records_cost_nothing_and_estimated_failures_count(self):
        self.assertEqual(record_cost(rec(5000, 0, 0, billed=False)), 0.0)
        failed = rec(500, 0, 0, status="error", estimated=True)
        self.assertAlmostEqual(record_cost(failed), 500 * 0.10 / 1e6, places=12)

    def test_unknown_model_falls_back_to_recorded_value(self):
        r = rec(100, 0, 100, model="some-other-model")
        r["cost_usd"] = 0.123
        self.assertEqual(record_cost(r), 0.123)

    def test_sol_prices_used_for_sol_records(self):
        r = rec(1_000_000, 500_000, 100_000, model="gpt-6.2-sol")
        self.assertAlmostEqual(record_cost(r), 0.5 * 2.00 + 0.5 * 0.10 + 0.1 * 10.00, places=9)

    def test_real_precompute_usage_equals_ledger(self):
        """The step C records: rounded-sum drift is gone; recomputed total equals the settled ledger."""
        usage = REPO_ROOT / "runs" / "precompute" / "usage.jsonl"
        ledger = REPO_ROOT / "runs" / "spend_ledger.jsonl"
        if not usage.exists() or not ledger.exists():
            self.skipTest("no step C records")
        recs = [json.loads(x) for x in usage.read_text(encoding="utf-8").splitlines() if x.strip()]
        total = sum(m.cost_usd for m in summarise(recs).values())
        precompute_settled = sum(json.loads(x)["usd"] for x in ledger.read_text(encoding="utf-8").splitlines()
                                 if json.loads(x)["kind"] == "settle"
                                 and str(json.loads(x).get("case_id", "")).startswith("precompute:"))
        self.assertAlmostEqual(total, precompute_settled, places=12)
        self.assertNotAlmostEqual(sum(r["cost_usd"] for r in recs), total, places=7)  # the old drift

    def test_render_keeps_recorded_and_projected_apart(self):
        tmp = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, tmp, ignore_errors=True)
        run = tmp / "runs" / "final"
        run.mkdir(parents=True)
        recs = [rec(1, 0, 0) for _ in range(1000)]
        (run / "usage.jsonl").write_text("\n".join(json.dumps(r) for r in recs) + "\n", encoding="utf-8")
        led = SpendLedger(tmp / "runs" / "spend_ledger.jsonl", hard_stop=1.0)
        for r in recs:
            led.settle(led.reserve(0.001, {}), cost_usd("gpt-6-luna", 1, 0, 0), {})
        text = render(run, 10, tmp / "runs")
        recorded, rest = text.split("## Projections (not actual spend)")
        self.assertIn("USD 0.000100 in total", recorded)
        self.assertNotIn("Projected", recorded)
        self.assertIn("(authoritative, unrounded): USD 0.000100", rest)
        self.assertAlmostEqual(spend_ledger_total(tmp / "runs" / "spend_ledger.jsonl"), 0.0001, places=12)


if __name__ == "__main__":
    unittest.main()

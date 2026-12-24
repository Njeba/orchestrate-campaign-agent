"""Evaluator checks: each must pass a correct row and catch a specific defect (no model)."""
import csv
import json
import shutil
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from agent.config import DATASET_DIR  # noqa: E402
from agent.data import Dataset, load_requests  # noqa: E402
from agent.orchestrator import run_case  # noqa: E402
from evaluation.checks import Evaluator, cents  # noqa: E402
from evaluation.main import render_evaluation  # noqa: E402
from evaluation.usage import render as render_usage, summarise  # noqa: E402
from tests import fixtures as fx  # noqa: E402

HAVE_DATA = (DATASET_DIR / "sample_output.csv").exists()


def edit(row, col, fn):
    new = dict(row)
    new[col] = json.dumps(fn(json.loads(row[col])), separators=(",", ":"))
    return new


def failed(verdict):
    return {c.name for c in verdict.all_checks() if c.failed}


class Synthetic(unittest.TestCase):
    def setUp(self):
        tables = {
            "case_scopes": [fx.scope("s1", cap=80), fx.scope("s2", cap=60), fx.scope("s3", eligible=0),
                            fx.scope("sx", cap=50, case_id="case_other")],
            "delivery_report": [fx.delivery("d1", "s1", "ad_a", 60), fx.delivery("d2", "s2", "ad_b", 41),
                                fx.delivery("d3", "s2", "ad_c", 40), fx.delivery("d4", "s3", "ad_a", 10),
                                fx.delivery("dx", "sx", "ad_x", 10)],
            "outcome_reports": [fx.outcome("o1", "d1", 20), fx.outcome("o2", "d2", 8),
                                fx.outcome("o3", "d3", 10), fx.outcome("o4", "d4", 50),
                                fx.outcome("olate", "d1", 25, reported_on="2026-01-20"),
                                fx.outcome("ox", "dx", 5)],
            "secondary_reports": [fx.secondary("x1", "d1", 1, 20), fx.secondary("x2", "d2", 0, 8),
                                  fx.secondary("x3", "d3", 9, 10), fx.secondary("x4", "d4", 0, 50)],
        }
        root = fx.build(tables, [fx.request(budget=200)])
        self.addCleanup(shutil.rmtree, root, ignore_errors=True)
        self.ds = Dataset(root)
        self.req = load_requests(root / "requests.csv")[0]
        self.ev = Evaluator(self.ds)
        out = run_case(self.ds, self.req, None)
        self.row, self.trace = out.row, out.trace

    def judge(self, row=None, trace="same", status="fallback"):
        return self.ev.evaluate(self.req, self.row if row is None else row,
                                self.trace if trace == "same" else trace, status)

    def test_correct_row_passes(self):
        v = self.judge()
        self.assertEqual(v.verdict, "PASS", [(c.name, c.reason) for c in v.all_checks() if c.failed])
        self.assertIn("get_scopes", v.steps)
        # ad_b: $41 / 8 = 5.125 -> the contract's rounding gives 5.12
        m = {x["ad_variant_id"]: x for x in json.loads(self.row["decision_metrics_json"])}
        self.assertEqual(m["ad_b"]["primary"]["value"], 5.12)

    def test_half_up_rounding_is_caught(self):
        bad = edit(self.row, "decision_metrics_json", lambda ms: [
            dict(m, primary=dict(m["primary"], value=5.13)) if m["ad_variant_id"] == "ad_b" else m for m in ms])
        self.assertIn("metrics_recomputed", failed(self.judge(bad)))

    def test_wrong_status_and_spend_caught(self):
        bad = edit(self.row, "decision_metrics_json", lambda ms: [dict(ms[0], spend_usd=61)] + ms[1:])
        self.assertIn("metrics_recomputed", failed(self.judge(bad)))
        bad = edit(self.row, "decision_metrics_json", lambda ms: [
            dict(m, secondary=dict(m["secondary"], meets_limit=True)) if m["ad_variant_id"] == "ad_c" else m for m in ms])
        self.assertIn("metrics_recomputed", failed(self.judge(bad)))

    def test_budget_and_eligibility(self):
        bad = dict(self.row, unallocated_budget_usd="1")
        self.assertIn("budget", failed(self.judge(bad)))
        bad = edit(self.row, "allocations_json", lambda a: a + [
            {"ad_variant_id": "ad_a", "scope": {"scope_id": "s3"}, "allocation_usd": 5}])
        bad = dict(bad, unallocated_budget_usd=str(float(self.row["unallocated_budget_usd"]) - 5))
        self.assertTrue({"eligibility", "objective"} <= failed(self.judge(bad)))

    def test_caps_and_secondary_limit(self):
        allocs = json.loads(self.row["allocations_json"])
        un = float(self.row["unallocated_budget_usd"])
        over = [dict(a, allocation_usd=a["allocation_usd"] + 10) if a["scope"]["scope_id"] == "s1" else a for a in allocs]
        bad = dict(edit(self.row, "allocations_json", lambda _: over), unallocated_budget_usd=str(un - 10))
        self.assertIn("caps_and_limits", failed(self.judge(bad)))
        add = allocs + [{"ad_variant_id": "ad_c", "scope": {"scope_id": "s2"}, "allocation_usd": 1}]
        bad = dict(edit(self.row, "allocations_json", lambda _: add), unallocated_budget_usd=str(un - 1))
        self.assertIn("secondary_limit", failed(self.judge(bad)))   # 9/10 rejection rate fails the limit

    def test_evidence_scope_and_cutoff(self):
        bad = edit(self.row, "evidence_refs_json", lambda r: r + [{"source_id": "olate", "detail": "x"}])
        self.assertIn("refs_before_cutoff", failed(self.judge(bad)))
        bad = edit(self.row, "evidence_refs_json", lambda r: r + [{"source_id": "ox", "detail": "x"}])
        self.assertIn("refs_in_case", failed(self.judge(bad)))
        bad = edit(self.row, "evidence_refs_json", lambda r: r + [{"source_id": "outcome-report_9999", "detail": "x"}])
        self.assertIn("refs_exist", failed(self.judge(bad)))
        bad = edit(self.row, "evidence_refs_json", lambda r: [x for x in r if x["source_id"] not in ("o1", "x1", "d1")])
        self.assertIn("funded_lines_cited", failed(self.judge(bad)))

    def test_retrieval_reviewed_from_trace(self):
        self.assertIn("trace_present", failed(self.judge(trace=None)))
        t = json.loads(json.dumps(self.trace))
        t["ledger"]["sources"] = [s for s in t["ledger"]["sources"] if s not in ("campaign_t", "s2")]
        t["ledger"]["sources"] = [s for s in t["ledger"]["sources"] if "brief" not in s]
        v = self.judge(trace=t)
        self.assertTrue({"brief_retrieved", "eligible_scopes_reviewed"} <= failed(v))
        t["ledger"]["sources"].append("olate")
        self.assertIn("retrieval_before_cutoff", failed(self.judge(trace=t)))

    def test_objective_departure_needs_a_constraint(self):
        allocs = [a for a in json.loads(self.row["allocations_json"]) if a["ad_variant_id"] != "ad_a"]
        total = sum(a["allocation_usd"] for a in allocs)
        bad = dict(edit(self.row, "allocations_json", lambda _: allocs), unallocated_budget_usd=str(200 - total))
        self.assertIn("objective", failed(self.judge(bad)))
        t = json.loads(json.dumps(self.trace))
        t["constraints"]["accepted"] = [{"id": "c1", "kind": "exclude", "target_id": "ad_a", "quote": "q"}]
        v = self.judge(bad, trace=t)
        self.assertNotIn("objective", failed(v))
        self.assertNotIn("constraints", failed(v))
        t["constraints"]["accepted"] = [{"id": "c1", "kind": "exclude", "target_id": "ad_b", "quote": "q"}]
        self.assertIn("constraints", failed(self.judge(bad, trace=t)))

    def test_creative_claims_need_evidence(self):
        rec = [{"ad_variant_id": "ad_a", "element": "opening at 00:02", "proposed_change": "show the store first"}]
        bad = edit(self.row, "creative_recommendations_json", lambda _: rec)
        self.assertIn("creative_claims_supported", failed(self.judge(bad)))
        t = json.loads(json.dumps(self.trace))
        t["ledger"]["calls"].append({"tool": "inspect_creative", "args": {"ad_id": "ad_a"}, "ok": True, "summary": ""})
        self.assertNotIn("creative_claims_supported", failed(self.judge(bad, trace=t)))

    def test_analyzed_comparison_must_belong(self):
        bad = edit(self.row, "comparisons_json", lambda c: c + [
            {"status": "analyzed", "comparison_id": "ab-test_nope", "arms": [], "varied": [], "held_fixed": [],
             "finding": "x"}])
        self.assertIn("comparisons_valid", failed(self.judge(bad)))

    def test_abstain_and_missing(self):
        from agent.fallback import abstain_row
        from agent.tools import CaseContext
        row = abstain_row(CaseContext(self.ds, self.req), "model and fallback failed")
        v = self.judge(row, trace=None, status="abstain")
        self.assertEqual(v.verdict, "ABSTAIN")
        bad = dict(row, unallocated_budget_usd="10")
        self.assertEqual(self.judge(bad, trace=None, status="abstain").verdict, "FAIL")
        self.assertEqual(self.ev.evaluate(self.req, None, None, "unknown").verdict, "MISSING")

    def test_zero_outcomes_is_unavailable_cost(self):
        tables = {"case_scopes": [fx.scope("s1", cap=80)],
                  "delivery_report": [fx.delivery("d1", "s1", "ad_a", 60)],
                  "outcome_reports": [fx.outcome("o1", "d1", 0)],
                  "secondary_reports": [fx.secondary("x1", "d1", 0, 10)]}
        root = fx.build(tables, [fx.request()])
        self.addCleanup(shutil.rmtree, root, ignore_errors=True)
        ds = Dataset(root)
        req = load_requests(root / "requests.csv")[0]
        out = run_case(ds, req, None)
        v = Evaluator(ds).evaluate(req, out.row, out.trace, out.status)
        self.assertEqual(v.verdict, "PASS", failed(v))
        m = json.loads(out.row["decision_metrics_json"])[0]
        self.assertEqual(m["primary"]["status"], "unavailable")

    def test_report_renders(self):
        text = render_evaluation([self.judge(), self.ev.evaluate(self.req, None, None, "unknown")], "run_x", None)
        self.assertIn("### case_t: PASS", text)
        self.assertIn("| MISSING | 1 |", text)
        self.assertIn("Not run", text)

    def test_cents_rounding(self):
        self.assertEqual((cents(5.125), cents(3.335), cents(2.675)), (5.12, 3.34, 2.68))


class Usage(unittest.TestCase):
    def test_summarise_and_render(self):
        recs = [{"model": "gpt-6-luna", "case_id": "c1", "status": "ok", "billed": True, "input_tokens": 1000,
                 "cached_tokens": 600, "output_tokens": 100, "cost_usd": 0.0001},
                {"model": "gpt-6-luna", "case_id": "c1", "status": "rate_limited", "billed": False,
                 "input_tokens": 0, "output_tokens": 0, "cost_usd": 0.0},
                {"model": "gpt-6-luna", "case_id": "c2", "status": "error", "billed": True, "estimated": True,
                 "input_tokens": 500, "output_tokens": 0, "cost_usd": 0.00005}]
        s = summarise(recs)["gpt-6-luna"]
        self.assertEqual((s.attempts, s.ok_calls, s.rate_limited, s.errors, s.estimated_billed), (3, 1, 1, 1, 1))
        self.assertEqual((s.input_tokens, s.output_tokens, s.total_tokens), (1500, 100, 1600))
        tmp = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, tmp, ignore_errors=True)
        run = tmp / "runs" / "final"
        run.mkdir(parents=True)
        (run / "usage.jsonl").write_text("\n".join(json.dumps(r) for r in recs) + "\n{torn", encoding="utf-8")
        pilot = tmp / "runs" / "pilot"
        pilot.mkdir()
        (pilot / "usage.jsonl").write_text(json.dumps(recs[0]) + "\n", encoding="utf-8")
        text = render_usage(run, 2, tmp / "runs")
        self.assertIn("| OpenAI | gpt-6-luna | 3 | 1 | 1 | 1 | 1,500 | 600 | 100 | 1,600 |", text)
        self.assertIn("average per request: 800", text)
        self.assertIn("| pilot |", text)
        self.assertIn("No spend ledger", text)
        empty = tmp / "runs" / "nollm"
        empty.mkdir()
        none = render_usage(empty, 500, tmp / "runs")
        self.assertIn("No model calls were recorded", none)
        self.assertIn("Cost computed from recorded usage: USD 0.00", none)
        recorded = none.split("## Recorded usage and cost")[1].split("##")[0]
        self.assertNotIn("estimated", recorded.lower().replace("no expenditure is estimated", ""))
        self.assertIn("## Projections (not actual spend)", none)


@unittest.skipUnless(HAVE_DATA, "kickoff dataset not available")
class SampleMatch(unittest.TestCase):
    def test_fallback_rows_match_all_37_samples(self):
        ds = Dataset(DATASET_DIR)
        ev = Evaluator(ds)
        with (DATASET_DIR / "sample_output.csv").open(encoding="utf-8", newline="") as fh:
            expected = {r["case_id"]: r for r in csv.DictReader(fh)}
        reqs = load_requests(DATASET_DIR / "sample_marketing_requests.csv")
        verdicts = []
        for req in reqs:
            out = run_case(ds, req, None)
            verdicts.append(ev.evaluate(req, out.row, out.trace, out.status, expected=expected[req.case_id]))
        self.assertEqual(len(verdicts), 37)
        self.assertEqual([v.case_id for v in verdicts if v.verdict != "PASS"], [])
        self.assertTrue(all(v.sample["allocations"] and v.sample["unallocated"] for v in verdicts))
        self.assertEqual(sum(v.sample["metrics_ok"] for v in verdicts), sum(v.sample["metrics_total"] for v in verdicts))


if __name__ == "__main__":
    unittest.main()

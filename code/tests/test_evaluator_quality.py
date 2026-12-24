"""Evaluator: input defects, ledger-backed reasoning, completeness/quality, baseline comparison, judge hook,
and processing of model-generated runs (stub transport, no network)."""
import csv
import json
import shutil
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from agent.analysis import OUTPUT_COLUMNS  # noqa: E402
from agent.config import DATASET_DIR  # noqa: E402
from agent.data import Dataset, load_requests  # noqa: E402
from agent.llm import LLMClient, SpendLedger, UsageLog  # noqa: E402
from agent.orchestrator import run_case  # noqa: E402
from agent.runner import RunConfig, run_batch  # noqa: E402
from evaluation import quality  # noqa: E402
from evaluation.checks import Evaluator  # noqa: E402
from evaluation.judge import DisabledJudge, JudgeItem, LLMJudge, build_items, parse_result  # noqa: E402
from evaluation.main import compare, evaluate_run, load_baseline, load_run, read_output, render_evaluation  # noqa: E402
from evaluation.usage import render as render_usage  # noqa: E402
from tests import fixtures as fx  # noqa: E402
from tests.test_llm_runner import Script, resp  # noqa: E402

HAVE_DATA = (DATASET_DIR / "sample_output.csv").exists()
QUESTION = "Book the best placement, then propose a single opening test for the next flight."


def edit(row, col, fn):
    new = dict(row)
    new[col] = json.dumps(fn(json.loads(row[col])), separators=(",", ":"))
    return new


def failed(v):
    return {c.name for c in v.all_checks() if c.failed}


TABLES = {
    "case_scopes": [fx.scope("s1", cap=80), fx.scope("s2", cap=60)],
    "delivery_report": [fx.delivery("d1", "s1", "ad_a", 60), fx.delivery("d2", "s2", "ad_b", 40)],
    "outcome_reports": [fx.outcome("o1", "d1", 20), fx.outcome("o2", "d2", 10)],
    "secondary_reports": [fx.secondary("x1", "d1", 1, 20), fx.secondary("x2", "d2", 0, 10)],
}
TEST = {"status": "proposed", "comparison_id": None, "arms": ["current opening", "store-first opening"],
        "varied": ["opening shot"], "held_fixed": ["audience", "placement", "spend per arm"],
        "decision_rule": "Switch if cost per outcome falls and the rejection rate stays within the limit."}
CREATIVE = {"ad_variant_id": "ad_a", "element": "opening shot", "proposed_change": "show the store first",
            "source_id": "ad_a"}


class Base(unittest.TestCase):
    def setUp(self):
        root = fx.build(TABLES, [fx.request(question=QUESTION, budget=200)])
        self.addCleanup(shutil.rmtree, root, ignore_errors=True)
        self.tmp = Path(tempfile.mkdtemp(prefix="evq_"))
        self.addCleanup(shutil.rmtree, self.tmp, ignore_errors=True)
        self.ds = Dataset(root)
        self.req = load_requests(root / "requests.csv")[0]
        self.ev = Evaluator(self.ds)
        out = run_case(self.ds, self.req, None)
        self.row, self.trace = out.row, out.trace

    def judge(self, row=None, trace="same", status="fallback"):
        return self.ev.evaluate(self.req, self.row if row is None else row,
                                self.trace if trace == "same" else trace, status)

    def model_client(self, script):
        return LLMClient("gpt-6-luna", UsageLog(self.tmp / "run" / "usage.jsonl"),
                         SpendLedger(self.tmp / "spend.jsonl", hard_stop=1.0), transport=script, sleep=lambda s: None)

    def model_script(self, plan_extra=None):
        plan = {"creative_recommendations": [CREATIVE], "comparisons": [TEST],
                "evidence_refs": [{"source_id": "o1", "detail": "20 qualifying outcomes"},
                                  {"source_id": "x1", "detail": "1 rejection in 20"},
                                  {"source_id": "o2", "detail": "10 qualifying outcomes"},
                                  {"source_id": "x2", "detail": "0 rejections in 10"}],
                "rationale": "Fund ad_a in s1 and ad_b in s2; both meet the rejection-rate limit; the rest stays "
                             "unallocated. A store-first opening test would show whether the edit lowers cost."}
        plan.update(plan_extra or {})
        return Script([resp([("get_request", {"case_id": "case_t"}), ("get_brief", {"campaign_id": "campaign_t"}),
                             ("get_scopes", {"case_id": "case_t"}), ("inspect_creative", {"ad_id": "ad_a"})]),
                       resp([("run_allocator", {"case_id": "case_t"})]),
                       resp([("submit_plan", plan)])])


class InputDefects(Base):
    def test_invalid_json_cell(self):
        v = self.judge(dict(self.row, comparisons_json="[{bad json"))
        self.assertEqual(v.verdict, "FAIL")
        self.assertIn("row_parses", failed(v))
        self.assertEqual(v.quality, 0)

    def test_json_not_array_of_objects(self):
        for bad in ('{"a": 1}', "[1, 2]", '"text"'):
            self.assertIn("row_parses", failed(self.judge(dict(self.row, evidence_refs_json=bad))))

    def test_non_numeric_unallocated(self):
        self.assertIn("row_parses", failed(self.judge(dict(self.row, unallocated_budget_usd="lots"))))

    def test_missing_evidence(self):
        v = self.judge(edit(self.row, "evidence_refs_json", lambda _: []))
        self.assertTrue({"refs_nonempty", "funded_lines_cited"} <= failed(v))
        self.assertEqual(v.verdict, "FAIL")
        self.assertLessEqual(v.quality, quality.COMPLIANCE_FAIL_CAP)

    def test_missing_duplicate_unknown_case_ids(self):
        reqs = [self.req]
        path = self.tmp / "out.csv"

        def write(rows, header=OUTPUT_COLUMNS):
            with path.open("w", encoding="utf-8", newline="") as fh:
                w = csv.DictWriter(fh, fieldnames=list(header), extrasaction="ignore")
                w.writeheader()
                w.writerows(rows)

        write([])
        rows, problems = read_output(path, reqs)
        self.assertEqual(rows, {})
        self.assertTrue(any("have no row" in p for p in problems))
        verdicts = evaluate_run(self.ev, reqs, rows, {}, {})
        self.assertEqual(verdicts[0].verdict, "MISSING")
        write([self.row, self.row, dict(self.row, case_id="case_zz"), dict(self.row, case_id="")])
        rows, problems = read_output(path, reqs)
        joined = " | ".join(problems)
        self.assertIn("duplicate case ids", joined)
        self.assertIn("not in the request file", joined)
        self.assertIn("no case_id", joined)
        write([self.row], header=OUTPUT_COLUMNS[:-1])
        self.assertTrue(any(p.startswith("header") for p in read_output(path, reqs)[1]))
        self.assertTrue(read_output(self.tmp / "nope.csv", reqs)[1])

    def test_fallback_and_abstain_rows(self):
        from agent.fallback import abstain_row
        from agent.tools import CaseContext
        v = self.judge()
        self.assertEqual((v.verdict, v.status), ("PASS", "fallback"))
        a = self.judge(abstain_row(CaseContext(self.ds, self.req), "verification failed twice"), None, "abstain")
        self.assertEqual((a.verdict, a.quality, a.completeness), ("ABSTAIN", 0, 0))
        text = render_evaluation([v, a], "r", None)
        self.assertIn("abstentions: 1 (case_t)", text)


class LedgerReasoning(Base):
    def test_cited_id_must_have_been_retrieved(self):
        t = json.loads(json.dumps(self.trace))
        t["ledger"]["sources"] = [s for s in t["ledger"]["sources"] if s != "o1"]
        v = self.judge(trace=t)
        self.assertIn("claims_cite_ledger", failed(v))

    def test_numbers_must_trace(self):
        bad = edit(self.row, "comparisons_json", lambda c: c + [dict(TEST, projected_lift_pct=37.91)])
        self.assertIn("numbers_traceable", failed(self.judge(bad)))
        ok = edit(self.row, "comparisons_json", lambda c: c + [dict(TEST, spend=60, outcomes=20, cpo=3)])
        self.assertNotIn("numbers_traceable", failed(self.judge(ok)))

    def test_test_design_requires_arms_fixed_and_rule(self):
        for broken in (dict(TEST, arms=["only one"]), dict(TEST, held_fixed=[]), dict(TEST, decision_rule=" ")):
            bad = edit(self.row, "comparisons_json", lambda c, b=broken: [b])
            self.assertIn("test_design", failed(self.judge(bad)))

    def test_no_trace_fails_traceability(self):
        self.assertTrue({"claims_cite_ledger", "numbers_traceable", "trace_present"} <= failed(self.judge(trace=None)))


class Completeness(Base):
    def test_fallback_scores_below_complete_answer(self):
        fb = self.judge()
        self.assertTrue(fb.signals["test_justified"])
        self.assertEqual(fb.verdict, "PASS")
        self.assertEqual((fb.completeness, fb.quality), (60, 60))
        self.assertTrue(any("missing proposed test" in d[2] for d in fb.deductions))
        out = run_case(self.ds, self.req, self.model_client(self.model_script()))
        self.assertEqual(out.status, "model", out.verifier_errors)
        full = self.ev.evaluate(self.req, out.row, out.trace, out.status)
        self.assertEqual(full.verdict, "PASS", failed(full))
        self.assertEqual((full.completeness, full.quality), (100, 100))

    def test_not_penalised_when_not_justified(self):
        root = fx.build(TABLES, [fx.request(question="Where should the budget go? Stress-test the return rate.")])
        self.addCleanup(shutil.rmtree, root, ignore_errors=True)
        ds = Dataset(root)
        req = load_requests(root / "requests.csv")[0]
        out = run_case(ds, req, None)
        v = Evaluator(ds).evaluate(req, out.row, out.trace, out.status)
        self.assertFalse(v.signals["test_justified"])
        self.assertEqual(v.completeness, 100)

    def test_conditional_request_half_weight(self):
        sig = quality.signals("Give the allocation and recommend a comparison if it addresses the question.", False, [])
        self.assertTrue(sig.conditional)
        c, q, d = quality.score(sig, has_test=False, has_creative=False, unused_cmp=[], named_not_retrieved=[],
                                named_not_cited=[], secondary_uncited=[], thin_findings=[], warnings=[],
                                compliance_failed=False, abstained=False)
        self.assertEqual((c, q), (80, 80))

    def test_priced_test_is_justified(self):
        self.assertTrue(quality.signals("Where should the money go?", True, []).test_justified)

    def test_unused_comparison_and_named_delivery_deduct(self):
        sig = quality.signals("Where should the money go?", False, ["delivery_9"])
        c, q, d = quality.score(sig, has_test=False, has_creative=False, unused_cmp=["ab-test_1", "ab-test_2", "ab-test_3"],
                                named_not_retrieved=["delivery_9"], named_not_cited=[], secondary_uncited=["ad/s"],
                                thin_findings=["ab-test_4"], warnings=["w"], compliance_failed=True, abstained=False)
        self.assertEqual(c, 70)                      # 20 (capped) + 10
        self.assertEqual(q, 40)                      # 100-20-10-5-5-5 = 55, capped at 40 by the compliance failure

    @unittest.skipUnless(HAVE_DATA, "kickoff dataset not available")
    def test_signals_agree_with_all_37_worked_examples(self):
        with (DATASET_DIR / "sample_output.csv").open(encoding="utf-8", newline="") as fh:
            exp = {r["case_id"]: r for r in csv.DictReader(fh)}
        for req in load_requests(DATASET_DIR / "sample_marketing_requests.csv"):
            sig = quality.signals(req.question, False, [])
            e = exp[req.case_id]
            self.assertEqual(sig.test_justified, any(c["status"] == "proposed" for c in json.loads(e["comparisons_json"])),
                             req.case_id)
            self.assertEqual(sig.creative_justified, bool(json.loads(e["creative_recommendations_json"])), req.case_id)


@unittest.skipUnless(HAVE_DATA, "kickoff dataset not available")
class Calibration(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        from evaluation.main import calibrate
        cls.ds = Dataset(DATASET_DIR)
        cls.ev = Evaluator(cls.ds)
        cls.cal = calibrate(cls.ev)

    def test_official_answers_score_100(self):
        self.assertEqual(len(self.cal), 37)
        bad = {v.case_id: (v.quality, v.deductions, sorted(failed(v))) for v in self.cal
               if v.quality != 100 or v.verdict != "PASS"}
        self.assertEqual(bad, {})

    def test_degraded_reference_loses_points(self):
        with (DATASET_DIR / "sample_output.csv").open(encoding="utf-8", newline="") as fh:
            rows = {r["case_id"]: r for r in csv.DictReader(fh)}
        req = {q.case_id: q for q in load_requests(DATASET_DIR / "sample_marketing_requests.csv")}["case_01"]
        no_creative = edit(rows["case_01"], "creative_recommendations_json", lambda _: [])
        self.assertEqual(self.ev.evaluate(req, no_creative, None, "reference").quality, 80)
        no_cmp = edit(rows["case_01"], "comparisons_json", lambda c: [x for x in c if x["status"] != "analyzed"])
        self.assertEqual(self.ev.evaluate(req, no_cmp, None, "reference").quality, 90)

    def test_reference_mode_only_for_reference_status(self):
        with (DATASET_DIR / "sample_output.csv").open(encoding="utf-8", newline="") as fh:
            row = next(r for r in csv.DictReader(fh) if r["case_id"] == "case_02")
        req = {q.case_id: q for q in load_requests(DATASET_DIR / "sample_marketing_requests.csv")}["case_02"]
        v = self.ev.evaluate(req, row, None, "model")      # a model row without a trace still fails
        self.assertTrue({"trace_present", "claims_cite_ledger", "numbers_traceable"} <= failed(v))

    def test_weights_are_frozen(self):
        from evaluation.quality import FROZEN_WEIGHTS, WEIGHTS_VERSION
        self.assertEqual(WEIGHTS_VERSION, "2026-12-12.1")
        self.assertEqual(FROZEN_WEIGHTS, {
            "missing_justified_test": 20, "missing_justified_creative": 20, "conditional_request_factor": 0.5,
            "unused_completed_comparison_each": 10, "unused_completed_comparison_max": 20,
            "named_delivery_not_retrieved": 10, "named_delivery_not_cited": 5,
            "funded_line_secondary_uncited_each": 5, "funded_line_secondary_uncited_max": 10,
            "analyzed_finding_without_numbers": 5, "other_warning_each": 5, "compliance_fail_cap": 40,
            "abstain_score": 0, "info_notes": 0})


class Baseline(unittest.TestCase):
    def rec(self, cid, e="pass", r="pass", d="pass", c=100, q=100, verdict="PASS"):
        return {"case_id": cid, "evidence": e, "reasoning": r, "decision": d, "completeness": c, "quality": q,
                "verdict": verdict}

    def test_improved_same_worse(self):
        base = [self.rec("a", r="fail", q=40, verdict="FAIL"), self.rec("b", c=60, q=60), self.rec("c")]
        cur = [self.rec("a"), self.rec("b", c=60, q=60), self.rec("c", d="fail", q=40, verdict="FAIL"),
               self.rec("new")]
        cmp = compare(cur, base)
        self.assertEqual(cmp["matched"], 3)
        by = {x["case_id"]: x for x in cmp["per_case"]}
        self.assertEqual((by["a"]["reasoning"], by["a"]["quality"]), ("improved", "improved"))
        self.assertEqual(by["b"]["quality"], "same")
        self.assertEqual((by["c"]["decision"], by["c"]["quality"]), ("worse", "worse"))
        self.assertEqual(cmp["summary"]["decision"], {"same": 2, "worse": 1})
        self.assertEqual(compare([self.rec("x", e="n/a")], [self.rec("x")])["per_case"][0]["evidence"], "worse")
        self.assertEqual(compare([self.rec("x")], [self.rec("x", e="fail")])["per_case"][0]["evidence"], "improved")

    def test_load_saved_baseline(self):
        tmp = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, tmp, ignore_errors=True)
        (tmp / "results.json").write_text(json.dumps({"run": "base", "cases": [self.rec("a")]}), encoding="utf-8")
        name, cases = load_baseline(str(tmp / "results.json"), None, [])
        self.assertEqual((name, cases[0]["case_id"]), ("base", "a"))

    @unittest.skipUnless((Path(__file__).resolve().parents[1] / "evaluation" / "baseline" / "results.json").exists(),
                         "baseline not saved")
    def test_saved_project_baseline_is_well_formed(self):
        data = json.loads((Path(__file__).resolve().parents[1] / "evaluation" / "baseline" / "results.json")
                          .read_text(encoding="utf-8"))
        self.assertEqual(data["run"], "stepb-nollm-scored2")
        self.assertEqual(len(data["cases"]), 500)
        self.assertTrue(all({"evidence", "reasoning", "decision", "completeness", "quality"} <= set(c)
                            for c in data["cases"]))


class JudgeHook(Base):
    def test_disabled_by_default(self):
        verdicts = evaluate_run(self.ev, [self.req], {"case_t": self.row}, {}, {"case_t": self.trace})
        self.assertEqual(verdicts[0].semantic, [])
        self.assertIsNone(DisabledJudge().judge(None))
        text = render_evaluation(verdicts, "r", None)
        self.assertIn("Semantic model judge: **disabled** (no case was model-judged)", text)
        self.assertIn("Model-judged (semantic): not judged.", text)
        self.assertIn("is **not** proof", text)

    def test_contract_validation(self):
        item = JudgeItem("c", "creative_claim", "q", {}, {}, [{"source_id": "o1", "kind": "x", "excerpt": "e"}])
        self.assertEqual(parse_result(item, {"verdict": "great"}, "m").verdict, "cannot_judge")
        self.assertEqual(parse_result(item, {"verdict": "supported", "evidence_used": ["o9"]}, "m").verdict,
                         "cannot_judge")
        r = parse_result(item, json.dumps({"verdict": "supported", "answers_question": True, "reason": "x" * 999,
                                           "evidence_used": ["o1"]}), "m")
        self.assertEqual((r.verdict, r.answers_question, len(r.reason)), ("supported", None, 300))
        self.assertEqual(parse_result(item, "not json", "m").verdict, "cannot_judge")

    def test_items_and_stub_judge_are_labelled(self):
        p = {"creative_recommendations_json": [CREATIVE], "comparisons_json": [TEST],
             "evidence_refs_json": [{"source_id": "o1"}, {"source_id": "olate"}]}
        items = build_items(self.ev.raw, self.req, p)
        self.assertEqual([i.kind for i in items], ["creative_claim", "proposed_test"])
        self.assertIn("o1", {e["source_id"] for e in items[1].evidence})
        script = Script([resp([("submit_judgement", {"verdict": "partially_supported", "answers_question": None,
                                                     "reason": "ok", "evidence_used": ["o1"]})]),
                         resp([("submit_judgement", {"verdict": "supported", "answers_question": True,
                                                     "reason": "ok", "evidence_used": ["o1"]})])])
        judge = LLMJudge(self.model_client(script))
        row = edit(edit(self.row, "creative_recommendations_json", lambda _: [CREATIVE]), "comparisons_json",
                   lambda _: [TEST])
        verdicts = evaluate_run(self.ev, [self.req], {"case_t": row}, {}, {"case_t": self.trace},
                                judge=judge, judge_max=1)
        self.assertEqual([s["verdict"] for s in verdicts[0].semantic][:2], ["partially_supported", "supported"])
        self.assertEqual(verdicts[0].semantic[2]["kind"], "rationale")
        text = render_evaluation(verdicts, "r", None, judge_name="gpt-6-luna on up to 1 cases")
        self.assertIn("**Model-judged (semantic)**: creative_claim partially_supported (gpt-6-luna)", text)
        self.assertIn("(deterministic)", text)


class JudgePlan(Base):
    def test_rationale_item_and_answers_question(self):
        p = {k: (json.loads(self.row[k]) if k.endswith("_json") else self.row[k]) for k in self.row}
        items = build_items(self.ev.raw, self.req, p)
        self.assertEqual(items[-1].kind, "rationale")
        self.assertIn("rationale", items[-1].item)
        r = parse_result(items[-1], {"verdict": "partially_supported", "answers_question": False, "reason": "generic",
                                     "evidence_used": []}, "m")
        self.assertEqual((r.verdict, r.answers_question), ("partially_supported", False))

    def test_judge_cases_restrict_judging(self):
        class Stub:
            name = "stub"
            calls = []

            def judge(self, item):
                self.calls.append(item.case_id)
                return parse_result(item, {"verdict": "supported", "reason": "x", "evidence_used": []}, "stub")
        stub = Stub()
        v = evaluate_run(self.ev, [self.req], {"case_t": self.row}, {}, {"case_t": self.trace}, judge=stub,
                         judge_max=5, judge_cases={"case_other"})
        self.assertEqual((stub.calls, v[0].semantic), ([], []))
        v = evaluate_run(self.ev, [self.req], {"case_t": self.row}, {}, {"case_t": self.trace}, judge=stub,
                         judge_max=5, judge_cases={"case_t"})
        self.assertTrue(v[0].semantic and set(stub.calls) == {"case_t"})

    def test_unparseable_row_is_not_sent_to_the_judge(self):
        class Boom:
            name = "boom"

            def judge(self, item):
                raise AssertionError("judge must not be called")
        v = evaluate_run(self.ev, [self.req], {"case_t": dict(self.row, comparisons_json="[{bad")}, {},
                         {"case_t": self.trace}, judge=Boom(), judge_max=5)
        self.assertEqual((v[0].verdict, v[0].semantic), ("FAIL", []))

    def test_limitations_section(self):
        text = render_evaluation([self.judge()], "r", None)
        self.assertIn("## Known limitations", text)
        self.assertIn("cannot distinguish a templated fallback rationale", text)
        self.assertIn("332 of 500", text)
        self.assertIn("Verifier gap", text)
        self.assertIn("cases model-judged: 0", text)

    @unittest.skipUnless((Path(__file__).resolve().parents[1] / "evaluation" / "judge_sample.json").exists(),
                         "judge sample not saved")
    def test_saved_sample_reproduces_from_baseline(self):
        from evaluation.judge import select_sample
        root = Path(__file__).resolve().parents[1] / "evaluation"
        saved = json.loads((root / "judge_sample.json").read_text(encoding="utf-8"))
        base = json.loads((root / "baseline" / "results.json").read_text(encoding="utf-8"))
        again = select_sample(base["cases"])
        self.assertEqual(again["case_ids"], saved["case_ids"])
        self.assertEqual(len(saved["case_ids"]), 20)
        self.assertEqual(len(set(saved["case_ids"])), 20)
        self.assertEqual({k: len(v) for k, v in saved["strata"].items()},
                         {"test_justified": 8, "conditional_comparison": 4, "analyzed_comparison": 4, "allocation_only": 4})


class ModelRunProcessing(Base):
    def test_evaluator_reads_a_model_run_and_its_traces(self):
        run_dir = self.tmp / "run"
        llm = self.model_client(self.model_script())
        s = run_batch(self.ds, [self.req], RunConfig(run_dir=run_dir, model="gpt-6-luna", workers=1,
                                                      output_csv=run_dir / "output.csv"), llm)
        self.assertEqual(s.by_status, {"model": 1})
        rows, problems = read_output(run_dir / "output.csv", [self.req])
        recs, traces = load_run(run_dir)
        self.assertEqual(problems, [])
        self.assertIn("messages", traces["case_t"])
        v = evaluate_run(self.ev, [self.req], rows, recs, traces)[0]
        self.assertEqual((v.status, v.verdict, v.quality), ("model", "PASS", 100), failed(v))
        self.assertIn("plan submitted by model", v.steps)
        self.assertIn("inspect_creative", v.steps)
        usage = render_usage(run_dir, 1, self.tmp)
        self.assertIn("| OpenAI | gpt-6-luna | 3 | 3 |", usage)
        self.assertIn("Cost computed from recorded usage", usage)

    def test_funded_lines_are_cited_automatically_and_verifier_still_requires_it(self):
        # D1c: build_row adds each funded line's delivery and secondary-report citations from retrieved records,
        # so an uncited line no longer costs the retry; a row without them is still rejected by the verifier.
        plan = {"evidence_refs": [{"source_id": "o1", "detail": "20 qualifying outcomes"}]}  # ad_b/s2 uncited
        out = run_case(self.ds, self.req, self.model_client(self.model_script(plan)))
        self.assertEqual(out.status, "model", out.verifier_errors)
        refs = {r["source_id"] for r in json.loads(out.row["evidence_refs_json"])}
        self.assertTrue({"d2", "x2"} <= refs, refs)
        from agent.tools import CaseContext, dispatch
        from agent.verifier import verify
        ctx = CaseContext(self.ds, self.req)
        for sid in sorted(ctx.scopes):
            dispatch(ctx, "query_performance", {"scope_id": sid})
        dispatch(ctx, "run_allocator", {"case_id": "case_t"})
        row = dict(out.row, evidence_refs_json=json.dumps([{"source_id": "o1", "detail": "a"}]))
        errs = [str(e) for e in verify(row, ctx)]
        self.assertTrue(any("cites none of its delivery" in e for e in errs), errs)

    def test_retry_and_fallback_paths_are_reported(self):
        run_dir = self.tmp / "run2"
        bad = {"rationale": ""}
        llm = self.model_client(Script([resp([("submit_plan", bad)]), resp([("submit_plan", bad)])]))
        run_batch(self.ds, [self.req], RunConfig(run_dir=run_dir, model="gpt-6-luna", workers=1,
                                                  output_csv=run_dir / "output.csv"), llm)
        rows, _ = read_output(run_dir / "output.csv", [self.req])
        recs, traces = load_run(run_dir)
        v = evaluate_run(self.ev, [self.req], rows, recs, traces)[0]
        self.assertEqual(v.status, "fallback")
        self.assertIn("failed verification twice", v.failure)
        self.assertIn("Path note", render_evaluation([v], "r", None))


if __name__ == "__main__":
    unittest.main()

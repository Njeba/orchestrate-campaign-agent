"""Safety-refusal handling (per case, no retry, other 400s still fatal) and the verifier's test-design rule."""
import csv
import json
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from agent.data import Dataset, load_requests  # noqa: E402
from agent.fallback import fallback_row  # noqa: E402
from agent.llm import SAFETY_REFUSAL, LLMClient, LLMFatal, LLMSafetyRefusal, SpendLedger, UsageLog, _classify  # noqa: E402
from agent.orchestrator import run_case  # noqa: E402
from agent.tools import CaseContext, dispatch  # noqa: E402
from agent.verifier import verify  # noqa: E402

DATASET = ROOT.parent / "dataset"
DS = Dataset(DATASET)
REQS = {r.case_id: r for r in load_requests(DATASET / "marketing_requests.csv")}
RUN_E = ROOT.parent / "runs" / "e-luna-scored"


class BadRequestError(Exception):          # same class name as the SDK's; _classify works by name
    pass


class AuthenticationError(Exception):
    pass


class Transport:
    def __init__(self, exc):
        self.exc, self.calls = exc, 0

    def __call__(self, **kw):
        self.calls += 1
        raise self.exc


def client(tmp, exc):
    t = Transport(exc)
    spend = SpendLedger(Path(tmp) / "ledger.jsonl")
    return LLMClient("gpt-6-luna", UsageLog(Path(tmp) / "usage.jsonl"), spend, transport=t,
                     sleep=lambda s: None), t, spend


REFUSAL = BadRequestError("Error code: 400 - Your request was flagged by our safety system.")


class SafetyRefusal(unittest.TestCase):
    def test_only_the_confirmed_refusal_message_is_classified_as_safety(self):
        self.assertEqual(_classify(REFUSAL), "safety")
        self.assertEqual(_classify(BadRequestError("Error code: 400 - Invalid schema for function 'x'")), "fatal")
        self.assertEqual(_classify(BadRequestError("Unsupported value: 'reasoning_effort'")), "fatal")
        self.assertEqual(_classify(AuthenticationError("flagged by our safety system")), "fatal")

    def test_refusal_is_not_retried_or_billed_and_is_logged(self):
        with tempfile.TemporaryDirectory() as tmp:
            llm, t, spend = client(tmp, REFUSAL)
            with self.assertRaises(LLMSafetyRefusal):
                llm.complete([{"role": "user", "content": "x"}], [], "case_x")
            self.assertEqual(t.calls, 1)
            self.assertEqual(spend.committed(), 0.0)
            rec = [json.loads(x) for x in (Path(tmp) / "usage.jsonl").read_text().splitlines()]
            self.assertEqual([r["status"] for r in rec], ["safety_refused"])

    def test_case_falls_back_with_the_recorded_reason(self):
        with tempfile.TemporaryDirectory() as tmp:
            llm, t, _ = client(tmp, REFUSAL)
            out = run_case(DS, REQS["case_81"], llm)
        self.assertEqual(t.calls, 1)
        self.assertEqual((out.status, out.failure), ("fallback", SAFETY_REFUSAL))
        self.assertIn("safety_refusal", out.trace)
        self.assertFalse(out.crashed)

    def test_other_400s_still_stop_the_run(self):
        with tempfile.TemporaryDirectory() as tmp:
            llm, t, _ = client(tmp, BadRequestError("Error code: 400 - Invalid schema"))
            with self.assertRaises(LLMFatal):
                run_case(DS, REQS["case_81"], llm)
            self.assertEqual(t.calls, 1)
            llm, t, _ = client(tmp, AuthenticationError("bad key"))
            with self.assertRaises(LLMFatal):
                run_case(DS, REQS["case_81"], llm)


def test_errors(errs):
    return [str(e) for e in errs if e.code == "test_design"]


class TestDesign(unittest.TestCase):
    def setUp(self):
        self.ctx = CaseContext(DS, REQS["case_636"] if "case_636" in REQS else REQS["case_81"])
        self.row = fallback_row(self.ctx, "test")

    def with_test(self, **kw):
        t = {"status": "proposed", "comparison_id": None, "arms": ["ad_a", "ad_b"], "varied": ["ad variant"],
             "held_fixed": ["scope", "objective"], "decision_rule": "Keep ad_a unless ad_b wins on the primary metric."}
        t.update(kw)
        return dict(self.row, comparisons_json=json.dumps([t]))

    def test_complete_design_passes(self):
        self.assertEqual(test_errors(verify(self.with_test(), self.ctx)), [])

    def test_case_46_shape_no_held_fixed_is_rejected(self):
        errs = test_errors(verify(self.with_test(held_fixed=[]), self.ctx))
        self.assertTrue(any("held fixed" in e for e in errs), errs)
        errs = test_errors(verify(self.with_test(held_fixed=["  "]), self.ctx))
        self.assertTrue(any("held fixed" in e for e in errs), errs)

    def test_case_58_shape_fewer_than_two_arms_is_rejected(self):
        errs = test_errors(verify(self.with_test(arms=["new opening"]), self.ctx))
        self.assertTrue(any("two arms" in e for e in errs), errs)
        errs = test_errors(verify(self.with_test(arms=["ad_a", ""]), self.ctx))
        self.assertTrue(any("two arms" in e for e in errs), errs)

    def test_missing_decision_rule_is_rejected(self):
        self.assertTrue(test_errors(verify(self.with_test(decision_rule=" "), self.ctx)))

    @unittest.skipUnless((RUN_E / "traces" / "case_46.json").exists(), "run E not present")
    def test_run_e_rows_for_case_46_and_case_58_now_fail_verification(self):
        for cid, needle in (("case_46", "held fixed"), ("case_58", "two arms")):
            ctx = CaseContext(DS, REQS[cid])
            trace = json.loads((RUN_E / "traces" / f"{cid}.json").read_text(encoding="utf-8"))
            for c in trace["ledger"]["calls"]:
                dispatch(ctx, c["tool"], c["args"] if isinstance(c["args"], (dict, str)) else {})
            row = json.loads((RUN_E / "rows" / f"{cid}.json").read_text(encoding="utf-8"))["row"]
            errs = test_errors(verify(row, ctx))
            self.assertTrue(any(needle in e for e in errs), (cid, errs))


class Provenance(unittest.TestCase):
    def test_fingerprint_is_stable_and_ignores_markdown(self):
        from agent import provenance
        a = provenance.code_fingerprint()
        self.assertEqual(a, provenance.code_fingerprint())
        self.assertLess(a["code_exec_files"], a["code_tree_files"])          # DECISIONS.md, README.md excluded
        self.assertRegex(a["code_exec_sha256"], "^[0-9a-f]{64}$")

    def test_no_llm_run_records_the_fingerprint_and_resume_refuses_changed_code(self):
        import subprocess
        with tempfile.TemporaryDirectory(dir=ROOT.parent / "runs") as tmp:
            rid = Path(tmp).name + "/r"
            cmd = [sys.executable, str(ROOT / "main.py"), "--no-llm", "--requests", "samples", "--cases", "case_01",
                   "--run-id", rid, "--output", str(Path(tmp) / "out.csv")]
            subprocess.run(cmd, check=True, capture_output=True)
            m = json.loads((Path(tmp) / "r" / "manifest.json").read_text(encoding="utf-8"))
            self.assertEqual(m["code"]["code_exec_sha256"], __import__("agent.provenance").provenance.code_fingerprint()["code_exec_sha256"])
            m["code"]["code_exec_sha256"] = "0" * 64
            (Path(tmp) / "r" / "manifest.json").write_text(json.dumps(m), encoding="utf-8")
            r = subprocess.run(cmd + ["--resume"], capture_output=True, text=True)
            self.assertNotEqual(r.returncode, 0)
            self.assertIn("code changed since", r.stderr)


if __name__ == "__main__":
    unittest.main()

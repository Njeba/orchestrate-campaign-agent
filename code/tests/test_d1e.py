"""Creative-evidence rule in the run-time verifier and the exact set_constraints schema (real dataset, no network)."""
import csv
import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from agent.constraints import KIND_FIELDS, constraint_item_schemas  # noqa: E402
from agent.data import Dataset, load_requests  # noqa: E402
from agent.fallback import fallback_row  # noqa: E402
from agent.prompts import TOOL_SCHEMAS  # noqa: E402
from agent.tools import CaseContext, dispatch  # noqa: E402
from agent.verifier import verify  # noqa: E402

DATASET = ROOT.parent / "dataset"
DS = Dataset(DATASET)
REQS = {r.case_id: r for r in load_requests(DATASET / "marketing_requests.csv")}
REQS.update({r.case_id: r for r in load_requests(DATASET / "sample_marketing_requests.csv")})
D1D = ROOT.parent / "runs" / "d1d-luna-samples"


def creative_errors(errs):
    return [str(e) for e in errs if e.code == "creative"]


def with_recs(row, recs, comparisons=None):
    out = dict(row, creative_recommendations_json=json.dumps(recs))
    if comparisons is not None:
        out["comparisons_json"] = json.dumps(comparisons)
    return out


REC = {"ad_variant_id": "ad_201", "element": "framing", "proposed_change": "keep the side-on shot"}


class CreativeEvidence(unittest.TestCase):
    def base(self):
        ctx = CaseContext(DS, REQS["case_192"])
        return ctx, fallback_row(ctx, "test")

    def test_recommendation_that_only_agrees_with_the_allocation_is_rejected(self):
        ctx, row = self.base()            # ad_201 is funded and its delivery records are cited, nothing else
        no_cmp = [c for c in json.loads(row["comparisons_json"]) if c.get("status") != "analyzed"]
        self.assertTrue(json.loads(row["allocations_json"]))
        errs = creative_errors(verify(with_recs(row, [REC], no_cmp), ctx))
        self.assertTrue(errs and "no creative evidence" in errs[0], errs)

    def test_inspect_creative_or_segments_or_comparison_supports_it(self):
        ctx, row = self.base()
        dispatch(ctx, "inspect_creative", {"ad_id": "ad_201"})
        self.assertEqual(creative_errors(verify(with_recs(row, [REC]), ctx)), [])
        ctx, row = self.base()
        dispatch(ctx, "get_video_segments", {"delivery_id": "delivery_2073"})
        self.assertEqual(creative_errors(verify(with_recs(row, [REC]), ctx)), [])
        ctx, row = self.base()            # the fallback row already analyzes ab-test_192, which includes ad_201
        cmps = json.loads(row["comparisons_json"])
        self.assertTrue(any(c.get("comparison_id") == "ab-test_192" for c in cmps))
        self.assertEqual(creative_errors(verify(with_recs(row, [REC], cmps), ctx)), [])
        no_cmp = [c for c in cmps if c.get("status") != "analyzed"]
        self.assertTrue(creative_errors(verify(with_recs(row, [REC], no_cmp), ctx)))

    def test_timestamp_claim_needs_frames_or_segments(self):
        ctx, row = self.base()
        rec = dict(REC, proposed_change="keep the side-on shot at 0:33.8")
        self.assertTrue(any("timestamp" in e for e in creative_errors(verify(with_recs(row, [rec]), ctx))))
        dispatch(ctx, "get_video_segments", {"delivery_id": "delivery_2073"})
        self.assertEqual(creative_errors(verify(with_recs(row, [rec]), ctx)), [])

    def test_general_recommendation_without_an_ad_is_allowed(self):
        ctx, row = self.base()
        rec = {"ad_variant_id": None, "element": "caption", "proposed_change": "keep captions inside the frame"}
        self.assertEqual(creative_errors(verify(with_recs(row, [rec]), ctx)), [])

    @unittest.skipUnless((D1D / "traces" / "case_30.json").exists(), "D1d run not present")
    def test_d1d_case_30_is_now_rejected(self):
        trace = json.loads((D1D / "traces" / "case_30.json").read_text(encoding="utf-8"))
        ctx = CaseContext(DS, REQS["case_30"])
        for m in trace["messages"]:
            for tc in m.get("tool_calls") or []:
                if tc["function"]["name"] != "submit_plan":
                    dispatch(ctx, tc["function"]["name"], tc["function"]["arguments"])
        with (D1D / "output.csv").open(encoding="utf-8", newline="") as fh:
            row = next(r for r in csv.DictReader(fh) if r["case_id"] == "case_30")
        errs = creative_errors(verify(row, ctx))
        self.assertEqual(len(errs), 2, errs)                 # both recommendations: ad_137 and ad_135


class ConstraintSchema(unittest.TestCase):
    def setUp(self):
        self.ctx = CaseContext(DS, REQS["case_82"])

    def put(self, *items):
        return dispatch(self.ctx, "set_constraints", {"constraints": list(items)})

    def test_tool_schema_is_exact_per_kind(self):
        tool = next(t for t in TOOL_SCHEMAS if t["function"]["name"] == "set_constraints")
        items = tool["function"]["parameters"]["properties"]["constraints"]["items"]["anyOf"]
        self.assertEqual(len(items), len(KIND_FIELDS))
        for sch in items:
            kind = sch["properties"]["kind"]["enum"][0]
            req, opt = KIND_FIELDS[kind]
            self.assertFalse(sch["additionalProperties"])
            self.assertEqual(set(sch["required"]), {"kind", "quote", *req})
            self.assertEqual(set(sch["properties"]), {"kind", "quote", *req, *opt})
        ref = next(s for s in constraint_item_schemas() if s["properties"]["kind"]["enum"] == ["reference_delivery"])
        self.assertEqual(ref["properties"]["use_for"]["enum"], ["baseline", "benchmark", "comparison", "projection"])
        self.assertEqual(ref["properties"]["delivery_id"]["pattern"], "^delivery_[0-9]+$")

    def test_invalid_values_missing_targets_and_unsupported_combinations(self):
        q = "The shared cap published and effective on 2026-10-05 is $110."
        cases = [
            ({"kind": "reference_delivery", "delivery_id": "delivery_1", "use_for": "reference", "quote": q}, "use_for"),
            ({"kind": "exclude", "quote": q}, "exclude needs target_id"),
            ({"kind": "exclude", "target_id": "ad_135", "max_usd": 10, "quote": q}, "do not apply to exclude"),
            ({"kind": "ad_cap", "ad_id": "ad_135", "quote": q}, "ad_cap needs max_usd"),
            ({"kind": "shared_cap", "ad_ids": ["ad_135", "ad_135"], "max_usd": 110, "quote": q}, "duplicates"),
            ({"kind": "reference_delivery", "delivery_id": "delivery_1963", "max_usd": 5, "quote": q}, "do not apply"),
            ({"kind": "max_placements", "n": 1, "scope_ids": ["scope_1381"], "quote": q}, "do not apply"),
            ({"kind": "ad_cap", "ad_id": 135, "max_usd": 50, "quote": q}, "must be an id string"),
        ]
        for item, reason in cases:
            res = self.put(item)
            self.assertEqual(res["accepted"], [], item)
            self.assertIn(reason, res["rejected"][0]["reason"], item)

    def test_null_optional_fields_count_as_absent_and_quote_rules_still_apply(self):
        ok = self.put({"kind": "shared_cap", "ad_ids": ["ad_135", "ad_136"], "max_usd": 110, "scope_ids": None,
                       "quote": "The shared cap published and effective on 2026-10-05 is $110."})
        self.assertEqual(len(ok["accepted"]), 1, ok["rejected"])
        bad = self.put({"kind": "shared_cap", "ad_ids": ["ad_135", "ad_136"], "max_usd": 100,
                        "quote": "The shared cap published and effective on 2026-10-05 is $110."})
        self.assertIn("does not state the cap amount", bad["rejected"][0]["reason"])


if __name__ == "__main__":
    unittest.main()

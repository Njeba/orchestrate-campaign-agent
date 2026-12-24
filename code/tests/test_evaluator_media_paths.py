"""Evaluator media-path parsing: semicolon, newline, CRLF and mixed separators; several images cited at once.
These tests use only evaluator behaviour (Raw.resolve and Evaluator.evaluate), so they also run against the
frozen evaluator, where the newline and mixed cases fail."""
import csv
import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from agent.data import Dataset, load_requests  # noqa: E402
from evaluation.checks import Evaluator, Raw  # noqa: E402

DATASET = ROOT.parent / "dataset"
DS = Dataset(DATASET)
REQS = {r.case_id: r for r in load_requests(DATASET / "marketing_requests.csv")}
RUN_F = ROOT.parent / "runs" / "f-luna-scored"
IMGS = ["media/x/card-01.jpg", "media/x/card-02.jpg", "media/x/card-03.jpg"]
SEPARATORS = {"semicolon": ";".join(IMGS), "newline": "\n".join(IMGS), "crlf": "\r\n".join(IMGS),
              "mixed": IMGS[0] + ";\n" + IMGS[1] + "\n\n" + IMGS[2] + ";"}


class Resolve(unittest.TestCase):
    def setUp(self):
        self.raw = Raw(DS)
        self.req = REQS["case_303"]
        self.ad_id = next(a for a, r in self.raw.ad.items() if r["campaign_id"] == self.req.campaign_id)

    def test_every_image_resolves_for_each_separator(self):
        for name, value in SEPARATORS.items():
            self.raw.ad[self.ad_id] = dict(self.raw.ad[self.ad_id], media_path=value)
            for img in IMGS:
                exists, mine, _, kind = self.raw.resolve(img, self.req)
                self.assertEqual((exists, mine, kind), (True, True, "media"), (name, img))

    def test_partial_names_and_other_campaigns_do_not_resolve(self):
        self.raw.ad[self.ad_id] = dict(self.raw.ad[self.ad_id], media_path=SEPARATORS["mixed"])
        self.assertFalse(self.raw.resolve("media/x/card-0", self.req)[0])
        other = next(r for r in REQS.values() if r.campaign_id != self.req.campaign_id)
        self.assertFalse(self.raw.resolve(IMGS[0], other)[1])


class ReferenceModeCitations(unittest.TestCase):
    """Reference mode (no trace): images the row cites count as inspected for their ad."""

    def test_several_cited_images_support_their_ad(self):
        ev = Evaluator(DS)
        ev.reference = True
        ad = next(a for a, r in ev.raw.ad.items() if "\n" in (r.get("media_path") or ""))
        rec = ev.raw.ad[ad]
        req = next(r for r in REQS.values() if r.campaign_id == rec["campaign_id"])
        imgs = [p for p in rec["media_path"].splitlines() if p.strip()][:2]
        recs = [{"ad_variant_id": ad, "element": "card order", "proposed_change": "keep the opening card first",
                 "source_id": imgs[0], "reference": imgs[1], "reason": "seen in the cited cards"}]
        refs = [{"source_id": i, "detail": "inspected image"} for i in imgs]
        row = {"case_id": req.case_id, "allocations_json": "[]", "unallocated_budget_usd": str(req.budget_usd),
               "decision_metrics_json": "[]", "creative_recommendations_json": json.dumps(recs),
               "comparisons_json": "[]", "evidence_refs_json": json.dumps(refs), "rationale": "x"}
        v = ev.evaluate(req, row, None, "reference")
        checks = {c.name: c for c in v.reasoning + v.evidence}
        self.assertIsNot(checks["creative_claims_supported"].ok, False, checks["creative_claims_supported"].reason)
        self.assertIsNot(checks["refs_exist"].ok, False, checks["refs_exist"].reason)


@unittest.skipUnless((RUN_F / "traces" / "case_303.json").exists() and (RUN_F / "output.csv").exists(),
                     "final run output not present")
class FinalRunCases(unittest.TestCase):
    def test_case_303_and_case_513_creative_citations_are_recognised(self):
        ev = Evaluator(DS)
        with (RUN_F / "output.csv").open(encoding="utf-8", newline="") as fh:
            rows = {r["case_id"]: r for r in csv.DictReader(fh)}
        for cid in ("case_303", "case_513"):
            trace = json.loads((RUN_F / "traces" / f"{cid}.json").read_text(encoding="utf-8"))
            v = ev.evaluate(REQS[cid], rows[cid], trace, trace["status"])
            self.assertEqual(v.verdict, "PASS", (cid, [c.name for c in v.all_checks() if c.failed]))


if __name__ == "__main__":
    unittest.main()

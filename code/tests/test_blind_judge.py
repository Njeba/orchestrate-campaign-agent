"""Blind judge preparation: no run labels or provenance notes reach the judge, ids are reproducible, mapping kept apart."""
import json
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from evaluation import blind_judge  # noqa: E402

RUNS = ROOT.parent / "runs"
A, B = RUNS / "f0-nollm-scored", RUNS / "e2-luna-scored"


class Strip(unittest.TestCase):
    def test_fallback_note_is_removed(self):
        t = "Fund ad_1 up to its limit. (Deterministic fallback plan: model disabled (--no-llm).)"
        self.assertEqual(blind_judge._strip(t), "Fund ad_1 up to its limit.")


@unittest.skipUnless((A / "output.csv").exists() and (B / "output.csv").exists(), "runs not present")
class Prepare(unittest.TestCase):
    def test_items_carry_no_run_label_and_ids_are_reproducible(self):
        with tempfile.TemporaryDirectory() as t1, tempfile.TemporaryDirectory() as t2:
            p1 = blind_judge.prepare({"baseline": A, "agent": B}, Path(t1))
            blind_judge.prepare({"baseline": A, "agent": B}, Path(t2))
            f1 = (Path(t1) / "items_blind.jsonl").read_text(encoding="utf-8")
            self.assertEqual(f1, (Path(t2) / "items_blind.jsonl").read_text(encoding="utf-8"))
            for word in ("baseline", "agent", "e2-luna", "nollm", "Deterministic fallback plan"):
                self.assertNotIn(word, f1)
            mapping = json.loads((Path(t1) / "mapping.json").read_text(encoding="utf-8"))
            items = [json.loads(x) for x in f1.splitlines()]
            self.assertEqual(len(items), p1["items"])
            self.assertEqual({i["blind_id"] for i in items}, set(mapping))
            self.assertEqual({m["run"] for m in mapping.values()}, {"baseline", "agent"})
            runs = [mapping[i["blind_id"]]["run"] for i in items]
            self.assertNotEqual(runs, sorted(runs))          # interleaved, not grouped by run


if __name__ == "__main__":
    unittest.main()

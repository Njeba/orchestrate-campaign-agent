"""Label-override rule and precompute caching (stubs only, no network)."""
from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from agent import precompute, rules


class RegexOnlyLabelTests(unittest.TestCase):
    """Final labels are regex-only; cached LLM labels are review signals and never classify."""

    def test_matched_regex_label_is_final(self):
        text = "Earlier provisional clearance for the old slot."
        self.assertEqual(rules.classify_limit(text).kind, rules.LIMIT_NOT_CURRENT)
        self.assertEqual(rules.limit_match(text)[1], r"\bearlier provisional\b")

    def test_unmatched_uses_deterministic_default_even_with_llm_label(self):
        text = "The working draft still describes the old unit."
        with mock.patch.object(rules, "_REVIEW", {("limit", text): rules.LIMIT_NOT_CURRENT,
                                                  ("definition", "Partial export."): rules.DEF_PROXY}):
            self.assertEqual(rules.llm_review_label("limit", text), rules.LIMIT_NOT_CURRENT)
            self.assertEqual(rules.classify_limit(text).kind, rules.LIMIT_BINDING)
            self.assertEqual(rules.classify_definition("Partial export."), rules.DEF_QUALIFYING)
        self.assertEqual(rules.limit_match(text), (rules.LIMIT_BINDING, None))

    def test_real_cache_disagreements_do_not_classify(self):
        """Every cached string classifies exactly as its regex label, whatever the LLM said."""
        path = precompute.LABEL_CACHE
        if not path.exists():
            self.skipTest("no label cache")
        items = json.loads(path.read_text(encoding="utf-8"))["items"]
        for e in items:
            got = rules.classify_limit(e["text"]).kind if e["family"] == "limit" else rules.classify_definition(e["text"])
            self.assertEqual(got, e["regex_label"], e["text"][:80])
            self.assertEqual(e["final_label"], e["regex_label"])

    def test_finalise_rule(self):
        data = {"items": [
            {"family": "limit", "text": "a", "regex_label": "not_current", "regex_pattern": "x", "llm_label": "binding"},
            {"family": "limit", "text": "b", "regex_label": "binding", "regex_pattern": None, "llm_label": "not_current"},
            {"family": "limit", "text": "c", "regex_label": "binding", "regex_pattern": None, "llm_label": None}]}
        precompute._finalise(data)
        got = [(e["final_label"], e["final_source"], e["agree"]) for e in data["items"]]
        self.assertEqual(got, [("not_current", "regex", False), ("binding", "regex_default", False),
                               ("binding", "regex_default", None)])
        self.assertEqual(data["items"][1]["llm_label"], "not_current")  # kept as review signal


class CacheTests(unittest.TestCase):
    def test_cached_media_are_not_sent_again(self):
        with tempfile.TemporaryDirectory() as tmp:
            cache = Path(tmp) / "creative.json"
            files = precompute.media_files()[:2]
            cache.write_text(json.dumps({f: {"source_sha1": precompute._sha1(precompute.DATASET_DIR / f)}
                                         for f in files}), encoding="utf-8")
            calls = []
            with mock.patch.object(precompute, "CREATIVE_CACHE", cache), \
                    mock.patch.object(precompute, "media_files", lambda: files), \
                    mock.patch.object(precompute, "describe_one", lambda c, r: calls.append(r)), \
                    mock.patch.object(precompute, "_client", lambda: None):
                out = precompute.run_vision(workers=1)
            self.assertEqual(calls, [])
            self.assertEqual(out["described_now"], 0)

    def test_labelled_strings_are_not_sent_again(self):
        with tempfile.TemporaryDirectory() as tmp:
            cache = Path(tmp) / "labels.json"
            strings = [("limit", "The working draft still describes the old unit.")]
            cache.write_text(json.dumps({"items": [{"family": "limit", "text": strings[0][1],
                                                    "llm_label": "binding", "llm_reason": "r"}]}), encoding="utf-8")
            sent = []
            with mock.patch.object(precompute, "LABEL_CACHE", cache), \
                    mock.patch.object(precompute, "unique_strings", lambda: strings), \
                    mock.patch.object(precompute, "classify_batch", lambda *a: sent.append(a) or {}), \
                    mock.patch.object(precompute, "_client", lambda: None):
                out = precompute.run_labels(workers=1)
            self.assertEqual(sent, [])
            self.assertEqual(out["unlabelled"], 0)


if __name__ == "__main__":
    unittest.main()

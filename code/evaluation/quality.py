"""Completeness signals and the per-case quality score (0-100), separate from compliance pass/fail.

Justification is decided per case from the request and the evidence, never by a flat rule:
* a proposed test is justified when the request asks for one (calibrated on the worked examples:
  all 7 samples whose expected rows propose a test say so, e.g. "propose a single opening-shot
  test", "specify a follow-up that can isolate", "controlled test", "two-arm ... test"; the 30
  others do not, and phrases such as "stress-test", "test whether" or "test-mode" are not requests
  for an experiment), or when the request or a current ad-limit note prices a test;
* a creative recommendation is justified when a test is justified (in every worked example the two
  come together: the test is a creative edit) or when the request explicitly asks for a creative edit.
Other deductions come from evidence the case actually has: completed comparisons left unused,
deliveries the request names, funded lines without their secondary evidence.
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field

TEST_ASK = re.compile(
    r"\b(?:propose|draft|sketch|design|specify|recommend|plan|set up|suggest|outline|write)\b[^.]{0,90}?"
    r"\b(?:test|experiment|follow-up|trial)\b(?!-mode)"
    r"|\b(?:controlled|two-arm|split|a/b|future|follow-up|copy|message|messaging|opening(?:-shot)?)\s+(?:test|experiment)\b"
    r"|\bfollow-up that can isolate\b|\btestable sentence\b|\b(?:reserve|run|book|considers?) an? (?:\w+ )?experiment\b"
    # scored-set request families not present in the samples (reviewed by hand, see DECISIONS.md)
    r"|\bhow would you test\b|\bnext test need\b|\ba/b design\b|\btest slot\b|\bprice the [^.]{0,40}?experiment\b",
    re.I)
TEST_CONDITIONAL = re.compile(r"\brecommend a comparison if it addresses the question\b", re.I)
NOT_TEST = re.compile(r"\bstress-test|\btest(?:s|ed)? whether\b|\btest-mode\b", re.I)
CREATIVE_ASK = re.compile(
    r"\b(?:recommend|propose|suggest|draft|write)\b[^.]{0,60}?\b(?:edit|rewrite|new (?:headline|opening|caption|cta|line|sentence)"
    r"|creative change|opening shot)\b"
    r"|\bwhat exact (?:cue|line|message|shot|opening)\b", re.I)

# deduction points (documented in evaluation.md)
P_TEST, P_CREATIVE = 20, 20
P_UNUSED_CMP, MAX_UNUSED_CMP = 10, 20
P_NAMED_NOT_RETRIEVED, P_NAMED_NOT_CITED = 10, 5
P_SECONDARY_UNCITED, MAX_SECONDARY_UNCITED = 5, 10
P_FINDING_THIN = 5
P_WARNING = 5
COMPLIANCE_FAIL_CAP = 40

# FROZEN on 2026-12-12 before any model output existed (no usage.jsonl or spend ledger in runs/), after the
# calibration on the 37 official worked examples (all score 100). Do not tune after seeing model results;
# tests/test_evaluator_quality.py pins these values.
WEIGHTS_VERSION = "2026-12-12.1"
FROZEN_WEIGHTS = {
    "missing_justified_test": P_TEST, "missing_justified_creative": P_CREATIVE, "conditional_request_factor": 0.5,
    "unused_completed_comparison_each": P_UNUSED_CMP, "unused_completed_comparison_max": MAX_UNUSED_CMP,
    "named_delivery_not_retrieved": P_NAMED_NOT_RETRIEVED, "named_delivery_not_cited": P_NAMED_NOT_CITED,
    "funded_line_secondary_uncited_each": P_SECONDARY_UNCITED, "funded_line_secondary_uncited_max": MAX_SECONDARY_UNCITED,
    "analyzed_finding_without_numbers": P_FINDING_THIN, "other_warning_each": P_WARNING,
    "compliance_fail_cap": COMPLIANCE_FAIL_CAP, "abstain_score": 0, "info_notes": 0,
}


@dataclass
class Signals:
    test_justified: bool
    test_reason: str
    creative_justified: bool
    creative_reason: str
    conditional: bool = False      # "recommend a comparison IF it addresses the question": a reasoned decline is valid
    named_deliveries: list[str] = field(default_factory=list)


def signals(question: str, priced_test: bool, named: list[str]) -> Signals:
    m = None
    for hit in TEST_ASK.finditer(question):
        window = question[max(0, hit.start() - 3): hit.end() + 8]
        if not NOT_TEST.search(window):
            m = hit
            break
    if m:
        test, t_reason = True, f'request asks for a test ("{m.group(0)[:70]}")'
    elif TEST_CONDITIONAL.search(question):
        return Signals(True, "request asks for a comparison if it addresses the draft creative question", True,
                       "the comparison would test a creative change", conditional=True, named_deliveries=named)
    elif priced_test:
        test, t_reason = True, "request or a current limit note prices a test"
    else:
        test, t_reason = False, "request does not ask for or price a test"
    c = CREATIVE_ASK.search(question)
    if test:
        creative, c_reason = True, "a creative edit is what the requested test changes"
    elif c:
        creative, c_reason = True, f'request asks for a creative edit ("{c.group(0)[:60]}")'
    else:
        creative, c_reason = False, "request does not ask for a creative change"
    return Signals(test, t_reason, creative, c_reason, named_deliveries=named)


def score(sig: Signals, *, has_test: bool, has_creative: bool, unused_cmp: list[str],
          named_not_retrieved: list[str], named_not_cited: list[str], secondary_uncited: list[str],
          thin_findings: list[str], warnings: list[str], compliance_failed: bool, abstained: bool
          ) -> tuple[int, int, list[tuple[int, str, str]]]:
    """(completeness 0-100, quality 0-100, deductions [(points, category, reason)])."""
    if abstained:
        return 0, 0, [(100, "abstain", "no plan: abstain row")]
    d: list[tuple[int, str, str]] = []
    scale = 0.5 if sig.conditional else 1.0
    tag = " (conditional request: half weight)" if sig.conditional else ""
    if sig.test_justified and not has_test:
        d.append((int(P_TEST * scale), "completeness", f"missing proposed test: {sig.test_reason}{tag}"))
    if sig.creative_justified and not has_creative:
        d.append((int(P_CREATIVE * scale), "completeness", f"missing creative recommendation: {sig.creative_reason}{tag}"))
    if unused_cmp:
        d.append((min(MAX_UNUSED_CMP, P_UNUSED_CMP * len(unused_cmp)), "completeness",
                  f"completed comparisons not used: {', '.join(unused_cmp)}"))
    for n in named_not_retrieved:
        d.append((P_NAMED_NOT_RETRIEVED, "completeness", f"named delivery {n} never retrieved"))
    for n in named_not_cited:
        d.append((P_NAMED_NOT_CITED, "completeness", f"named delivery {n} retrieved but not cited"))
    if secondary_uncited:
        d.append((min(MAX_SECONDARY_UNCITED, P_SECONDARY_UNCITED * len(secondary_uncited)), "evidence",
                  f"funded lines without a cited secondary report: {', '.join(secondary_uncited)}"))
    for f in thin_findings:
        d.append((P_FINDING_THIN, "reasoning", f"analyzed comparison {f}: finding gives no arm-level numbers"))
    for w in warnings:
        d.append((P_WARNING, "warning", w))
    completeness = max(0, 100 - sum(p for p, cat, _ in d if cat == "completeness"))
    quality = max(0, 100 - sum(p for p, _, _ in d))
    if compliance_failed:
        quality = min(quality, COMPLIANCE_FAIL_CAP)
        d.append((0, "compliance", f"quality capped at {COMPLIANCE_FAIL_CAP} because a compliance check failed"))
    return completeness, quality, d

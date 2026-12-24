# Evaluation report

## Current result and historical result

- **Current (this evaluator): 500 PASS, 0 FAIL; mean quality 99.66.**
- Historical (original evaluator, frozen with the agent code, `evaluation/results.json`): 498 PASS, 2 FAIL; mean quality 99.42.
- Cases that differ: 2: case_303 FAIL 40 -> PASS 100; case_513 FAIL 40 -> PASS 100.
- The run's rows are the same in both; only the evaluator differs (see "Evaluator defect corrected after the final run" below).

Run evaluated: `f-luna-scored`. Cases: **500**. The evaluator is separate from the run-time verifier: it re-reads the submitted rows, the per-case traces and the raw dataset, and recomputes metrics at the cutoff, eligibility, caps, the secondary limit, test cost and budget arithmetic with its own code.

Evidence, Reasoning and Decision verdicts and the quality score are **deterministic**: they check retrieval, citations, arithmetic, limits and completeness against the data. A deterministic Reasoning pass shows that claims are traceable and numbers are correct; it is **not** proof that creative claims follow from the evidence or that a proposed test answers the client's question. Those semantic questions are answered only by the optional model judge, reported separately as "Model-judged (semantic)".

Semantic model judge: **disabled** (no case was model-judged).

## Overall

| Verdict (compliance) | Cases |
|---|---:|
| PASS | 500 |
| FAIL | 0 |
| ABSTAIN | 0 |
| MISSING | 0 |

| Dimension | pass | fail | n/a |
|---|---:|---:|---:|
| Evidence | 500 | 0 | 0 |
| Reasoning | 500 | 0 | 0 |
| Decision | 500 | 0 | 0 |

### Quality score (0-100, separate from compliance)

Mean quality 99.7; median 100; mean completeness 99.7.

| Quality band | Cases |
|---|---:|
| 0-59 | 0 |
| 60-79 | 0 |
| 80-89 | 8 |
| 90-99 | 1 |
| 100 | 491 |

Most frequent deductions: missing proposed test (6), missing creative recommendation (3)

Deduction weights (version 2026-12-12.1, frozen): missing_justified_test 20, missing_justified_creative 20, conditional_request_factor 0.5, unused_completed_comparison_each 10, unused_completed_comparison_max 20, named_delivery_not_retrieved 10, named_delivery_not_cited 5, funded_line_secondary_uncited_each 5, funded_line_secondary_uncited_max 10, analyzed_finding_without_numbers 5, other_warning_each 5, compliance_fail_cap 40, abstain_score 0, info_notes 0. Warnings deduct; informational notes (e.g. rationale_covers_limit) do not.

### How rows were produced

| Path | Cases |
|---|---:|
| model | 449 |
| model_retry | 50 |
| fallback | 1 |

- Fallback rows: 1; abstentions: 0; internal errors flagged: 0.
- Safety-system refusals (deterministic fallback, request not retried): 0.

### Output file

- Header, case id coverage and uniqueness: OK.

### Compliance

| Check | Passing |
|---|---:|
| Budget arithmetic (allocated + unallocated = budget, no overspend) | 500/500 |
| Allocation validity: eligible scopes only | 500/500 |
| Allocation validity: scope caps and binding ad limits | 500/500 |
| Secondary limit met on every funded line | 500/500 |
| Case constraints respected (cases with constraints) | 273/273 |
| Evidence ids exist, belong to the case, on or before the cutoff | 500/500 / 500/500 |
| Claims cite ids the agent retrieved | 500/500 |
| Numbers trace to retrieved values or one calculation | 500/500 |
| Metrics match independent recomputation | 500/500 |
| Proposed test design (arms, held fixed, decision rule) | 150/150 |
| Proposed test cost and timing (where priced) | 18/18 |

## Comparison with baseline

Baseline: `baseline`; cases compared: 500.

| Dimension | improved | same | worse |
|---|---:|---:|---:|
| evidence | 500 | 0 | 0 |
| reasoning | 500 | 0 | 0 |
| decision | 500 | 0 | 0 |
| completeness | 500 | 0 | 0 |
| quality | 500 | 0 | 0 |

Mean quality change: +99.7 points.

## Sample-match scoring (37 worked examples)

| Measure | Match |
|---|---:|
| Allocations (exact ad, scope and amount) | 37/37 |
| Unallocated budget | 37/37 |
| Decision metrics (status, value to the cent, meets_limit) | 270/270 |
| Analyzed comparison ids | 37/37 |
| Proposed test present when expected | 34/37 |
| Test fits_budget agrees (where priced) | 2/2 |
| Evidence recall (mean share of expected source ids cited) | 39.5% |
| Evaluator verdict PASS | 37/37 |
| Mean quality score | 100.0 |

## Quality-score calibration on the official worked examples

The 37 official answers in `sample_output.csv`, scored as if they were a run (reference mode: retrieval and ledger checks are not applicable because no trace exists; every other check applies). Quality weights version `2026-12-12.1`, frozen before any model output existed.

Verdicts: {'PASS': 37}. Quality: mean 100.0, min 100, max 100, scoring 100: 37/37.


Weights: missing_justified_test 20, missing_justified_creative 20, conditional_request_factor 0.5, unused_completed_comparison_each 10, unused_completed_comparison_max 20, named_delivery_not_retrieved 10, named_delivery_not_cited 5, funded_line_secondary_uncited_each 5, funded_line_secondary_uncited_max 10, analyzed_finding_without_numbers 5, other_warning_each 5, compliance_fail_cap 40, abstain_score 0, info_notes 0

## Request-text constraints

Parsed from the request text by the evaluator itself (evaluation/request_constraints.py), so rows are checked whether or not the agent extracted the constraint. A violation fails the Decision dimension; it does not change the quality score.

| Constraint | cases with it | violated |
|---|---:|---:|
| shared_cap | 18 | 0 |
| at_most_one | 20 | 0 |
| stated_amount | 132 | 0 |

Request templates not checked deterministically (not allocation caps): reference extract (57), conditional follow-up test (20), reserve one creative (2), fixed booking options bought at most once (2), worst-case secondary rate before spending (2).

## Known limitations

- **Ceiling effect of the deterministic quality score.** In this run 491 of 500 scored cases reach 100 (mean 99.7). The deterministic no-LLM baseline (`runs/stepb-nollm-scored2`, saved in `code/evaluation/baseline/`) scores a mean quality of 91.9 with 332 of 500 cases at 100. The score measures completeness (justified tests and creative recommendations present, comparisons used, named deliveries cited) and traceability; once those are present it has little room left to show improvement, and it **cannot distinguish a templated fallback rationale from a genuinely well-reasoned, case-specific explanation**, judge whether creative claims follow from the evidence, or tell whether a proposed test answers the client's question.
- **Semantic quality is only measured by the optional model judge.** Judge in this report: disabled; cases model-judged: 0. The Step D proposal (PLAN_orchestrator.md section 12) is to judge a fixed, stratified sample of 20 cases (code/evaluation/judge_sample.json, chosen from the baseline before any agent output existed) in both the baseline and the agent run with gpt-6-luna, assessing rationale, creative claims and proposed tests. Judge results are reported separately and never change deterministic verdicts or scores.
- **Self-evaluation bias in the semantic judge.** The judge model (gpt-6-luna) is the model that wrote the agent run, and models can favour their own style of output. The judge therefore scores both runs blind (evaluation/blind_judge.py: items from both runs shuffled under opaque ids, provenance notes removed, the run mapping kept in a separate file and joined only after scoring). Blinding hides the label, not the writing style, so a judged advantage for the agent run may be overstated.
- **Pattern-based justification.** Whether a test or creative recommendation is justified is decided from the request wording; it agrees with all 37 worked examples, but the extra scored-set request families rest on a manual review rather than worked examples.
- **Reference check for the objective.** The objective check compares the plan with the deterministic allocator's ranking; a shared error in that ranking would not be caught here (the allocator itself is validated on the 37 worked examples, 37/37).
- **Weights are fixed.** Deduction weights are version-frozen before any model output (DECISIONS.md) and are not tuned on model results; their point values remain a judgement.

### Evaluator findings that changed the agent

- Rounding: the evaluator showed that every tie in the worked examples rounds to the even cent; the agent rounded half up. Fixed in the agent (12 of 500 scored rows changed, no allocations).
- Verifier gap: the evaluator required each funded line to cite its own delivery or report records, but the run-time verifier did not, so a model row could pass verification and fail evaluation. The verifier now enforces the rule (a model gets it as retry feedback); deterministic rows were unchanged.

### Evaluator defect corrected after the final run

- Media-path parsing: six ads list several image files in media_path separated by newlines. The agent's tools split on lines, but the evaluator split on ";" only, so citations of individual images the agent had inspected were reported as unknown ids and unsupported creative claims. In the final scored run this failed case_303 (refs_exist, creative_claims_supported) and case_513 (creative_claims_supported). The evaluator now accepts newline, CRLF, semicolon and mixed lists (evaluation/checks.py media_paths). Only evaluator code changed; the agent code and every output row are byte-identical to the frozen run, and the evaluation made with the frozen evaluator is kept beside this one (evaluation/ vs evaluation-corrected/).

## Per-case verdicts

### case_36: PASS · quality 100 · completeness 100

- Steps: get_request → get_brief → get_scopes → get_ab_tests → query_performance → query_performance(error)×2 → set_constraints → run_allocator → query_performance → plan submitted by model
- **Evidence: pass** (deterministic): brief for campaign_02 was retrieved; 9 evidence references; all cited ids exist in the data; all cited records belong to this case or its campaign's peer benchmarks; all dated citations are on or before 2026-12-16; no record after the cutoff was retrieved; all 1 eligible scopes reviewed; every funded line cites its own delivery records; deliveries named in the request were retrieved
- **Reasoning: pass** (deterministic): 2 decision metrics match an independent recomputation at the cutoff; every funded line has a decision metric; no element credited from a multi-change comparison; all completed comparisons were analyzed; all 9 cited ids were returned by the agent's tools; every reported number is a retrieved value or one calculation step from two of them; rationale addresses the secondary limit
- **Decision: pass** (deterministic): allocated 125 + unallocated 0 = budget 125; all funded scopes are the case's eligible scopes; scope caps and binding ad limits respected; every funded line has confirmed outcomes and meets late_gift_fulfillment_rate <= 6%; 1 request-text constraints respected: stated_amount; plan matches the reference ranking for net_value
- Model-judged (semantic): not judged.

### case_37: PASS · quality 100 · completeness 100

- Steps: get_request → get_brief → get_scopes → get_ab_tests → query_performance×5 → inspect_creative×2 → set_constraints → run_allocator → query_performance×2 → plan submitted by model
- **Evidence: pass** (deterministic): brief for campaign_21 was retrieved; 10 evidence references; all cited ids exist in the data; all cited records belong to this case or its campaign's peer benchmarks; all dated citations are on or before 2026-10-15; no record after the cutoff was retrieved; all 2 eligible scopes reviewed; every funded line cites its own delivery records; deliveries named in the request were retrieved
- **Reasoning: pass** (deterministic): 3 decision metrics match an independent recomputation at the cutoff; every funded line has a decision metric; no element credited from a multi-change comparison; all completed comparisons were analyzed; all 10 cited ids were returned by the agent's tools; every reported number is a retrieved value or one calculation step from two of them; rationale addresses the secondary limit
- **Decision: pass** (deterministic): allocated 100 + unallocated 30 = budget 130; all funded scopes are the case's eligible scopes; scope caps and binding ad limits respected; every funded line has confirmed outcomes and meets seven_day_uninstall_rate <= 10%; plan matches the reference ranking for cost_per_outcome
- Model-judged (semantic): not judged.

### case_38: PASS · quality 100 · completeness 100

- Steps: get_request → get_brief → get_scopes → get_ab_tests → set_constraints → query_performance → inspect_creative×2 → run_allocator → query_performance → plan submitted by model
- **Evidence: pass** (deterministic): brief for campaign_15 was retrieved; 6 evidence references; all cited ids exist in the data; all cited records belong to this case or its campaign's peer benchmarks; all dated citations are on or before 2026-12-20; no record after the cutoff was retrieved; all 1 eligible scopes reviewed; every funded line cites its own delivery records; deliveries named in the request were retrieved
- **Reasoning: pass** (deterministic): 2 decision metrics match an independent recomputation at the cutoff; every funded line has a decision metric; no element credited from a multi-change comparison; all completed comparisons were analyzed; all 6 cited ids were returned by the agent's tools; every reported number is a retrieved value or one calculation step from two of them; rationale addresses the secondary limit
- **Decision: pass** (deterministic): allocated 145 + unallocated 0 = budget 145; all funded scopes are the case's eligible scopes; scope caps and binding ad limits respected; every funded line has confirmed outcomes and meets stock_related_cancellation_rate <= 8%; 1 request-text constraints respected: stated_amount; all 1 accepted constraints quote the request or a current limit note; 1 case constraints respected; plan matches the re
- Model-judged (semantic): not judged.

### case_41: PASS · quality 100 · completeness 100

- Steps: get_request → get_brief → get_scopes → get_ab_tests → query_performance×4 → inspect_creative×3 → set_constraints → run_allocator → query_performance → plan submitted by model
- **Evidence: pass** (deterministic): brief for campaign_04 was retrieved; 6 evidence references; all cited ids exist in the data; all cited records belong to this case or its campaign's peer benchmarks; all dated citations are on or before 2026-12-12; no record after the cutoff was retrieved; all 1 eligible scopes reviewed; every funded line cites its own delivery records; deliveries named in the request were retrieved
- **Reasoning: pass** (deterministic): 2 decision metrics match an independent recomputation at the cutoff; every funded line has a decision metric; 1 analyzed comparisons are the case's own and complete by the cutoff; no element credited from a multi-change comparison; all completed comparisons were analyzed; 1 creative recommendations backed by retrieved evidence; all 8 cited ids were returned by the agent's tools; every reported num
- **Decision: pass** (deterministic): allocated 135 + unallocated 0 = budget 135; all funded scopes are the case's eligible scopes; scope caps and binding ad limits respected; every funded line has confirmed outcomes and meets rejected_eligible_area_claim_rate <= 8%; plan matches the reference ranking for cost_per_outcome
- Model-judged (semantic): not judged.

### case_43: PASS · quality 100 · completeness 100

- Steps: get_request → get_brief → get_scopes → get_ab_tests → query_performance → inspect_creative×2 → set_constraints×2 → run_allocator → query_performance → plan submitted by model
- **Evidence: pass** (deterministic): brief for campaign_09 was retrieved; 10 evidence references; all cited ids exist in the data; all cited records belong to this case or its campaign's peer benchmarks; all dated citations are on or before 2026-03-24; no record after the cutoff was retrieved; all 1 eligible scopes reviewed; every funded line cites its own delivery records; deliveries named in the request were retrieved
- **Reasoning: pass** (deterministic): 2 decision metrics match an independent recomputation at the cutoff; every funded line has a decision metric; no element credited from a multi-change comparison; all completed comparisons were analyzed; all 10 cited ids were returned by the agent's tools; every reported number is a retrieved value or one calculation step from two of them; rationale addresses the secondary limit
- **Decision: pass** (deterministic): allocated 160 + unallocated 0 = budget 160; all funded scopes are the case's eligible scopes; scope caps and binding ad limits respected; every funded line has confirmed outcomes and meets eligible_fold8_return_rate <= 10%; 1 request-text constraints respected: stated_amount; all 1 accepted constraints quote the request or a current limit note; 1 case constraints respected; plan matches the refere
- Model-judged (semantic): not judged.

### case_44: PASS · quality 100 · completeness 100

- Steps: get_request → get_brief → get_scopes → get_ab_tests → query_performance → run_allocator → query_performance → plan submitted by model
- **Evidence: pass** (deterministic): brief for campaign_11 was retrieved; 8 evidence references; all cited ids exist in the data; all cited records belong to this case or its campaign's peer benchmarks; all dated citations are on or before 2026-12-16; no record after the cutoff was retrieved; all 1 eligible scopes reviewed; every funded line cites its own delivery records; deliveries named in the request were retrieved
- **Reasoning: pass** (deterministic): 2 decision metrics match an independent recomputation at the cutoff; every funded line has a decision metric; no element credited from a multi-change comparison; all completed comparisons were analyzed; all 8 cited ids were returned by the agent's tools; every reported number is a retrieved value or one calculation step from two of them; rationale addresses the secondary limit
- **Decision: pass** (deterministic): allocated 125 + unallocated 0 = budget 125; all funded scopes are the case's eligible scopes; scope caps and binding ad limits respected; every funded line has confirmed outcomes and meets late_gift_delivery_rate <= 8%; 1 request-text constraints respected: stated_amount; plan matches the reference ranking for net_value
- Model-judged (semantic): not judged.

### case_46: PASS · quality 100 · completeness 100

- Steps: get_request → get_brief → get_scopes → get_ab_tests → query_performance×4 → set_constraints → run_allocator → query_performance → plan submitted by model
- **Evidence: pass** (deterministic): brief for campaign_13 was retrieved; 8 evidence references; all cited ids exist in the data; all cited records belong to this case or its campaign's peer benchmarks; all dated citations are on or before 2026-04-11; no record after the cutoff was retrieved; all 1 eligible scopes reviewed; every funded line cites its own delivery records; deliveries named in the request were retrieved
- **Reasoning: pass** (deterministic): 2 decision metrics match an independent recomputation at the cutoff; every funded line has a decision metric; no element credited from a multi-change comparison; all completed comparisons were analyzed; all 8 cited ids were returned by the agent's tools; every reported number is a retrieved value or one calculation step from two of them; rationale addresses the secondary limit
- **Decision: pass** (deterministic): allocated 135 + unallocated 0 = budget 135; all funded scopes are the case's eligible scopes; scope caps and binding ad limits respected; every funded line has confirmed outcomes and meets two_channel_publication_failure_rate <= 12%; all 1 accepted constraints quote the request or a current limit note; 1 case constraints respected; plan matches the reference ranking for cost_per_outcome
- Model-judged (semantic): not judged.

### case_47: PASS · quality 100 · completeness 100

- Steps: get_request → get_brief → get_scopes → get_ab_tests → query_performance×4 → inspect_creative×3 → set_constraints → run_allocator → query_performance → plan submitted by model
- **Evidence: pass** (deterministic): brief for campaign_13 was retrieved; 7 evidence references; all cited ids exist in the data; all cited records belong to this case or its campaign's peer benchmarks; all dated citations are on or before 2026-04-10; no record after the cutoff was retrieved; all 1 eligible scopes reviewed; every funded line cites its own delivery records; deliveries named in the request were retrieved
- **Reasoning: pass** (deterministic): 2 decision metrics match an independent recomputation at the cutoff; every funded line has a decision metric; 1 analyzed comparisons are the case's own and complete by the cutoff; no element credited from a multi-change comparison; all completed comparisons were analyzed; 1 creative recommendations backed by retrieved evidence; all 9 cited ids were returned by the agent's tools; every reported num
- **Decision: pass** (deterministic): allocated 135 + unallocated 0 = budget 135; all funded scopes are the case's eligible scopes; scope caps and binding ad limits respected; every funded line has confirmed outcomes and meets two_channel_publication_failure_rate <= 12%; plan matches the reference ranking for cost_per_outcome
- Model-judged (semantic): not judged.

### case_48: PASS · quality 100 · completeness 100

- Steps: get_request → get_brief → get_scopes → get_ab_tests → query_performance×4 → inspect_creative×3 → set_constraints → run_allocator → query_performance → plan submitted by model
- **Evidence: pass** (deterministic): brief for campaign_12 was retrieved; 7 evidence references; all cited ids exist in the data; all cited records belong to this case or its campaign's peer benchmarks; all dated citations are on or before 2026-01-16; no record after the cutoff was retrieved; all 1 eligible scopes reviewed; every funded line cites its own delivery records; deliveries named in the request were retrieved
- **Reasoning: pass** (deterministic): 2 decision metrics match an independent recomputation at the cutoff; every funded line has a decision metric; 1 analyzed comparisons are the case's own and complete by the cutoff; no element credited from a multi-change comparison; all completed comparisons were analyzed; 1 creative recommendations backed by retrieved evidence; all 9 cited ids were returned by the agent's tools; every reported num
- **Decision: pass** (deterministic): allocated 130 + unallocated 0 = budget 130; all funded scopes are the case's eligible scopes; scope caps and binding ad limits respected; every funded line has confirmed outcomes and meets qualified_demo_no_show_rate <= 20%; plan matches the reference ranking for cost_per_outcome
- Model-judged (semantic): not judged.

### case_49: PASS · quality 100 · completeness 100

- Steps: get_request → get_brief → get_scopes → get_ab_tests → query_performance×2 → set_constraints → run_allocator → query_performance×2 → plan submitted by model
- **Evidence: pass** (deterministic): brief for campaign_16 was retrieved; 8 evidence references; all cited ids exist in the data; all cited records belong to this case or its campaign's peer benchmarks; all dated citations are on or before 2026-05-22; no record after the cutoff was retrieved; all 2 eligible scopes reviewed; every funded line cites its own delivery records; deliveries named in the request were retrieved
- **Reasoning: pass** (deterministic): 2 decision metrics match an independent recomputation at the cutoff; every funded line has a decision metric; no element credited from a multi-change comparison; all completed comparisons were analyzed; all 8 cited ids were returned by the agent's tools; every reported number is a retrieved value or one calculation step from two of them; rationale addresses the secondary limit
- **Decision: pass** (deterministic): allocated 150 + unallocated 0 = budget 150; all funded scopes are the case's eligible scopes; scope caps and binding ad limits respected; every funded line has confirmed outcomes and meets invalid_campaign_code_rate <= 10%; plan matches the reference ranking for cost_per_outcome
- Model-judged (semantic): not judged.

### case_50: PASS · quality 100 · completeness 100

- Steps: get_request → get_brief → get_scopes → get_ab_tests → set_constraints → run_allocator → estimate_test_cost → query_performance×2 → plan submitted by model
- **Evidence: pass** (deterministic): brief for campaign_01 was retrieved; 8 evidence references; all cited ids exist in the data; all cited records belong to this case or its campaign's peer benchmarks; all dated citations are on or before 2026-01-27; no record after the cutoff was retrieved; all 2 eligible scopes reviewed; every funded line cites its own delivery records; deliveries named in the request were retrieved
- **Reasoning: pass** (deterministic): 3 decision metrics match an independent recomputation at the cutoff; every funded line has a decision metric; no element credited from a multi-change comparison; all completed comparisons were analyzed; proposed test cost and timing check out against the request; proposed tests name their arms, what is held fixed and a decision rule; 1 creative recommendations backed by retrieved evidence; all 8 c
- **Decision: pass** (deterministic): allocated 115 + unallocated 51 = budget 166; all funded scopes are the case's eligible scopes; scope caps and binding ad limits respected; every funded line has confirmed outcomes and meets kit_eligibility_rejection_rate <= 12%; plan matches the reference ranking for cost_per_outcome
- Model-judged (semantic): not judged.

### case_52: PASS · quality 100 · completeness 100

- Steps: get_request → get_brief → get_scopes → get_ab_tests → query_performance×4 → inspect_creative×2 → get_video_segments×2 → set_constraints → run_allocator → query_performance → plan submitted by model
- **Evidence: pass** (deterministic): brief for campaign_16 was retrieved; 13 evidence references; all cited ids exist in the data; all cited records belong to this case or its campaign's peer benchmarks; all dated citations are on or before 2026-05-22; no record after the cutoff was retrieved; all 1 eligible scopes reviewed; every funded line cites its own delivery records; deliveries named in the request were retrieved
- **Reasoning: pass** (deterministic): 2 decision metrics match an independent recomputation at the cutoff; every funded line has a decision metric; 1 analyzed comparisons are the case's own and complete by the cutoff; no element credited from a multi-change comparison; all completed comparisons were analyzed; 2 creative recommendations backed by retrieved evidence; all 16 cited ids were returned by the agent's tools; every reported nu
- **Decision: pass** (deterministic): allocated 150 + unallocated 0 = budget 150; all funded scopes are the case's eligible scopes; scope caps and binding ad limits respected; every funded line has confirmed outcomes and meets invalid_campaign_code_rate <= 10%; all 1 accepted constraints quote the request or a current limit note; 1 case constraints respected; plan matches the reference ranking for cost_per_outcome
- Model-judged (semantic): not judged.

### case_54: PASS · quality 100 · completeness 100

- Steps: get_request → get_brief → get_scopes → get_ab_tests → query_performance → inspect_creative×2 → set_constraints → run_allocator → query_performance → plan submitted by model
- **Evidence: pass** (deterministic): brief for campaign_09 was retrieved; 7 evidence references; all cited ids exist in the data; all cited records belong to this case or its campaign's peer benchmarks; all dated citations are on or before 2026-03-26; no record after the cutoff was retrieved; all 1 eligible scopes reviewed; every funded line cites its own delivery records; deliveries named in the request were retrieved
- **Reasoning: pass** (deterministic): 2 decision metrics match an independent recomputation at the cutoff; every funded line has a decision metric; no element credited from a multi-change comparison; all completed comparisons were analyzed; all 7 cited ids were returned by the agent's tools; every reported number is a retrieved value or one calculation step from two of them; rationale addresses the secondary limit
- **Decision: pass** (deterministic): allocated 150 + unallocated 10 = budget 160; all funded scopes are the case's eligible scopes; scope caps and binding ad limits respected; every funded line has confirmed outcomes and meets eligible_fold8_return_rate <= 10%; 1 request-text constraints respected: at_most_one; all 1 accepted constraints quote the request or a current limit note; 1 case constraints respected; plan matches the referen
- Model-judged (semantic): not judged.

### case_55: PASS · quality 100 · completeness 100

- Steps: get_request → get_brief → get_scopes → get_ab_tests → query_performance×2 → inspect_creative×2 → set_constraints → run_allocator → query_performance → plan submitted by model
- **Evidence: pass** (deterministic): brief for campaign_10 was retrieved; 8 evidence references; all cited ids exist in the data; all cited records belong to this case or its campaign's peer benchmarks; all dated citations are on or before 2026-08-19; no record after the cutoff was retrieved; all 1 eligible scopes reviewed; every funded line cites its own delivery records; deliveries named in the request were retrieved
- **Reasoning: pass** (deterministic): 2 decision metrics match an independent recomputation at the cutoff; every funded line has a decision metric; no element credited from a multi-change comparison; all completed comparisons were analyzed; proposed tests name their arms, what is held fixed and a decision rule; 1 creative recommendations backed by retrieved evidence; all 9 cited ids were returned by the agent's tools; every reported n
- **Decision: pass** (deterministic): allocated 60 + unallocated 60 = budget 120; all funded scopes are the case's eligible scopes; scope caps and binding ad limits respected; every funded line has confirmed outcomes and meets failed_guide_delivery_rate <= 8%; plan matches the reference ranking for cost_per_outcome
- Model-judged (semantic): not judged.

### case_57: PASS · quality 100 · completeness 100

- Steps: get_request → get_brief → get_scopes → get_ab_tests → query_performance×2 → set_constraints → run_allocator → query_performance → plan submitted by model
- **Evidence: pass** (deterministic): brief for campaign_06 was retrieved; 9 evidence references; all cited ids exist in the data; all cited records belong to this case or its campaign's peer benchmarks; all dated citations are on or before 2026-03-15; no record after the cutoff was retrieved; all 1 eligible scopes reviewed; every funded line cites its own delivery records; deliveries named in the request were retrieved
- **Reasoning: pass** (deterministic): 2 decision metrics match an independent recomputation at the cutoff; every funded line has a decision metric; no element credited from a multi-change comparison; all completed comparisons were analyzed; all 9 cited ids were returned by the agent's tools; every reported number is a retrieved value or one calculation step from two of them; rationale addresses the secondary limit
- **Decision: pass** (deterministic): allocated 145 + unallocated 0 = budget 145; all funded scopes are the case's eligible scopes; scope caps and binding ad limits respected; every funded line has confirmed outcomes and meets number_transfer_failure_rate <= 10%; all 1 accepted constraints quote the request or a current limit note; 1 case constraints respected; plan matches the reference ranking for cost_per_outcome
- Model-judged (semantic): not judged.

### case_58: PASS · quality 100 · completeness 100

- Steps: get_request → get_brief → get_scopes → get_ab_tests → query_performance×4 → inspect_creative×2 → set_constraints → run_allocator → query_performance → plan submitted by model
- **Evidence: pass** (deterministic): brief for campaign_28 was retrieved; 14 evidence references; all cited ids exist in the data; all cited records belong to this case or its campaign's peer benchmarks; all dated citations are on or before 2026-08-28; no record after the cutoff was retrieved; all 1 eligible scopes reviewed; every funded line cites its own delivery records; deliveries named in the request were retrieved
- **Reasoning: pass** (deterministic): 2 decision metrics match an independent recomputation at the cutoff; every funded line has a decision metric; 1 analyzed comparisons are the case's own and complete by the cutoff; no element credited from a multi-change comparison; all completed comparisons were analyzed; 1 creative recommendations backed by retrieved evidence; all 16 cited ids were returned by the agent's tools; every reported nu
- **Decision: pass** (deterministic): allocated 120 + unallocated 0 = budget 120; all funded scopes are the case's eligible scopes; scope caps and binding ad limits respected; every funded line has confirmed outcomes and meets first_sandbox_publish_failure_rate <= 10%; all 3 accepted constraints quote the request or a current limit note; 3 case constraints respected; plan matches the reference ranking for cost_per_outcome
- Model-judged (semantic): not judged.

### case_59: PASS · quality 100 · completeness 100

- Steps: get_request → get_brief → get_scopes → get_ab_tests → query_performance → inspect_creative×2 → set_constraints → run_allocator → query_performance → plan submitted by model
- **Evidence: pass** (deterministic): brief for campaign_22 was retrieved; 9 evidence references; all cited ids exist in the data; all cited records belong to this case or its campaign's peer benchmarks; all dated citations are on or before 2026-07-24; no record after the cutoff was retrieved; all 1 eligible scopes reviewed; every funded line cites its own delivery records; deliveries named in the request were retrieved
- **Reasoning: pass** (deterministic): 2 decision metrics match an independent recomputation at the cutoff; every funded line has a decision metric; no element credited from a multi-change comparison; all completed comparisons were analyzed; all 9 cited ids were returned by the agent's tools; every reported number is a retrieved value or one calculation step from two of them; rationale addresses the secondary limit
- **Decision: pass** (deterministic): allocated 135 + unallocated 0 = budget 135; all funded scopes are the case's eligible scopes; scope caps and binding ad limits respected; every funded line has confirmed outcomes and meets paid_pickup_cancellation_rate <= 8%; 1 request-text constraints respected: at_most_one; all 3 accepted constraints quote the request or a current limit note; 3 case constraints respected; plan matches the refere
- Model-judged (semantic): not judged.

### case_60: PASS · quality 100 · completeness 100

- Steps: get_request → get_brief → get_scopes → get_ab_tests → query_performance×2 → inspect_creative×2 → set_constraints → run_allocator → query_performance×2 → plan submitted by model
- **Evidence: pass** (deterministic): brief for campaign_16 was retrieved; 9 evidence references; all cited ids exist in the data; all cited records belong to this case or its campaign's peer benchmarks; all dated citations are on or before 2026-05-23; no record after the cutoff was retrieved; all 2 eligible scopes reviewed; every funded line cites its own delivery records; deliveries named in the request were retrieved
- **Reasoning: pass** (deterministic): 2 decision metrics match an independent recomputation at the cutoff; every funded line has a decision metric; no element credited from a multi-change comparison; all completed comparisons were analyzed; all 9 cited ids were returned by the agent's tools; every reported number is a retrieved value or one calculation step from two of them; rationale addresses the secondary limit
- **Decision: pass** (deterministic): allocated 150 + unallocated 0 = budget 150; all funded scopes are the case's eligible scopes; scope caps and binding ad limits respected; every funded line has confirmed outcomes and meets invalid_campaign_code_rate <= 10%; 1 request-text constraints respected: stated_amount; plan matches the reference ranking for cost_per_outcome
- Model-judged (semantic): not judged.

### case_61: PASS · quality 100 · completeness 100

- Steps: get_request → get_brief → get_scopes → get_ab_tests → query_performance×2 → inspect_creative×3 → set_constraints → run_allocator → query_performance → plan submitted by model
- **Evidence: pass** (deterministic): brief for campaign_14 was retrieved; 10 evidence references; all cited ids exist in the data; all cited records belong to this case or its campaign's peer benchmarks; all dated citations are on or before 2026-09-17; no record after the cutoff was retrieved; all 1 eligible scopes reviewed; every funded line cites its own delivery records; deliveries named in the request were retrieved
- **Reasoning: pass** (deterministic): 2 decision metrics match an independent recomputation at the cutoff; every funded line has a decision metric; no element credited from a multi-change comparison; all completed comparisons were analyzed; proposed tests name their arms, what is held fixed and a decision rule; 1 creative recommendations backed by retrieved evidence; all 11 cited ids were returned by the agent's tools; every reported 
- **Decision: pass** (deterministic): allocated 140 + unallocated 0 = budget 140; all funded scopes are the case's eligible scopes; scope caps and binding ad limits respected; every funded line has confirmed outcomes and meets install_eligibility_rejection_rate <= 5%; all 1 accepted constraints quote the request or a current limit note; 1 case constraints respected; plan departs from the unconstrained reference because of c1:require_c
- Model-judged (semantic): not judged.

### case_62: PASS · quality 100 · completeness 100

- Steps: get_request → get_brief → get_scopes → get_ab_tests → query_performance×2 → set_constraints → run_allocator → query_performance×2 → plan submitted by model
- **Evidence: pass** (deterministic): brief for campaign_29 was retrieved; 8 evidence references; all cited ids exist in the data; all cited records belong to this case or its campaign's peer benchmarks; all dated citations are on or before 2026-10-07; no record after the cutoff was retrieved; all 2 eligible scopes reviewed; every funded line cites its own delivery records; deliveries named in the request were retrieved
- **Reasoning: pass** (deterministic): 2 decision metrics match an independent recomputation at the cutoff; every funded line has a decision metric; no element credited from a multi-change comparison; all completed comparisons were analyzed; all 8 cited ids were returned by the agent's tools; every reported number is a retrieved value or one calculation step from two of them; rationale addresses the secondary limit
- **Decision: pass** (deterministic): allocated 62 + unallocated 63 = budget 125; all funded scopes are the case's eligible scopes; scope caps and binding ad limits respected; every funded line has confirmed outcomes and meets first_exercise_test_failure_rate <= 12%; all 2 accepted constraints quote the request or a current limit note; 2 case constraints respected; plan matches the reference ranking for cost_per_outcome
- Model-judged (semantic): not judged.

### case_63: PASS · quality 100 · completeness 100

- Steps: get_request → get_brief → get_scopes → get_ab_tests → query_performance → inspect_creative×2 → set_constraints → run_allocator → query_performance → plan submitted by model
- **Evidence: pass** (deterministic): brief for campaign_06 was retrieved; 7 evidence references; all cited ids exist in the data; all cited records belong to this case or its campaign's peer benchmarks; all dated citations are on or before 2026-03-13; no record after the cutoff was retrieved; all 1 eligible scopes reviewed; every funded line cites its own delivery records; deliveries named in the request were retrieved
- **Reasoning: pass** (deterministic): 2 decision metrics match an independent recomputation at the cutoff; every funded line has a decision metric; no element credited from a multi-change comparison; all completed comparisons were analyzed; all 7 cited ids were returned by the agent's tools; every reported number is a retrieved value or one calculation step from two of them; rationale addresses the secondary limit
- **Decision: pass** (deterministic): allocated 131 + unallocated 14 = budget 145; all funded scopes are the case's eligible scopes; scope caps and binding ad limits respected; every funded line has confirmed outcomes and meets number_transfer_failure_rate <= 10%; 1 request-text constraints respected: at_most_one; all 3 accepted constraints quote the request or a current limit note; 3 case constraints respected; plan matches the refer
- Model-judged (semantic): not judged.

### case_64: PASS · quality 100 · completeness 100

- Steps: get_request → get_brief → get_scopes → get_ab_tests → query_performance×2 → inspect_creative×3 → set_constraints → run_allocator → query_performance → plan submitted by model
- **Evidence: pass** (deterministic): brief for campaign_28 was retrieved; 6 evidence references; all cited ids exist in the data; all cited records belong to this case or its campaign's peer benchmarks; all dated citations are on or before 2026-08-27; no record after the cutoff was retrieved; all 1 eligible scopes reviewed; every funded line cites its own delivery records; deliveries named in the request were retrieved
- **Reasoning: pass** (deterministic): 2 decision metrics match an independent recomputation at the cutoff; every funded line has a decision metric; no element credited from a multi-change comparison; all completed comparisons were analyzed; proposed tests name their arms, what is held fixed and a decision rule; 1 creative recommendations backed by retrieved evidence; all 7 cited ids were returned by the agent's tools; every reported n
- **Decision: pass** (deterministic): allocated 120 + unallocated 0 = budget 120; all funded scopes are the case's eligible scopes; scope caps and binding ad limits respected; every funded line has confirmed outcomes and meets first_sandbox_publish_failure_rate <= 10%; all 1 accepted constraints quote the request or a current limit note; 1 case constraints respected; plan departs from the unconstrained reference because of c1:require_
- Model-judged (semantic): not judged.

### case_65: PASS · quality 100 · completeness 100

- Steps: get_request → get_brief → get_scopes → get_ab_tests → query_performance×3 → set_constraints → run_allocator → query_performance×2 → plan submitted by model after one verifier retry
- **Evidence: pass** (deterministic): brief for campaign_13 was retrieved; 9 evidence references; all cited ids exist in the data; all cited records belong to this case or its campaign's peer benchmarks; all dated citations are on or before 2026-04-09; no record after the cutoff was retrieved; all 1 eligible scopes reviewed; every funded line cites its own delivery records; deliveries named in the request were retrieved
- **Reasoning: pass** (deterministic): 2 decision metrics match an independent recomputation at the cutoff; every funded line has a decision metric; no element credited from a multi-change comparison; all completed comparisons were analyzed; all 9 cited ids were returned by the agent's tools; every reported number is a retrieved value or one calculation step from two of them; rationale addresses the secondary limit
- **Decision: pass** (deterministic): allocated 135 + unallocated 0 = budget 135; all funded scopes are the case's eligible scopes; scope caps and binding ad limits respected; every funded line has confirmed outcomes and meets two_channel_publication_failure_rate <= 12%; 1 request-text constraints respected: stated_amount; plan matches the reference ranking for cost_per_outcome
- Model-judged (semantic): not judged.

### case_67: PASS · quality 100 · completeness 100

- Steps: get_request → get_brief → get_scopes → get_ab_tests → query_performance×2 → set_constraints → run_allocator → query_performance → plan submitted by model
- **Evidence: pass** (deterministic): brief for campaign_26 was retrieved; 8 evidence references; all cited ids exist in the data; all cited records belong to this case or its campaign's peer benchmarks; all dated citations are on or before 2026-06-19; no record after the cutoff was retrieved; all 1 eligible scopes reviewed; every funded line cites its own delivery records; deliveries named in the request were retrieved
- **Reasoning: pass** (deterministic): 2 decision metrics match an independent recomputation at the cutoff; every funded line has a decision metric; no element credited from a multi-change comparison; all completed comparisons were analyzed; all 8 cited ids were returned by the agent's tools; every reported number is a retrieved value or one calculation step from two of them; rationale addresses the secondary limit
- **Decision: pass** (deterministic): allocated 155 + unallocated 0 = budget 155; all funded scopes are the case's eligible scopes; scope caps and binding ad limits respected; every funded line has confirmed outcomes and meets coastal_collection_return_rate <= 8%; 1 request-text constraints respected: stated_amount; plan matches the reference ranking for net_value
- Model-judged (semantic): not judged.

### case_68: PASS · quality 100 · completeness 100

- Steps: get_request → get_brief → get_scopes → get_ab_tests → query_performance×3 → inspect_creative → set_constraints → run_allocator → query_performance → inspect_creative → query_performance → plan submitted by model after one verifier retry
- **Evidence: pass** (deterministic): brief for campaign_20 was retrieved; 8 evidence references; all cited ids exist in the data; all cited records belong to this case or its campaign's peer benchmarks; all dated citations are on or before 2026-09-27; no record after the cutoff was retrieved; all 1 eligible scopes reviewed; every funded line cites its own delivery records; deliveries named in the request were retrieved
- **Reasoning: pass** (deterministic): 2 decision metrics match an independent recomputation at the cutoff; every funded line has a decision metric; no element credited from a multi-change comparison; all completed comparisons were analyzed; proposed tests name their arms, what is held fixed and a decision rule; 1 creative recommendations backed by retrieved evidence; all 9 cited ids were returned by the agent's tools; every reported n
- **Decision: pass** (deterministic): allocated 125 + unallocated 0 = budget 125; all funded scopes are the case's eligible scopes; scope caps and binding ad limits respected; every funded line has confirmed outcomes and meets eligible_air_monarch_iv_return_rate <= 10%; all 1 accepted constraints quote the request or a current limit note; 1 case constraints respected; plan matches the reference ranking for cost_per_outcome
- Model-judged (semantic): not judged.

### case_70: PASS · quality 100 · completeness 100

- Steps: get_request → get_brief → get_scopes → get_ab_tests → query_performance → inspect_creative×2 → set_constraints → run_allocator → query_performance → plan submitted by model
- **Evidence: pass** (deterministic): brief for campaign_20 was retrieved; 9 evidence references; all cited ids exist in the data; all cited records belong to this case or its campaign's peer benchmarks; all dated citations are on or before 2026-09-23; no record after the cutoff was retrieved; all 1 eligible scopes reviewed; every funded line cites its own delivery records; deliveries named in the request were retrieved
- **Reasoning: pass** (deterministic): 2 decision metrics match an independent recomputation at the cutoff; every funded line has a decision metric; no element credited from a multi-change comparison; all completed comparisons were analyzed; all 9 cited ids were returned by the agent's tools; every reported number is a retrieved value or one calculation step from two of them; rationale addresses the secondary limit
- **Decision: pass** (deterministic): allocated 125 + unallocated 0 = budget 125; all funded scopes are the case's eligible scopes; scope caps and binding ad limits respected; every funded line has confirmed outcomes and meets eligible_air_monarch_iv_return_rate <= 10%; 1 request-text constraints respected: stated_amount; all 1 accepted constraints quote the request or a current limit note; 1 case constraints respected; plan matches t
- Model-judged (semantic): not judged.

### case_71: PASS · quality 100 · completeness 100

- Steps: get_request → get_brief → get_scopes → get_ab_tests → query_performance → inspect_creative×2 → get_video_segments×2 → query_performance×2 → set_constraints → run_allocator → query_performance → plan submitted by model
- **Evidence: pass** (deterministic): brief for campaign_25 was retrieved; 16 evidence references; all cited ids exist in the data; all cited records belong to this case or its campaign's peer benchmarks; all dated citations are on or before 2026-07-16; no record after the cutoff was retrieved; all 1 eligible scopes reviewed; every funded line cites its own delivery records; deliveries named in the request were retrieved
- **Reasoning: pass** (deterministic): 2 decision metrics match an independent recomputation at the cutoff; every funded line has a decision metric; 1 analyzed comparisons are the case's own and complete by the cutoff; no element credited from a multi-change comparison; all completed comparisons were analyzed; proposed tests name their arms, what is held fixed and a decision rule; 1 creative recommendations backed by retrieved evidence
- **Decision: pass** (deterministic): allocated 150 + unallocated 0 = budget 150; all funded scopes are the case's eligible scopes; scope caps and binding ad limits respected; every funded line has confirmed outcomes and meets eligible_soundgear_clips_return_rate <= 10%; all 2 accepted constraints quote the request or a current limit note; 2 case constraints respected; plan departs from the unconstrained reference because of c1:max_pl
- Model-judged (semantic): not judged.

### case_72: PASS · quality 100 · completeness 100

- Steps: get_request → get_brief → get_scopes → get_ab_tests → query_performance×3 → inspect_creative×3 → set_constraints → run_allocator → query_performance → plan submitted by model
- **Evidence: pass** (deterministic): brief for campaign_19 was retrieved; 10 evidence references; all cited ids exist in the data; all cited records belong to this case or its campaign's peer benchmarks; all dated citations are on or before 2026-11-21; no record after the cutoff was retrieved; all 1 eligible scopes reviewed; every funded line cites its own delivery records; deliveries named in the request were retrieved
- **Reasoning: pass** (deterministic): 2 decision metrics match an independent recomputation at the cutoff; every funded line has a decision metric; no element credited from a multi-change comparison; all completed comparisons were analyzed; proposed tests name their arms, what is held fixed and a decision rule; 1 creative recommendations backed by retrieved evidence; all 11 cited ids were returned by the agent's tools; every reported 
- **Decision: pass** (deterministic): allocated 120 + unallocated 0 = budget 120; all funded scopes are the case's eligible scopes; scope caps and binding ad limits respected; every funded line has confirmed outcomes and meets first_order_delivery_failure_rate <= 10%; all 1 accepted constraints quote the request or a current limit note; 1 case constraints respected; plan matches the reference ranking for cost_per_outcome
- Model-judged (semantic): not judged.

### case_73: PASS · quality 100 · completeness 100

- Steps: get_request → get_brief → get_scopes → get_ab_tests → query_performance×2 → inspect_creative×2 → set_constraints → run_allocator → query_performance×2 → plan submitted by model after one verifier retry
- **Evidence: pass** (deterministic): brief for campaign_29 was retrieved; 8 evidence references; all cited ids exist in the data; all cited records belong to this case or its campaign's peer benchmarks; all dated citations are on or before 2026-10-10; no record after the cutoff was retrieved; all 1 eligible scopes reviewed; every funded line cites its own delivery records; deliveries named in the request were retrieved
- **Reasoning: pass** (deterministic): 2 decision metrics match an independent recomputation at the cutoff; every funded line has a decision metric; no element credited from a multi-change comparison; all completed comparisons were analyzed; all 8 cited ids were returned by the agent's tools; every reported number is a retrieved value or one calculation step from two of them; rationale addresses the secondary limit
- **Decision: pass** (deterministic): allocated 125 + unallocated 0 = budget 125; all funded scopes are the case's eligible scopes; scope caps and binding ad limits respected; every funded line has confirmed outcomes and meets first_exercise_test_failure_rate <= 12%; all 1 accepted constraints quote the request or a current limit note; 1 case constraints respected; plan matches the reference ranking for cost_per_outcome
- Model-judged (semantic): not judged.

### case_74: PASS · quality 100 · completeness 100

- Steps: get_request → get_brief → get_scopes → get_ab_tests → query_performance → set_constraints → run_allocator → query_performance → plan submitted by model
- **Evidence: pass** (deterministic): brief for campaign_27 was retrieved; 8 evidence references; all cited ids exist in the data; all cited records belong to this case or its campaign's peer benchmarks; all dated citations are on or before 2026-05-05; no record after the cutoff was retrieved; all 1 eligible scopes reviewed; every funded line cites its own delivery records; deliveries named in the request were retrieved
- **Reasoning: pass** (deterministic): 2 decision metrics match an independent recomputation at the cutoff; every funded line has a decision metric; no element credited from a multi-change comparison; all completed comparisons were analyzed; all 8 cited ids were returned by the agent's tools; every reported number is a retrieved value or one calculation step from two of them; rationale addresses the secondary limit
- **Decision: pass** (deterministic): allocated 160 + unallocated 0 = budget 160; all funded scopes are the case's eligible scopes; scope caps and binding ad limits respected; every funded line has confirmed outcomes and meets featured_bar_substitution_rate <= 10%; 1 request-text constraints respected: stated_amount; all 2 accepted constraints quote the request or a current limit note; 2 case constraints respected; plan matches the re
- Model-judged (semantic): not judged.

### case_75: PASS · quality 100 · completeness 100

- Steps: get_request → get_brief → get_scopes → get_ab_tests → query_performance → inspect_creative×2 → set_constraints → run_allocator → query_performance → plan submitted by model
- **Evidence: pass** (deterministic): brief for campaign_12 was retrieved; 6 evidence references; all cited ids exist in the data; all cited records belong to this case or its campaign's peer benchmarks; all dated citations are on or before 2026-01-15; no record after the cutoff was retrieved; all 1 eligible scopes reviewed; every funded line cites its own delivery records; deliveries named in the request were retrieved
- **Reasoning: pass** (deterministic): 2 decision metrics match an independent recomputation at the cutoff; every funded line has a decision metric; no element credited from a multi-change comparison; all completed comparisons were analyzed; 1 creative recommendations backed by retrieved evidence; all 7 cited ids were returned by the agent's tools; every reported number is a retrieved value or one calculation step from two of them; rat
- **Decision: pass** (deterministic): allocated 130 + unallocated 0 = budget 130; all funded scopes are the case's eligible scopes; scope caps and binding ad limits respected; every funded line has confirmed outcomes and meets qualified_demo_no_show_rate <= 20%; all 1 accepted constraints quote the request or a current limit note; 1 case constraints respected; plan matches the reference ranking for cost_per_outcome
- Model-judged (semantic): not judged.

### case_76: PASS · quality 100 · completeness 100

- Steps: get_request → get_brief → get_scopes → get_ab_tests → query_performance×4 → query_performance(error)×2 → set_constraints → run_allocator → query_performance → plan submitted by model
- **Evidence: pass** (deterministic): brief for campaign_04 was retrieved; 7 evidence references; all cited ids exist in the data; all cited records belong to this case or its campaign's peer benchmarks; all dated citations are on or before 2026-12-11; no record after the cutoff was retrieved; all 1 eligible scopes reviewed; every funded line cites its own delivery records; deliveries named in the request were retrieved
- **Reasoning: pass** (deterministic): 2 decision metrics match an independent recomputation at the cutoff; every funded line has a decision metric; no element credited from a multi-change comparison; all completed comparisons were analyzed; all 7 cited ids were returned by the agent's tools; every reported number is a retrieved value or one calculation step from two of them; rationale addresses the secondary limit
- **Decision: pass** (deterministic): allocated 135 + unallocated 0 = budget 135; all funded scopes are the case's eligible scopes; scope caps and binding ad limits respected; every funded line has confirmed outcomes and meets approved_poster_share_of_qr_entries >= 88%; plan matches the reference ranking for cost_per_outcome
- Model-judged (semantic): not judged.

### case_77: PASS · quality 100 · completeness 100

- Steps: get_request → get_brief → get_scopes → get_ab_tests → query_performance×4 → inspect_creative×3 → set_constraints → run_allocator → query_performance → plan submitted by model
- **Evidence: pass** (deterministic): brief for campaign_10 was retrieved; 7 evidence references; all cited ids exist in the data; all cited records belong to this case or its campaign's peer benchmarks; all dated citations are on or before 2026-08-22; no record after the cutoff was retrieved; all 1 eligible scopes reviewed; every funded line cites its own delivery records; deliveries named in the request were retrieved
- **Reasoning: pass** (deterministic): 2 decision metrics match an independent recomputation at the cutoff; every funded line has a decision metric; 1 analyzed comparisons are the case's own and complete by the cutoff; no element credited from a multi-change comparison; all completed comparisons were analyzed; 2 creative recommendations backed by retrieved evidence; all 10 cited ids were returned by the agent's tools; every reported nu
- **Decision: pass** (deterministic): allocated 120 + unallocated 0 = budget 120; all funded scopes are the case's eligible scopes; scope caps and binding ad limits respected; every funded line has confirmed outcomes and meets failed_guide_delivery_rate <= 8%; plan matches the reference ranking for cost_per_outcome
- Model-judged (semantic): not judged.

### case_78: PASS · quality 100 · completeness 100

- Steps: get_request → get_brief → get_scopes → get_ab_tests → query_performance×3 → inspect_creative×2 → get_video_segments×2 → set_constraints×2 → run_allocator → query_performance → plan submitted by model
- **Evidence: pass** (deterministic): brief for campaign_20 was retrieved; 12 evidence references; all cited ids exist in the data; all cited records belong to this case or its campaign's peer benchmarks; all dated citations are on or before 2026-09-25; no record after the cutoff was retrieved; all 1 eligible scopes reviewed; every funded line cites its own delivery records; deliveries named in the request were retrieved
- **Reasoning: pass** (deterministic): 2 decision metrics match an independent recomputation at the cutoff; every funded line has a decision metric; 1 analyzed comparisons are the case's own and complete by the cutoff; no element credited from a multi-change comparison; all completed comparisons were analyzed; proposed tests name their arms, what is held fixed and a decision rule; 2 creative recommendations backed by retrieved evidence
- **Decision: pass** (deterministic): allocated 125 + unallocated 0 = budget 125; all funded scopes are the case's eligible scopes; scope caps and binding ad limits respected; every funded line has confirmed outcomes and meets eligible_air_monarch_iv_return_rate <= 10%; all 2 accepted constraints quote the request or a current limit note; 2 case constraints respected; plan matches the reference ranking for cost_per_outcome
- Model-judged (semantic): not judged.

### case_80: PASS · quality 100 · completeness 100

- Steps: get_request → get_brief → get_scopes → get_ab_tests → query_performance×2 → inspect_creative×2 → set_constraints → run_allocator → query_performance → plan submitted by model
- **Evidence: pass** (deterministic): brief for campaign_23 was retrieved; 9 evidence references; all cited ids exist in the data; all cited records belong to this case or its campaign's peer benchmarks; all dated citations are on or before 2026-10-24; no record after the cutoff was retrieved; all 1 eligible scopes reviewed; every funded line cites its own delivery records; deliveries named in the request were retrieved
- **Reasoning: pass** (deterministic): 2 decision metrics match an independent recomputation at the cutoff; every funded line has a decision metric; 1 analyzed comparisons are the case's own and complete by the cutoff; no element credited from a multi-change comparison; all completed comparisons were analyzed; 1 creative recommendations backed by retrieved evidence; all 11 cited ids were returned by the agent's tools; every reported nu
- **Decision: pass** (deterministic): allocated 140 + unallocated 0 = budget 140; all funded scopes are the case's eligible scopes; scope caps and binding ad limits respected; every funded line has confirmed outcomes and meets live_mode_misrouting_rate <= 2%; plan matches the reference ranking for cost_per_outcome
- Model-judged (semantic): not judged.

### case_81: PASS · quality 100 · completeness 100

- Steps: get_request → get_brief → get_scopes → get_ab_tests → query_performance → inspect_creative×2 → set_constraints → run_allocator → query_performance → plan submitted by model
- **Evidence: pass** (deterministic): brief for campaign_26 was retrieved; 8 evidence references; all cited ids exist in the data; all cited records belong to this case or its campaign's peer benchmarks; all dated citations are on or before 2026-06-17; no record after the cutoff was retrieved; all 1 eligible scopes reviewed; every funded line cites its own delivery records; deliveries named in the request were retrieved
- **Reasoning: pass** (deterministic): 2 decision metrics match an independent recomputation at the cutoff; every funded line has a decision metric; no element credited from a multi-change comparison; all completed comparisons were analyzed; all 8 cited ids were returned by the agent's tools; every reported number is a retrieved value or one calculation step from two of them; rationale addresses the secondary limit
- **Decision: pass** (deterministic): allocated 155 + unallocated 0 = budget 155; all funded scopes are the case's eligible scopes; scope caps and binding ad limits respected; every funded line has confirmed outcomes and meets coastal_collection_return_rate <= 8%; 1 request-text constraints respected: stated_amount; all 2 accepted constraints quote the request or a current limit note; 2 case constraints respected; plan matches the ref
- Model-judged (semantic): not judged.

### case_82: PASS · quality 100 · completeness 100

- Steps: get_request → get_brief → get_scopes → get_ab_tests → query_performance×2 → inspect_creative×2 → set_constraints → run_allocator → query_performance×4 → plan submitted by model after one verifier retry
- **Evidence: pass** (deterministic): brief for campaign_29 was retrieved; 10 evidence references; all cited ids exist in the data; all cited records belong to this case or its campaign's peer benchmarks; all dated citations are on or before 2026-10-06; no record after the cutoff was retrieved; all 2 eligible scopes reviewed; every funded line cites its own delivery records; deliveries named in the request were retrieved
- **Reasoning: pass** (deterministic): 2 decision metrics match an independent recomputation at the cutoff; every funded line has a decision metric; no element credited from a multi-change comparison; all completed comparisons were analyzed; proposed tests name their arms, what is held fixed and a decision rule; 1 creative recommendations backed by retrieved evidence; all 11 cited ids were returned by the agent's tools; every reported 
- **Decision: pass** (deterministic): allocated 110 + unallocated 15 = budget 125; all funded scopes are the case's eligible scopes; scope caps and binding ad limits respected; every funded line has confirmed outcomes and meets first_exercise_test_failure_rate <= 12%; 2 request-text constraints respected: shared_cap, stated_amount; all 2 accepted constraints quote the request or a current limit note; 2 case constraints respected; plan
- Model-judged (semantic): not judged.

### case_83: PASS · quality 100 · completeness 100

- Steps: get_request → get_brief → get_scopes → get_ab_tests → query_performance×3 → inspect_creative×2 → set_constraints → run_allocator → query_performance → plan submitted by model
- **Evidence: pass** (deterministic): brief for campaign_17 was retrieved; 8 evidence references; all cited ids exist in the data; all cited records belong to this case or its campaign's peer benchmarks; all dated citations are on or before 2026-04-22; no record after the cutoff was retrieved; all 1 eligible scopes reviewed; every funded line cites its own delivery records; deliveries named in the request were retrieved
- **Reasoning: pass** (deterministic): 2 decision metrics match an independent recomputation at the cutoff; every funded line has a decision metric; no element credited from a multi-change comparison; all completed comparisons were analyzed; proposed tests name their arms, what is held fixed and a decision rule; 1 creative recommendations backed by retrieved evidence; all 9 cited ids were returned by the agent's tools; every reported n
- **Decision: pass** (deterministic): allocated 77 + unallocated 78 = budget 155; all funded scopes are the case's eligible scopes; scope caps and binding ad limits respected; every funded line has confirmed outcomes and meets dealer_no_show_rate <= 18%; plan matches the reference ranking for cost_per_outcome
- Model-judged (semantic): not judged.

### case_85: PASS · quality 100 · completeness 100

- Steps: get_request → get_brief → get_scopes → get_ab_tests → query_performance×3 → inspect_creative×2 → set_constraints → run_allocator → query_performance → plan submitted by model
- **Evidence: pass** (deterministic): brief for campaign_21 was retrieved; 10 evidence references; all cited ids exist in the data; all cited records belong to this case or its campaign's peer benchmarks; all dated citations are on or before 2026-10-17; no record after the cutoff was retrieved; all 1 eligible scopes reviewed; every funded line cites its own delivery records; deliveries named in the request were retrieved
- **Reasoning: pass** (deterministic): 2 decision metrics match an independent recomputation at the cutoff; every funded line has a decision metric; 1 analyzed comparisons are the case's own and complete by the cutoff; no element credited from a multi-change comparison; all completed comparisons were analyzed; 1 creative recommendations backed by retrieved evidence; all 12 cited ids were returned by the agent's tools; every reported nu
- **Decision: pass** (deterministic): allocated 130 + unallocated 0 = budget 130; all funded scopes are the case's eligible scopes; scope caps and binding ad limits respected; every funded line has confirmed outcomes and meets seven_day_uninstall_rate <= 10%; plan matches the reference ranking for cost_per_outcome
- Model-judged (semantic): not judged.

### case_86: PASS · quality 80 · completeness 80

- Steps: get_request → get_brief → get_scopes → get_ab_tests → query_performance×3 → inspect_creative×2 → get_video_segments×2 → set_constraints → run_allocator → query_performance → plan submitted by model
- **Evidence: pass** (deterministic): brief for campaign_27 was retrieved; 12 evidence references; all cited ids exist in the data; all cited records belong to this case or its campaign's peer benchmarks; all dated citations are on or before 2026-05-07; no record after the cutoff was retrieved; all 1 eligible scopes reviewed; every funded line cites its own delivery records; deliveries named in the request were retrieved
- **Reasoning: pass** (deterministic): 2 decision metrics match an independent recomputation at the cutoff; every funded line has a decision metric; 1 analyzed comparisons are the case's own and complete by the cutoff; no element credited from a multi-change comparison; all completed comparisons were analyzed; 2 creative recommendations backed by retrieved evidence; all 15 cited ids were returned by the agent's tools; every reported nu
- **Decision: pass** (deterministic): allocated 160 + unallocated 0 = budget 160; all funded scopes are the case's eligible scopes; scope caps and binding ad limits respected; every funded line has confirmed outcomes and meets featured_bar_substitution_rate <= 10%; all 1 accepted constraints quote the request or a current limit note; 1 case constraints respected; plan matches the reference ranking for cost_per_outcome
- Quality deductions: -20 missing proposed test: request asks for a test ("Propose one follow-up")
- Model-judged (semantic): not judged.

### case_87: PASS · quality 100 · completeness 100

- Steps: get_request → get_brief → get_scopes → get_ab_tests → query_performance → inspect_creative×2 → set_constraints → run_allocator → query_performance → plan submitted by model
- **Evidence: pass** (deterministic): brief for campaign_03 was retrieved; 7 evidence references; all cited ids exist in the data; all cited records belong to this case or its campaign's peer benchmarks; all dated citations are on or before 2026-06-02; no record after the cutoff was retrieved; all 1 eligible scopes reviewed; every funded line cites its own delivery records; deliveries named in the request were retrieved
- **Reasoning: pass** (deterministic): 2 decision metrics match an independent recomputation at the cutoff; every funded line has a decision metric; no element credited from a multi-change comparison; all completed comparisons were analyzed; all 7 cited ids were returned by the agent's tools; every reported number is a retrieved value or one calculation step from two of them; rationale addresses the secondary limit
- **Decision: pass** (deterministic): allocated 65 + unallocated 65 = budget 130; all funded scopes are the case's eligible scopes; scope caps and binding ad limits respected; every funded line has confirmed outcomes and meets seven_day_uninstall_rate <= 10%; 1 request-text constraints respected: stated_amount; all 1 accepted constraints quote the request or a current limit note; 1 case constraints respected; plan matches the referenc
- Model-judged (semantic): not judged.

### case_88: PASS · quality 100 · completeness 100

- Steps: get_request → get_brief → get_scopes → get_ab_tests → query_performance×2 → query_performance(error)×2 → set_constraints×2 → run_allocator → estimate_test_cost → query_performance×2 → plan submitted by model
- **Evidence: pass** (deterministic): brief for campaign_01 was retrieved; 9 evidence references; all cited ids exist in the data; all cited records belong to this case or its campaign's peer benchmarks; all dated citations are on or before 2026-01-27; no record after the cutoff was retrieved; all 2 eligible scopes reviewed; every funded line cites its own delivery records; deliveries named in the request were retrieved
- **Reasoning: pass** (deterministic): 3 decision metrics match an independent recomputation at the cutoff; every funded line has a decision metric; no element credited from a multi-change comparison; all completed comparisons were analyzed; proposed test cost and timing check out against the request; proposed tests name their arms, what is held fixed and a decision rule; 1 creative recommendations backed by retrieved evidence; all 10 
- **Decision: pass** (deterministic): allocated 149 + unallocated 17 = budget 166; all funded scopes are the case's eligible scopes; scope caps and binding ad limits respected; every funded line has confirmed outcomes and meets kit_eligibility_rejection_rate <= 12%; all 1 accepted constraints quote the request or a current limit note; 1 case constraints respected; plan matches the reference ranking for cost_per_outcome
- Model-judged (semantic): not judged.

### case_89: PASS · quality 100 · completeness 100

- Steps: get_request → get_brief → get_scopes → get_ab_tests → query_performance×3 → inspect_creative×2 → set_constraints → run_allocator → query_performance → plan submitted by model
- **Evidence: pass** (deterministic): brief for campaign_07 was retrieved; 8 evidence references; all cited ids exist in the data; all cited records belong to this case or its campaign's peer benchmarks; all dated citations are on or before 2026-05-16; no record after the cutoff was retrieved; all 1 eligible scopes reviewed; every funded line cites its own delivery records; deliveries named in the request were retrieved
- **Reasoning: pass** (deterministic): 2 decision metrics match an independent recomputation at the cutoff; every funded line has a decision metric; 1 analyzed comparisons are the case's own and complete by the cutoff; no element credited from a multi-change comparison; all completed comparisons were analyzed; 1 creative recommendations backed by retrieved evidence; all 10 cited ids were returned by the agent's tools; every reported nu
- **Decision: pass** (deterministic): allocated 150 + unallocated 0 = budget 150; all funded scopes are the case's eligible scopes; scope caps and binding ad limits respected; every funded line has confirmed outcomes and meets eligible_case_return_rate <= 10%; plan matches the reference ranking for cost_per_outcome
- Model-judged (semantic): not judged.

### case_90: PASS · quality 100 · completeness 100

- Steps: get_request → get_brief → get_scopes → get_ab_tests → query_performance → set_constraints → run_allocator → query_performance → plan submitted by model
- **Evidence: pass** (deterministic): brief for campaign_02 was retrieved; 9 evidence references; all cited ids exist in the data; all cited records belong to this case or its campaign's peer benchmarks; all dated citations are on or before 2026-12-19; no record after the cutoff was retrieved; all 1 eligible scopes reviewed; every funded line cites its own delivery records; deliveries named in the request were retrieved
- **Reasoning: pass** (deterministic): 2 decision metrics match an independent recomputation at the cutoff; every funded line has a decision metric; no element credited from a multi-change comparison; all completed comparisons were analyzed; all 9 cited ids were returned by the agent's tools; every reported number is a retrieved value or one calculation step from two of them; rationale addresses the secondary limit
- **Decision: pass** (deterministic): allocated 125 + unallocated 0 = budget 125; all funded scopes are the case's eligible scopes; scope caps and binding ad limits respected; every funded line has confirmed outcomes and meets late_gift_fulfillment_rate <= 6%; plan matches the reference ranking for max_confirmed_outcomes
- Model-judged (semantic): not judged.

### case_91: PASS · quality 100 · completeness 100

- Steps: get_request → get_brief → get_scopes → get_ab_tests → query_performance×2 → set_constraints → run_allocator → estimate_test_cost → query_performance×2 → plan submitted by model
- **Evidence: pass** (deterministic): brief for campaign_13 was retrieved; 9 evidence references; all cited ids exist in the data; all cited records belong to this case or its campaign's peer benchmarks; all dated citations are on or before 2026-04-07; no record after the cutoff was retrieved; all 2 eligible scopes reviewed; every funded line cites its own delivery records; deliveries named in the request were retrieved
- **Reasoning: pass** (deterministic): 3 decision metrics match an independent recomputation at the cutoff; every funded line has a decision metric; no element credited from a multi-change comparison; all completed comparisons were analyzed; proposed test cost and timing check out against the request; proposed tests name their arms, what is held fixed and a decision rule; 1 creative recommendations backed by retrieved evidence; all 10 
- **Decision: pass** (deterministic): allocated 147 + unallocated 27 = budget 174; all funded scopes are the case's eligible scopes; scope caps and binding ad limits respected; every funded line has confirmed outcomes and meets two_channel_publication_failure_rate <= 12%; all 1 accepted constraints quote the request or a current limit note; 1 case constraints respected; plan matches the reference ranking for cost_per_outcome
- Model-judged (semantic): not judged.

### case_93: PASS · quality 100 · completeness 100

- Steps: get_request → get_brief → get_scopes → get_ab_tests → query_performance×3 → inspect_creative×2 → set_constraints → run_allocator → query_performance → plan submitted by model
- **Evidence: pass** (deterministic): brief for campaign_08 was retrieved; 9 evidence references; all cited ids exist in the data; all cited records belong to this case or its campaign's peer benchmarks; all dated citations are on or before 2026-11-06; no record after the cutoff was retrieved; all 1 eligible scopes reviewed; every funded line cites its own delivery records; deliveries named in the request were retrieved
- **Reasoning: pass** (deterministic): 2 decision metrics match an independent recomputation at the cutoff; every funded line has a decision metric; 1 analyzed comparisons are the case's own and complete by the cutoff; no element credited from a multi-change comparison; all completed comparisons were analyzed; proposed tests name their arms, what is held fixed and a decision rule; 2 creative recommendations backed by retrieved evidence
- **Decision: pass** (deterministic): allocated 155 + unallocated 0 = budget 155; all funded scopes are the case's eligible scopes; scope caps and binding ad limits respected; every funded line has confirmed outcomes and meets invalid_estimate_rate <= 8%; all 1 accepted constraints quote the request or a current limit note; 1 case constraints respected; plan matches the reference ranking for cost_per_outcome
- Model-judged (semantic): not judged.

### case_94: PASS · quality 100 · completeness 100

- Steps: get_request → get_brief → get_scopes → get_ab_tests → query_performance×2 → set_constraints → run_allocator → query_performance×2 → plan submitted by model
- **Evidence: pass** (deterministic): brief for campaign_16 was retrieved; 7 evidence references; all cited ids exist in the data; all cited records belong to this case or its campaign's peer benchmarks; all dated citations are on or before 2026-05-22; no record after the cutoff was retrieved; all 2 eligible scopes reviewed; every funded line cites its own delivery records; deliveries named in the request were retrieved
- **Reasoning: pass** (deterministic): 2 decision metrics match an independent recomputation at the cutoff; every funded line has a decision metric; no element credited from a multi-change comparison; all completed comparisons were analyzed; all 7 cited ids were returned by the agent's tools; every reported number is a retrieved value or one calculation step from two of them; rationale addresses the secondary limit
- **Decision: pass** (deterministic): allocated 150 + unallocated 0 = budget 150; all funded scopes are the case's eligible scopes; scope caps and binding ad limits respected; every funded line has confirmed outcomes and meets invalid_campaign_code_rate <= 10%; plan matches the reference ranking for cost_per_outcome
- Model-judged (semantic): not judged.

### case_99: PASS · quality 100 · completeness 100

- Steps: get_request → get_brief → get_scopes → get_ab_tests → query_performance×2 → inspect_creative×2 → set_constraints → run_allocator → query_performance×2 → plan submitted by model after one verifier retry
- **Evidence: pass** (deterministic): brief for campaign_15 was retrieved; 10 evidence references; all cited ids exist in the data; all cited records belong to this case or its campaign's peer benchmarks; all dated citations are on or before 2026-12-20; no record after the cutoff was retrieved; all 1 eligible scopes reviewed; every funded line cites its own delivery records; deliveries named in the request were retrieved
- **Reasoning: pass** (deterministic): 2 decision metrics match an independent recomputation at the cutoff; every funded line has a decision metric; no element credited from a multi-change comparison; all completed comparisons were analyzed; all 10 cited ids were returned by the agent's tools; every reported number is a retrieved value or one calculation step from two of them; rationale addresses the secondary limit
- **Decision: pass** (deterministic): allocated 145 + unallocated 0 = budget 145; all funded scopes are the case's eligible scopes; scope caps and binding ad limits respected; every funded line has confirmed outcomes and meets stock_related_cancellation_rate <= 8%; all 1 accepted constraints quote the request or a current limit note; 1 case constraints respected; plan matches the reference ranking for cost_per_outcome
- Model-judged (semantic): not judged.

### case_100: PASS · quality 100 · completeness 100

- Steps: get_request → get_brief → get_scopes → get_ab_tests → query_performance×2 → inspect_creative×3 → set_constraints → run_allocator → query_performance×2 → plan submitted by model
- **Evidence: pass** (deterministic): brief for campaign_27 was retrieved; 11 evidence references; all cited ids exist in the data; all cited records belong to this case or its campaign's peer benchmarks; all dated citations are on or before 2026-05-05; no record after the cutoff was retrieved; all 2 eligible scopes reviewed; every funded line cites its own delivery records; deliveries named in the request were retrieved
- **Reasoning: pass** (deterministic): 3 decision metrics match an independent recomputation at the cutoff; every funded line has a decision metric; no element credited from a multi-change comparison; all completed comparisons were analyzed; proposed tests name their arms, what is held fixed and a decision rule; 1 creative recommendations backed by retrieved evidence; all 12 cited ids were returned by the agent's tools; every reported 
- **Decision: pass** (deterministic): allocated 160 + unallocated 0 = budget 160; all funded scopes are the case's eligible scopes; scope caps and binding ad limits respected; every funded line has confirmed outcomes and meets featured_bar_substitution_rate <= 10%; 1 request-text constraints respected: stated_amount; plan matches the reference ranking for cost_per_outcome
- Model-judged (semantic): not judged.

### case_101: PASS · quality 100 · completeness 100

- Steps: get_request → get_brief → get_scopes → get_ab_tests → query_performance×2 → inspect_creative×2 → set_constraints → run_allocator → query_performance → plan submitted by model
- **Evidence: pass** (deterministic): brief for campaign_22 was retrieved; 6 evidence references; all cited ids exist in the data; all cited records belong to this case or its campaign's peer benchmarks; all dated citations are on or before 2026-07-24; no record after the cutoff was retrieved; all 1 eligible scopes reviewed; every funded line cites its own delivery records; deliveries named in the request were retrieved
- **Reasoning: pass** (deterministic): 2 decision metrics match an independent recomputation at the cutoff; every funded line has a decision metric; no element credited from a multi-change comparison; all completed comparisons were analyzed; 1 creative recommendations backed by retrieved evidence; all 7 cited ids were returned by the agent's tools; every reported number is a retrieved value or one calculation step from two of them; rat
- **Decision: pass** (deterministic): allocated 135 + unallocated 0 = budget 135; all funded scopes are the case's eligible scopes; scope caps and binding ad limits respected; every funded line has confirmed outcomes and meets paid_pickup_cancellation_rate <= 8%; all 1 accepted constraints quote the request or a current limit note; 1 case constraints respected; plan departs from the unconstrained reference because of c1:require_creati
- Model-judged (semantic): not judged.

### case_102: PASS · quality 100 · completeness 100

- Steps: get_request → get_brief → get_scopes → get_ab_tests → query_performance → inspect_creative×2 → set_constraints → run_allocator → query_performance → plan submitted by model
- **Evidence: pass** (deterministic): brief for campaign_03 was retrieved; 7 evidence references; all cited ids exist in the data; all cited records belong to this case or its campaign's peer benchmarks; all dated citations are on or before 2026-06-02; no record after the cutoff was retrieved; all 1 eligible scopes reviewed; every funded line cites its own delivery records; deliveries named in the request were retrieved
- **Reasoning: pass** (deterministic): 2 decision metrics match an independent recomputation at the cutoff; every funded line has a decision metric; no element credited from a multi-change comparison; all completed comparisons were analyzed; all 7 cited ids were returned by the agent's tools; every reported number is a retrieved value or one calculation step from two of them; rationale addresses the secondary limit
- **Decision: pass** (deterministic): allocated 130 + unallocated 0 = budget 130; all funded scopes are the case's eligible scopes; scope caps and binding ad limits respected; every funded line has confirmed outcomes and meets seven_day_uninstall_rate <= 10%; 1 request-text constraints respected: stated_amount; all 2 accepted constraints quote the request or a current limit note; 2 case constraints respected; plan matches the referenc
- Model-judged (semantic): not judged.

### case_103: PASS · quality 100 · completeness 100

- Steps: get_request → get_brief → get_scopes → get_ab_tests → query_performance×2 → inspect_creative×3 → set_constraints → run_allocator → query_performance → plan submitted by model
- **Evidence: pass** (deterministic): brief for campaign_12 was retrieved; 7 evidence references; all cited ids exist in the data; all cited records belong to this case or its campaign's peer benchmarks; all dated citations are on or before 2026-01-15; no record after the cutoff was retrieved; all 1 eligible scopes reviewed; every funded line cites its own delivery records; deliveries named in the request were retrieved
- **Reasoning: pass** (deterministic): 2 decision metrics match an independent recomputation at the cutoff; every funded line has a decision metric; no element credited from a multi-change comparison; all completed comparisons were analyzed; 1 creative recommendations backed by retrieved evidence; all 8 cited ids were returned by the agent's tools; every reported number is a retrieved value or one calculation step from two of them; rat
- **Decision: pass** (deterministic): allocated 108 + unallocated 22 = budget 130; all funded scopes are the case's eligible scopes; scope caps and binding ad limits respected; every funded line has confirmed outcomes and meets qualified_demo_no_show_rate <= 20%; all 1 accepted constraints quote the request or a current limit note; 1 case constraints respected; plan departs from the unconstrained reference because of c1:require_creati
- Model-judged (semantic): not judged.

### case_106: PASS · quality 100 · completeness 100

- Steps: get_request → get_brief → get_scopes → get_ab_tests → query_performance×3 → inspect_creative×3 → set_constraints → run_allocator → query_performance → plan submitted by model
- **Evidence: pass** (deterministic): brief for campaign_25 was retrieved; 11 evidence references; all cited ids exist in the data; all cited records belong to this case or its campaign's peer benchmarks; all dated citations are on or before 2026-07-18; no record after the cutoff was retrieved; all 1 eligible scopes reviewed; every funded line cites its own delivery records; deliveries named in the request were retrieved
- **Reasoning: pass** (deterministic): 2 decision metrics match an independent recomputation at the cutoff; every funded line has a decision metric; no element credited from a multi-change comparison; all completed comparisons were analyzed; proposed tests name their arms, what is held fixed and a decision rule; 1 creative recommendations backed by retrieved evidence; all 12 cited ids were returned by the agent's tools; every reported 
- **Decision: pass** (deterministic): allocated 150 + unallocated 0 = budget 150; all funded scopes are the case's eligible scopes; scope caps and binding ad limits respected; every funded line has confirmed outcomes and meets eligible_soundgear_clips_return_rate <= 10%; all 1 accepted constraints quote the request or a current limit note; 1 case constraints respected; plan matches the reference ranking for cost_per_outcome
- Model-judged (semantic): not judged.

### case_107: PASS · quality 100 · completeness 100

- Steps: get_request → get_brief → get_scopes → get_ab_tests → query_performance×5 → inspect_creative×2 → set_constraints → run_allocator → query_performance → plan submitted by model
- **Evidence: pass** (deterministic): brief for campaign_09 was retrieved; 12 evidence references; all cited ids exist in the data; all cited records belong to this case or its campaign's peer benchmarks; all dated citations are on or before 2026-03-27; no record after the cutoff was retrieved; all 1 eligible scopes reviewed; every funded line cites its own delivery records; deliveries named in the request were retrieved
- **Reasoning: pass** (deterministic): 2 decision metrics match an independent recomputation at the cutoff; every funded line has a decision metric; 1 analyzed comparisons are the case's own and complete by the cutoff; no element credited from a multi-change comparison; all completed comparisons were analyzed; proposed tests name their arms, what is held fixed and a decision rule; 1 creative recommendations backed by retrieved evidence
- **Decision: pass** (deterministic): allocated 160 + unallocated 0 = budget 160; all funded scopes are the case's eligible scopes; scope caps and binding ad limits respected; every funded line has confirmed outcomes and meets eligible_fold8_return_rate <= 10%; plan matches the reference ranking for cost_per_outcome
- Model-judged (semantic): not judged.

### case_109: PASS · quality 80 · completeness 80

- Steps: get_request → get_brief → get_scopes → get_ab_tests → query_performance → inspect_creative×2 → set_constraints → run_allocator → query_performance → plan submitted by model
- **Evidence: pass** (deterministic): brief for campaign_13 was retrieved; 7 evidence references; all cited ids exist in the data; all cited records belong to this case or its campaign's peer benchmarks; all dated citations are on or before 2026-04-07; no record after the cutoff was retrieved; all 1 eligible scopes reviewed; every funded line cites its own delivery records; deliveries named in the request were retrieved
- **Reasoning: pass** (deterministic): 2 decision metrics match an independent recomputation at the cutoff; every funded line has a decision metric; no element credited from a multi-change comparison; all completed comparisons were analyzed; 2 creative recommendations backed by retrieved evidence; all 9 cited ids were returned by the agent's tools; every reported number is a retrieved value or one calculation step from two of them; rat
- **Decision: pass** (deterministic): allocated 67 + unallocated 68 = budget 135; all funded scopes are the case's eligible scopes; scope caps and binding ad limits respected; every funded line has confirmed outcomes and meets two_channel_publication_failure_rate <= 12%; plan matches the reference ranking for cost_per_outcome
- Quality deductions: -20 missing proposed test: request asks for a test ("Recommend a follow-up")
- Model-judged (semantic): not judged.

### case_111: PASS · quality 100 · completeness 100

- Steps: get_request → get_brief → get_scopes → get_ab_tests → query_performance×2 → inspect_creative×2 → set_constraints → run_allocator → query_performance → plan submitted by model
- **Evidence: pass** (deterministic): brief for campaign_30 was retrieved; 6 evidence references; all cited ids exist in the data; all cited records belong to this case or its campaign's peer benchmarks; all dated citations are on or before 2026-11-15; no record after the cutoff was retrieved; all 1 eligible scopes reviewed; every funded line cites its own delivery records; deliveries named in the request were retrieved
- **Reasoning: pass** (deterministic): 2 decision metrics match an independent recomputation at the cutoff; every funded line has a decision metric; no element credited from a multi-change comparison; all completed comparisons were analyzed; 1 creative recommendations backed by retrieved evidence; all 7 cited ids were returned by the agent's tools; every reported number is a retrieved value or one calculation step from two of them; rat
- **Decision: pass** (deterministic): allocated 130 + unallocated 0 = budget 130; all funded scopes are the case's eligible scopes; scope caps and binding ad limits respected; every funded line has confirmed outcomes and meets workflow_verification_failure_rate <= 12%; 1 request-text constraints respected: stated_amount; plan matches the reference ranking for cost_per_outcome
- Model-judged (semantic): not judged.

### case_112: PASS · quality 100 · completeness 100

- Steps: get_request → get_brief → get_scopes → get_ab_tests → query_performance → set_constraints → run_allocator → query_performance → plan submitted by model
- **Evidence: pass** (deterministic): brief for campaign_19 was retrieved; 9 evidence references; all cited ids exist in the data; all cited records belong to this case or its campaign's peer benchmarks; all dated citations are on or before 2026-11-20; no record after the cutoff was retrieved; all 1 eligible scopes reviewed; every funded line cites its own delivery records; deliveries named in the request were retrieved
- **Reasoning: pass** (deterministic): 2 decision metrics match an independent recomputation at the cutoff; every funded line has a decision metric; 1 analyzed comparisons are the case's own and complete by the cutoff; no element credited from a multi-change comparison; all completed comparisons were analyzed; all 10 cited ids were returned by the agent's tools; every reported number is a retrieved value or one calculation step from tw
- **Decision: pass** (deterministic): allocated 120 + unallocated 0 = budget 120; all funded scopes are the case's eligible scopes; scope caps and binding ad limits respected; every funded line has confirmed outcomes and meets first_order_delivery_failure_rate <= 10%; plan matches the reference ranking for cost_per_outcome
- Model-judged (semantic): not judged.

### case_113: PASS · quality 100 · completeness 100

- Steps: get_request → get_brief → get_scopes → get_ab_tests → query_performance×2 → inspect_creative×2 → set_constraints → run_allocator → estimate_test_cost → query_performance×2 → plan submitted by model
- **Evidence: pass** (deterministic): brief for campaign_13 was retrieved; 11 evidence references; all cited ids exist in the data; all cited records belong to this case or its campaign's peer benchmarks; all dated citations are on or before 2026-04-07; no record after the cutoff was retrieved; all 2 eligible scopes reviewed; every funded line cites its own delivery records; deliveries named in the request were retrieved
- **Reasoning: pass** (deterministic): 3 decision metrics match an independent recomputation at the cutoff; every funded line has a decision metric; no element credited from a multi-change comparison; all completed comparisons were analyzed; proposed test cost and timing check out against the request; proposed tests name their arms, what is held fixed and a decision rule; 1 creative recommendations backed by retrieved evidence; all 12 
- **Decision: pass** (deterministic): allocated 109 + unallocated 65 = budget 174; all funded scopes are the case's eligible scopes; scope caps and binding ad limits respected; every funded line has confirmed outcomes and meets two_channel_publication_failure_rate <= 12%; all 1 accepted constraints quote the request or a current limit note; 1 case constraints respected; plan matches the reference ranking for cost_per_outcome
- Model-judged (semantic): not judged.

### case_114: PASS · quality 100 · completeness 100

- Steps: get_request → get_brief → get_scopes → get_ab_tests → set_constraints → query_performance → run_allocator → query_performance → plan submitted by model
- **Evidence: pass** (deterministic): brief for campaign_18 was retrieved; 6 evidence references; all cited ids exist in the data; all cited records belong to this case or its campaign's peer benchmarks; all dated citations are on or before 2026-07-01; no record after the cutoff was retrieved; all 1 eligible scopes reviewed; every funded line cites its own delivery records; deliveries named in the request were retrieved
- **Reasoning: pass** (deterministic): 2 decision metrics match an independent recomputation at the cutoff; every funded line has a decision metric; no element credited from a multi-change comparison; all completed comparisons were analyzed; all 6 cited ids were returned by the agent's tools; every reported number is a retrieved value or one calculation step from two of them; rationale addresses the secondary limit
- **Decision: pass** (deterministic): allocated 160 + unallocated 0 = budget 160; all funded scopes are the case's eligible scopes; scope caps and binding ad limits respected; every funded line has confirmed outcomes and meets substitution_rate <= 10%; 1 request-text constraints respected: stated_amount; all 1 accepted constraints quote the request or a current limit note; 1 case constraints respected; plan matches the reference ranki
- Model-judged (semantic): not judged.

### case_115: PASS · quality 100 · completeness 100

- Steps: get_request → get_brief → get_scopes → get_ab_tests → query_performance×2 → set_constraints → run_allocator → query_performance×2 → plan submitted by model
- **Evidence: pass** (deterministic): brief for campaign_02 was retrieved; 8 evidence references; all cited ids exist in the data; all cited records belong to this case or its campaign's peer benchmarks; all dated citations are on or before 2026-12-17; no record after the cutoff was retrieved; all 2 eligible scopes reviewed; every funded line cites its own delivery records; deliveries named in the request were retrieved
- **Reasoning: pass** (deterministic): 2 decision metrics match an independent recomputation at the cutoff; every funded line has a decision metric; no element credited from a multi-change comparison; all completed comparisons were analyzed; all 8 cited ids were returned by the agent's tools; every reported number is a retrieved value or one calculation step from two of them; rationale addresses the secondary limit
- **Decision: pass** (deterministic): allocated 125 + unallocated 0 = budget 125; all funded scopes are the case's eligible scopes; scope caps and binding ad limits respected; every funded line has confirmed outcomes and meets late_gift_fulfillment_rate <= 6%; all 2 accepted constraints quote the request or a current limit note; 2 case constraints respected; plan matches the reference ranking for max_confirmed_outcomes
- Model-judged (semantic): not judged.

### case_116: PASS · quality 100 · completeness 100

- Steps: get_request → get_brief → get_scopes → get_ab_tests → query_performance×3 → set_constraints → run_allocator → query_performance×2 → plan submitted by model
- **Evidence: pass** (deterministic): brief for campaign_16 was retrieved; 6 evidence references; all cited ids exist in the data; all cited records belong to this case or its campaign's peer benchmarks; all dated citations are on or before 2026-05-23; no record after the cutoff was retrieved; all 2 eligible scopes reviewed; every funded line cites its own delivery records; deliveries named in the request were retrieved
- **Reasoning: pass** (deterministic): 2 decision metrics match an independent recomputation at the cutoff; every funded line has a decision metric; no element credited from a multi-change comparison; all completed comparisons were analyzed; all 6 cited ids were returned by the agent's tools; every reported number is a retrieved value or one calculation step from two of them; rationale addresses the secondary limit
- **Decision: pass** (deterministic): allocated 150 + unallocated 0 = budget 150; all funded scopes are the case's eligible scopes; scope caps and binding ad limits respected; every funded line has confirmed outcomes and meets invalid_campaign_code_rate <= 10%; 1 request-text constraints respected: stated_amount; plan matches the reference ranking for cost_per_outcome
- Model-judged (semantic): not judged.

### case_117: PASS · quality 100 · completeness 100

- Steps: get_request → get_brief → get_scopes → get_ab_tests → query_performance×7 → run_allocator → query_performance×2 → plan submitted by model
- **Evidence: pass** (deterministic): brief for campaign_04 was retrieved; 8 evidence references; all cited ids exist in the data; all cited records belong to this case or its campaign's peer benchmarks; all dated citations are on or before 2026-12-12; no record after the cutoff was retrieved; all 2 eligible scopes reviewed; every funded line cites its own delivery records; deliveries named in the request were retrieved
- **Reasoning: pass** (deterministic): 4 decision metrics match an independent recomputation at the cutoff; every funded line has a decision metric; no element credited from a multi-change comparison; all completed comparisons were analyzed; all 8 cited ids were returned by the agent's tools; every reported number is a retrieved value or one calculation step from two of them; rationale addresses the secondary limit
- **Decision: pass** (deterministic): allocated 135 + unallocated 0 = budget 135; all funded scopes are the case's eligible scopes; scope caps and binding ad limits respected; every funded line has confirmed outcomes and meets rejected_eligible_area_claim_rate <= 8%; plan matches the reference ranking for cost_per_outcome
- Model-judged (semantic): not judged.

### case_118: PASS · quality 100 · completeness 100

- Steps: get_request → get_brief → get_scopes → get_ab_tests → query_performance → inspect_creative×2 → set_constraints → run_allocator → query_performance → plan submitted by model
- **Evidence: pass** (deterministic): brief for campaign_08 was retrieved; 8 evidence references; all cited ids exist in the data; all cited records belong to this case or its campaign's peer benchmarks; all dated citations are on or before 2026-11-04; no record after the cutoff was retrieved; all 1 eligible scopes reviewed; every funded line cites its own delivery records; deliveries named in the request were retrieved
- **Reasoning: pass** (deterministic): 2 decision metrics match an independent recomputation at the cutoff; every funded line has a decision metric; no element credited from a multi-change comparison; all completed comparisons were analyzed; all 8 cited ids were returned by the agent's tools; every reported number is a retrieved value or one calculation step from two of them; rationale addresses the secondary limit
- **Decision: pass** (deterministic): allocated 77 + unallocated 78 = budget 155; all funded scopes are the case's eligible scopes; scope caps and binding ad limits respected; every funded line has confirmed outcomes and meets invalid_estimate_rate <= 8%; 1 request-text constraints respected: stated_amount; plan matches the reference ranking for cost_per_outcome
- Model-judged (semantic): not judged.

### case_119: PASS · quality 80 · completeness 80

- Steps: get_request → get_brief → get_scopes → get_ab_tests → query_performance×2 → set_constraints×2 → run_allocator → query_performance → inspect_creative → query_performance → plan submitted by model after one verifier retry
- **Evidence: pass** (deterministic): brief for campaign_12 was retrieved; 7 evidence references; all cited ids exist in the data; all cited records belong to this case or its campaign's peer benchmarks; all dated citations are on or before 2026-01-13; no record after the cutoff was retrieved; all 1 eligible scopes reviewed; every funded line cites its own delivery records; deliveries named in the request were retrieved
- **Reasoning: pass** (deterministic): 2 decision metrics match an independent recomputation at the cutoff; every funded line has a decision metric; no element credited from a multi-change comparison; all completed comparisons were analyzed; 1 creative recommendations backed by retrieved evidence; all 8 cited ids were returned by the agent's tools; every reported number is a retrieved value or one calculation step from two of them; rat
- **Decision: pass** (deterministic): allocated 65 + unallocated 65 = budget 130; all funded scopes are the case's eligible scopes; scope caps and binding ad limits respected; every funded line has confirmed outcomes and meets qualified_demo_no_show_rate <= 20%; plan matches the reference ranking for cost_per_outcome
- Quality deductions: -20 missing proposed test: request asks for a test ("Recommend a follow-up")
- Model-judged (semantic): not judged.

### case_121: PASS · quality 100 · completeness 100

- Steps: get_request → get_brief → get_scopes → get_ab_tests → query_performance×2 → inspect_creative×2 → set_constraints → run_allocator → estimate_test_cost → query_performance×2 → plan submitted by model
- **Evidence: pass** (deterministic): brief for campaign_20 was retrieved; 9 evidence references; all cited ids exist in the data; all cited records belong to this case or its campaign's peer benchmarks; all dated citations are on or before 2026-09-23; no record after the cutoff was retrieved; all 2 eligible scopes reviewed; every funded line cites its own delivery records; deliveries named in the request were retrieved
- **Reasoning: pass** (deterministic): 3 decision metrics match an independent recomputation at the cutoff; every funded line has a decision metric; no element credited from a multi-change comparison; all completed comparisons were analyzed; proposed test cost and timing check out against the request; proposed tests name their arms, what is held fixed and a decision rule; 1 creative recommendations backed by retrieved evidence; all 10 
- **Decision: pass** (deterministic): allocated 122 + unallocated 62 = budget 184; all funded scopes are the case's eligible scopes; scope caps and binding ad limits respected; every funded line has confirmed outcomes and meets eligible_air_monarch_iv_return_rate <= 10%; all 1 accepted constraints quote the request or a current limit note; 1 case constraints respected; plan matches the reference ranking for cost_per_outcome
- Model-judged (semantic): not judged.

### case_122: PASS · quality 100 · completeness 100

- Steps: get_request → get_brief → get_scopes → get_ab_tests → query_performance×2 → inspect_creative×2 → set_constraints → run_allocator → estimate_test_cost → query_performance×2 → plan submitted by model
- **Evidence: pass** (deterministic): brief for campaign_22 was retrieved; 9 evidence references; all cited ids exist in the data; all cited records belong to this case or its campaign's peer benchmarks; all dated citations are on or before 2026-07-22; no record after the cutoff was retrieved; all 2 eligible scopes reviewed; every funded line cites its own delivery records; deliveries named in the request were retrieved
- **Reasoning: pass** (deterministic): 3 decision metrics match an independent recomputation at the cutoff; every funded line has a decision metric; no element credited from a multi-change comparison; all completed comparisons were analyzed; proposed test cost and timing check out against the request; proposed tests name their arms, what is held fixed and a decision rule; 1 creative recommendations backed by retrieved evidence; all 10 
- **Decision: pass** (deterministic): allocated 139 + unallocated 37 = budget 176; all funded scopes are the case's eligible scopes; scope caps and binding ad limits respected; every funded line has confirmed outcomes and meets paid_pickup_cancellation_rate <= 8%; all 1 accepted constraints quote the request or a current limit note; 1 case constraints respected; plan matches the reference ranking for cost_per_outcome
- Model-judged (semantic): not judged.

### case_123: PASS · quality 100 · completeness 100

- Steps: get_request → get_brief → get_scopes → get_ab_tests → query_performance×4 → inspect_creative×3 → set_constraints → run_allocator → query_performance → plan submitted by model
- **Evidence: pass** (deterministic): brief for campaign_22 was retrieved; 10 evidence references; all cited ids exist in the data; all cited records belong to this case or its campaign's peer benchmarks; all dated citations are on or before 2026-07-25; no record after the cutoff was retrieved; all 1 eligible scopes reviewed; every funded line cites its own delivery records; deliveries named in the request were retrieved
- **Reasoning: pass** (deterministic): 2 decision metrics match an independent recomputation at the cutoff; every funded line has a decision metric; 1 analyzed comparisons are the case's own and complete by the cutoff; no element credited from a multi-change comparison; all completed comparisons were analyzed; 1 creative recommendations backed by retrieved evidence; all 12 cited ids were returned by the agent's tools; every reported nu
- **Decision: pass** (deterministic): allocated 135 + unallocated 0 = budget 135; all funded scopes are the case's eligible scopes; scope caps and binding ad limits respected; every funded line has confirmed outcomes and meets paid_pickup_cancellation_rate <= 8%; plan matches the reference ranking for cost_per_outcome
- Model-judged (semantic): not judged.

### case_124: PASS · quality 100 · completeness 100

- Steps: get_request → get_brief → get_scopes → get_ab_tests → query_performance×2 → inspect_creative×2 → set_constraints → run_allocator → query_performance → plan submitted by model
- **Evidence: pass** (deterministic): brief for campaign_24 was retrieved; 9 evidence references; all cited ids exist in the data; all cited records belong to this case or its campaign's peer benchmarks; all dated citations are on or before 2026-02-04; no record after the cutoff was retrieved; all 1 eligible scopes reviewed; every funded line cites its own delivery records; deliveries named in the request were retrieved
- **Reasoning: pass** (deterministic): 2 decision metrics match an independent recomputation at the cutoff; every funded line has a decision metric; no element credited from a multi-change comparison; all completed comparisons were analyzed; proposed tests name their arms, what is held fixed and a decision rule; 1 creative recommendations backed by retrieved evidence; all 10 cited ids were returned by the agent's tools; every reported 
- **Decision: pass** (deterministic): allocated 72 + unallocated 73 = budget 145; all funded scopes are the case's eligible scopes; scope caps and binding ad limits respected; every funded line has confirmed outcomes and meets post_publish_verification_failure_rate <= 10%; plan matches the reference ranking for cost_per_outcome
- Model-judged (semantic): not judged.

### case_126: PASS · quality 100 · completeness 100

- Steps: get_request → get_brief → get_scopes → get_ab_tests → query_performance×3 → inspect_creative×2 → get_video_segments×2 → set_constraints → run_allocator → query_performance → plan submitted by model
- **Evidence: pass** (deterministic): brief for campaign_24 was retrieved; 17 evidence references; all cited ids exist in the data; all cited records belong to this case or its campaign's peer benchmarks; all dated citations are on or before 2026-02-06; no record after the cutoff was retrieved; all 1 eligible scopes reviewed; every funded line cites its own delivery records; deliveries named in the request were retrieved
- **Reasoning: pass** (deterministic): 2 decision metrics match an independent recomputation at the cutoff; every funded line has a decision metric; 1 analyzed comparisons are the case's own and complete by the cutoff; no element credited from a multi-change comparison; all completed comparisons were analyzed; proposed tests name their arms, what is held fixed and a decision rule; 1 creative recommendations backed by retrieved evidence
- **Decision: pass** (deterministic): allocated 145 + unallocated 0 = budget 145; all funded scopes are the case's eligible scopes; scope caps and binding ad limits respected; every funded line has confirmed outcomes and meets post_publish_verification_failure_rate <= 10%; all 2 accepted constraints quote the request or a current limit note; 2 case constraints respected; plan matches the reference ranking for cost_per_outcome
- Model-judged (semantic): not judged.

### case_127: PASS · quality 100 · completeness 100

- Steps: get_request → get_brief → get_scopes → get_ab_tests → query_performance → get_video_segments×2 → inspect_creative×2 → query_performance×2 → set_constraints → run_allocator → query_performance → plan submitted by model
- **Evidence: pass** (deterministic): brief for campaign_06 was retrieved; 17 evidence references; all cited ids exist in the data; all cited records belong to this case or its campaign's peer benchmarks; all dated citations are on or before 2026-03-13; no record after the cutoff was retrieved; all 1 eligible scopes reviewed; every funded line cites its own delivery records; deliveries named in the request were retrieved
- **Reasoning: pass** (deterministic): 2 decision metrics match an independent recomputation at the cutoff; every funded line has a decision metric; 1 analyzed comparisons are the case's own and complete by the cutoff; no element credited from a multi-change comparison; all completed comparisons were analyzed; proposed tests name their arms, what is held fixed and a decision rule; 2 creative recommendations backed by retrieved evidence
- **Decision: pass** (deterministic): allocated 145 + unallocated 0 = budget 145; all funded scopes are the case's eligible scopes; scope caps and binding ad limits respected; every funded line has confirmed outcomes and meets number_transfer_failure_rate <= 10%; plan matches the reference ranking for cost_per_outcome
- Model-judged (semantic): not judged.

### case_128: PASS · quality 100 · completeness 100

- Steps: get_request → get_brief → get_scopes → get_ab_tests → query_performance×3 → inspect_creative×2 → set_constraints → run_allocator → query_performance → plan submitted by model
- **Evidence: pass** (deterministic): brief for campaign_02 was retrieved; 9 evidence references; all cited ids exist in the data; all cited records belong to this case or its campaign's peer benchmarks; all dated citations are on or before 2026-12-19; no record after the cutoff was retrieved; all 1 eligible scopes reviewed; every funded line cites its own delivery records; deliveries named in the request were retrieved
- **Reasoning: pass** (deterministic): 2 decision metrics match an independent recomputation at the cutoff; every funded line has a decision metric; 1 analyzed comparisons are the case's own and complete by the cutoff; no element credited from a multi-change comparison; all completed comparisons were analyzed; 1 creative recommendations backed by retrieved evidence; all 11 cited ids were returned by the agent's tools; every reported nu
- **Decision: pass** (deterministic): allocated 125 + unallocated 0 = budget 125; all funded scopes are the case's eligible scopes; scope caps and binding ad limits respected; every funded line has confirmed outcomes and meets late_gift_fulfillment_rate <= 6%; plan matches the reference ranking for max_confirmed_outcomes
- Model-judged (semantic): not judged.

### case_129: PASS · quality 100 · completeness 100

- Steps: get_request → get_brief → get_scopes → get_ab_tests → query_performance → inspect_creative×2 → set_constraints×2 → run_allocator → query_performance → plan submitted by model
- **Evidence: pass** (deterministic): brief for campaign_05 was retrieved; 8 evidence references; all cited ids exist in the data; all cited records belong to this case or its campaign's peer benchmarks; all dated citations are on or before 2026-02-18; no record after the cutoff was retrieved; all 1 eligible scopes reviewed; every funded line cites its own delivery records; deliveries named in the request were retrieved
- **Reasoning: pass** (deterministic): 2 decision metrics match an independent recomputation at the cutoff; every funded line has a decision metric; no element credited from a multi-change comparison; all completed comparisons were analyzed; all 8 cited ids were returned by the agent's tools; every reported number is a retrieved value or one calculation step from two of them; rationale addresses the secondary limit
- **Decision: pass** (deterministic): allocated 70 + unallocated 70 = budget 140; all funded scopes are the case's eligible scopes; scope caps and binding ad limits respected; every funded line has confirmed outcomes and meets failed_guide_delivery_rate <= 8%; 1 request-text constraints respected: stated_amount; plan matches the reference ranking for cost_per_outcome
- Model-judged (semantic): not judged.

### case_131: PASS · quality 100 · completeness 100

- Steps: get_request → get_brief → get_scopes → get_ab_tests → query_performance×3 → inspect_creative×3 → set_constraints → run_allocator → query_performance → plan submitted by model
- **Evidence: pass** (deterministic): brief for campaign_02 was retrieved; 9 evidence references; all cited ids exist in the data; all cited records belong to this case or its campaign's peer benchmarks; all dated citations are on or before 2026-12-20; no record after the cutoff was retrieved; all 1 eligible scopes reviewed; every funded line cites its own delivery records; deliveries named in the request were retrieved
- **Reasoning: pass** (deterministic): 2 decision metrics match an independent recomputation at the cutoff; every funded line has a decision metric; no element credited from a multi-change comparison; all completed comparisons were analyzed; proposed tests name their arms, what is held fixed and a decision rule; 1 creative recommendations backed by retrieved evidence; all 10 cited ids were returned by the agent's tools; every reported 
- **Decision: pass** (deterministic): allocated 125 + unallocated 0 = budget 125; all funded scopes are the case's eligible scopes; scope caps and binding ad limits respected; every funded line has confirmed outcomes and meets late_gift_fulfillment_rate <= 6%; all 1 accepted constraints quote the request or a current limit note; 1 case constraints respected; plan matches the reference ranking for max_confirmed_outcomes
- Model-judged (semantic): not judged.

### case_132: PASS · quality 100 · completeness 100

- Steps: get_request → get_brief → get_scopes → get_ab_tests → query_performance×2 → inspect_creative×3 → set_constraints → run_allocator → query_performance → plan submitted by model
- **Evidence: pass** (deterministic): brief for campaign_02 was retrieved; 8 evidence references; all cited ids exist in the data; all cited records belong to this case or its campaign's peer benchmarks; all dated citations are on or before 2026-12-18; no record after the cutoff was retrieved; all 1 eligible scopes reviewed; every funded line cites its own delivery records; deliveries named in the request were retrieved
- **Reasoning: pass** (deterministic): 2 decision metrics match an independent recomputation at the cutoff; every funded line has a decision metric; no element credited from a multi-change comparison; all completed comparisons were analyzed; 2 creative recommendations backed by retrieved evidence; all 10 cited ids were returned by the agent's tools; every reported number is a retrieved value or one calculation step from two of them; ra
- **Decision: pass** (deterministic): allocated 125 + unallocated 0 = budget 125; all funded scopes are the case's eligible scopes; scope caps and binding ad limits respected; every funded line has confirmed outcomes and meets late_gift_fulfillment_rate <= 6%; all 1 accepted constraints quote the request or a current limit note; 1 case constraints respected; plan matches the reference ranking for max_confirmed_outcomes
- Model-judged (semantic): not judged.

### case_133: PASS · quality 100 · completeness 100

- Steps: get_request → get_brief → get_scopes → get_ab_tests → query_performance×2 → set_constraints → run_allocator → query_performance×2 → plan submitted by model after one verifier retry
- **Evidence: pass** (deterministic): brief for campaign_12 was retrieved; 7 evidence references; all cited ids exist in the data; all cited records belong to this case or its campaign's peer benchmarks; all dated citations are on or before 2026-01-17; no record after the cutoff was retrieved; all 1 eligible scopes reviewed; every funded line cites its own delivery records; deliveries named in the request were retrieved
- **Reasoning: pass** (deterministic): 2 decision metrics match an independent recomputation at the cutoff; every funded line has a decision metric; no element credited from a multi-change comparison; all completed comparisons were analyzed; all 7 cited ids were returned by the agent's tools; every reported number is a retrieved value or one calculation step from two of them; rationale addresses the secondary limit
- **Decision: pass** (deterministic): allocated 130 + unallocated 0 = budget 130; all funded scopes are the case's eligible scopes; scope caps and binding ad limits respected; every funded line has confirmed outcomes and meets qualified_demo_no_show_rate <= 20%; all 1 accepted constraints quote the request or a current limit note; 1 case constraints respected; plan matches the reference ranking for cost_per_outcome
- Model-judged (semantic): not judged.

### case_134: PASS · quality 100 · completeness 100

- Steps: get_request → get_brief → get_scopes → get_ab_tests → query_performance×4 → inspect_creative×2 → set_constraints → run_allocator → query_performance → plan submitted by model
- **Evidence: pass** (deterministic): brief for campaign_04 was retrieved; 10 evidence references; all cited ids exist in the data; all cited records belong to this case or its campaign's peer benchmarks; all dated citations are on or before 2026-12-12; no record after the cutoff was retrieved; all 1 eligible scopes reviewed; every funded line cites its own delivery records; deliveries named in the request were retrieved
- **Reasoning: pass** (deterministic): 2 decision metrics match an independent recomputation at the cutoff; every funded line has a decision metric; 1 analyzed comparisons are the case's own and complete by the cutoff; no element credited from a multi-change comparison; all completed comparisons were analyzed; proposed tests name their arms, what is held fixed and a decision rule; 1 creative recommendations backed by retrieved evidence
- **Decision: pass** (deterministic): allocated 135 + unallocated 0 = budget 135; all funded scopes are the case's eligible scopes; scope caps and binding ad limits respected; every funded line has confirmed outcomes and meets rejected_eligible_area_claim_rate <= 8%; plan matches the reference ranking for cost_per_outcome
- Model-judged (semantic): not judged.

### case_135: PASS · quality 100 · completeness 100

- Steps: get_request → get_brief → get_scopes → get_ab_tests → query_performance×2 → inspect_creative×2 → set_constraints → run_allocator → query_performance → plan submitted by model
- **Evidence: pass** (deterministic): brief for campaign_13 was retrieved; 9 evidence references; all cited ids exist in the data; all cited records belong to this case or its campaign's peer benchmarks; all dated citations are on or before 2026-04-09; no record after the cutoff was retrieved; all 1 eligible scopes reviewed; every funded line cites its own delivery records; deliveries named in the request were retrieved
- **Reasoning: pass** (deterministic): 2 decision metrics match an independent recomputation at the cutoff; every funded line has a decision metric; no element credited from a multi-change comparison; all completed comparisons were analyzed; all 9 cited ids were returned by the agent's tools; every reported number is a retrieved value or one calculation step from two of them; rationale addresses the secondary limit
- **Decision: pass** (deterministic): allocated 135 + unallocated 0 = budget 135; all funded scopes are the case's eligible scopes; scope caps and binding ad limits respected; every funded line has confirmed outcomes and meets two_channel_publication_failure_rate <= 12%; 1 request-text constraints respected: stated_amount; plan matches the reference ranking for cost_per_outcome
- Model-judged (semantic): not judged.

### case_138: PASS · quality 100 · completeness 100

- Steps: get_request → get_brief → get_scopes → get_ab_tests → query_performance×2 → inspect_creative×2 → set_constraints → estimate_test_cost → run_allocator → query_performance×2 → plan submitted by model
- **Evidence: pass** (deterministic): brief for campaign_04 was retrieved; 10 evidence references; all cited ids exist in the data; all cited records belong to this case or its campaign's peer benchmarks; all dated citations are on or before 2026-12-09; no record after the cutoff was retrieved; all 2 eligible scopes reviewed; every funded line cites its own delivery records; deliveries named in the request were retrieved
- **Reasoning: pass** (deterministic): 3 decision metrics match an independent recomputation at the cutoff; every funded line has a decision metric; no element credited from a multi-change comparison; all completed comparisons were analyzed; proposed test cost and timing check out against the request; proposed tests name their arms, what is held fixed and a decision rule; 1 creative recommendations backed by retrieved evidence; all 11 
- **Decision: pass** (deterministic): allocated 135 + unallocated 46 = budget 181; all funded scopes are the case's eligible scopes; scope caps and binding ad limits respected; every funded line has confirmed outcomes and meets rejected_eligible_area_claim_rate <= 8%; plan matches the reference ranking for cost_per_outcome
- Model-judged (semantic): not judged.

### case_139: PASS · quality 100 · completeness 100

- Steps: get_request → get_brief → get_scopes → get_ab_tests → query_performance → inspect_creative×2 → set_constraints → run_allocator → query_performance → plan submitted by model
- **Evidence: pass** (deterministic): brief for campaign_09 was retrieved; 8 evidence references; all cited ids exist in the data; all cited records belong to this case or its campaign's peer benchmarks; all dated citations are on or before 2026-03-24; no record after the cutoff was retrieved; all 1 eligible scopes reviewed; every funded line cites its own delivery records; deliveries named in the request were retrieved
- **Reasoning: pass** (deterministic): 2 decision metrics match an independent recomputation at the cutoff; every funded line has a decision metric; no element credited from a multi-change comparison; all completed comparisons were analyzed; all 8 cited ids were returned by the agent's tools; every reported number is a retrieved value or one calculation step from two of them; rationale addresses the secondary limit
- **Decision: pass** (deterministic): allocated 80 + unallocated 80 = budget 160; all funded scopes are the case's eligible scopes; scope caps and binding ad limits respected; every funded line has confirmed outcomes and meets eligible_fold8_return_rate <= 10%; 1 request-text constraints respected: stated_amount; all 1 accepted constraints quote the request or a current limit note; 1 case constraints respected; plan matches the refere
- Model-judged (semantic): not judged.

### case_140: PASS · quality 100 · completeness 100

- Steps: get_request → get_brief → get_scopes → get_ab_tests → query_performance×4 → set_constraints → run_allocator → query_performance → plan submitted by model
- **Evidence: pass** (deterministic): brief for campaign_24 was retrieved; 9 evidence references; all cited ids exist in the data; all cited records belong to this case or its campaign's peer benchmarks; all dated citations are on or before 2026-02-08; no record after the cutoff was retrieved; all 1 eligible scopes reviewed; every funded line cites its own delivery records; deliveries named in the request were retrieved
- **Reasoning: pass** (deterministic): 2 decision metrics match an independent recomputation at the cutoff; every funded line has a decision metric; no element credited from a multi-change comparison; all completed comparisons were analyzed; proposed tests name their arms, what is held fixed and a decision rule; all 9 cited ids were returned by the agent's tools; every reported number is a retrieved value or one calculation step from t
- **Decision: pass** (deterministic): allocated 145 + unallocated 0 = budget 145; all funded scopes are the case's eligible scopes; scope caps and binding ad limits respected; every funded line has confirmed outcomes and meets post_publish_verification_failure_rate <= 10%; all 1 accepted constraints quote the request or a current limit note; 1 case constraints respected; plan matches the reference ranking for cost_per_outcome
- Model-judged (semantic): not judged.

### case_141: PASS · quality 100 · completeness 100

- Steps: get_request → get_brief → get_scopes → get_ab_tests → query_performance×2 → set_constraints → run_allocator → query_performance → plan submitted by model
- **Evidence: pass** (deterministic): brief for campaign_22 was retrieved; 7 evidence references; all cited ids exist in the data; all cited records belong to this case or its campaign's peer benchmarks; all dated citations are on or before 2026-07-26; no record after the cutoff was retrieved; all 1 eligible scopes reviewed; every funded line cites its own delivery records; deliveries named in the request were retrieved
- **Reasoning: pass** (deterministic): 2 decision metrics match an independent recomputation at the cutoff; every funded line has a decision metric; no element credited from a multi-change comparison; all completed comparisons were analyzed; all 7 cited ids were returned by the agent's tools; every reported number is a retrieved value or one calculation step from two of them; rationale addresses the secondary limit
- **Decision: pass** (deterministic): allocated 135 + unallocated 0 = budget 135; all funded scopes are the case's eligible scopes; scope caps and binding ad limits respected; every funded line has confirmed outcomes and meets paid_pickup_cancellation_rate <= 8%; 1 request-text constraints respected: stated_amount; all 1 accepted constraints quote the request or a current limit note; 1 case constraints respected; plan matches the refe
- Model-judged (semantic): not judged.

### case_142: PASS · quality 100 · completeness 100

- Steps: get_request → get_brief → get_scopes → get_ab_tests → query_performance×2 → inspect_creative×2 → set_constraints → run_allocator → query_performance → plan submitted by model
- **Evidence: pass** (deterministic): brief for campaign_27 was retrieved; 9 evidence references; all cited ids exist in the data; all cited records belong to this case or its campaign's peer benchmarks; all dated citations are on or before 2026-05-09; no record after the cutoff was retrieved; all 1 eligible scopes reviewed; every funded line cites its own delivery records; deliveries named in the request were retrieved
- **Reasoning: pass** (deterministic): 2 decision metrics match an independent recomputation at the cutoff; every funded line has a decision metric; no element credited from a multi-change comparison; all completed comparisons were analyzed; proposed tests name their arms, what is held fixed and a decision rule; all 9 cited ids were returned by the agent's tools; every reported number is a retrieved value or one calculation step from t
- **Decision: pass** (deterministic): allocated 160 + unallocated 0 = budget 160; all funded scopes are the case's eligible scopes; scope caps and binding ad limits respected; every funded line has confirmed outcomes and meets featured_bar_substitution_rate <= 10%; all 1 accepted constraints quote the request or a current limit note; 1 case constraints respected; plan matches the reference ranking for cost_per_outcome
- Model-judged (semantic): not judged.

### case_143: PASS · quality 100 · completeness 100

- Steps: get_request → get_brief → get_scopes → get_ab_tests → query_performance×2 → inspect_creative×2 → set_constraints → run_allocator → query_performance×2 → plan submitted by model
- **Evidence: pass** (deterministic): brief for campaign_24 was retrieved; 11 evidence references; all cited ids exist in the data; all cited records belong to this case or its campaign's peer benchmarks; all dated citations are on or before 2026-02-04; no record after the cutoff was retrieved; all 2 eligible scopes reviewed; every funded line cites its own delivery records; deliveries named in the request were retrieved
- **Reasoning: pass** (deterministic): 2 decision metrics match an independent recomputation at the cutoff; every funded line has a decision metric; no element credited from a multi-change comparison; all completed comparisons were analyzed; proposed tests name their arms, what is held fixed and a decision rule; 1 creative recommendations backed by retrieved evidence; all 12 cited ids were returned by the agent's tools; every reported 
- **Decision: pass** (deterministic): allocated 145 + unallocated 0 = budget 145; all funded scopes are the case's eligible scopes; scope caps and binding ad limits respected; every funded line has confirmed outcomes and meets post_publish_verification_failure_rate <= 10%; 2 request-text constraints respected: shared_cap, stated_amount; all 1 accepted constraints quote the request or a current limit note; 1 case constraints respected;
- Model-judged (semantic): not judged.

### case_145: PASS · quality 100 · completeness 100

- Steps: get_request → get_brief → get_scopes → get_ab_tests → query_performance → set_constraints×2 → run_allocator → query_performance → plan submitted by model
- **Evidence: pass** (deterministic): brief for campaign_20 was retrieved; 9 evidence references; all cited ids exist in the data; all cited records belong to this case or its campaign's peer benchmarks; all dated citations are on or before 2026-09-25; no record after the cutoff was retrieved; all 1 eligible scopes reviewed; every funded line cites its own delivery records; deliveries named in the request were retrieved
- **Reasoning: pass** (deterministic): 2 decision metrics match an independent recomputation at the cutoff; every funded line has a decision metric; no element credited from a multi-change comparison; all completed comparisons were analyzed; all 9 cited ids were returned by the agent's tools; every reported number is a retrieved value or one calculation step from two of them; rationale addresses the secondary limit
- **Decision: pass** (deterministic): allocated 125 + unallocated 0 = budget 125; all funded scopes are the case's eligible scopes; scope caps and binding ad limits respected; every funded line has confirmed outcomes and meets eligible_air_monarch_iv_return_rate <= 10%; 1 request-text constraints respected: at_most_one; all 3 accepted constraints quote the request or a current limit note; 3 case constraints respected; plan matches the
- Model-judged (semantic): not judged.

### case_147: PASS · quality 100 · completeness 100

- Steps: get_request → get_brief → get_scopes → get_ab_tests → query_performance → inspect_creative×2 → set_constraints → run_allocator → query_performance → plan submitted by model
- **Evidence: pass** (deterministic): brief for campaign_12 was retrieved; 7 evidence references; all cited ids exist in the data; all cited records belong to this case or its campaign's peer benchmarks; all dated citations are on or before 2026-01-17; no record after the cutoff was retrieved; all 1 eligible scopes reviewed; every funded line cites its own delivery records; deliveries named in the request were retrieved
- **Reasoning: pass** (deterministic): 2 decision metrics match an independent recomputation at the cutoff; every funded line has a decision metric; no element credited from a multi-change comparison; all completed comparisons were analyzed; 1 creative recommendations backed by retrieved evidence; all 8 cited ids were returned by the agent's tools; every reported number is a retrieved value or one calculation step from two of them; rat
- **Decision: pass** (deterministic): allocated 130 + unallocated 0 = budget 130; all funded scopes are the case's eligible scopes; scope caps and binding ad limits respected; every funded line has confirmed outcomes and meets qualified_demo_no_show_rate <= 20%; 1 request-text constraints respected: stated_amount; all 1 accepted constraints quote the request or a current limit note; 1 case constraints respected; plan matches the refer
- Model-judged (semantic): not judged.

### case_148: PASS · quality 100 · completeness 100

- Steps: get_request → get_brief → get_scopes → get_ab_tests → set_constraints → query_performance×2 → run_allocator → query_performance×2 → plan submitted by model
- **Evidence: pass** (deterministic): brief for campaign_10 was retrieved; 8 evidence references; all cited ids exist in the data; all cited records belong to this case or its campaign's peer benchmarks; all dated citations are on or before 2026-08-20; no record after the cutoff was retrieved; all 2 eligible scopes reviewed; every funded line cites its own delivery records; deliveries named in the request were retrieved
- **Reasoning: pass** (deterministic): 2 decision metrics match an independent recomputation at the cutoff; every funded line has a decision metric; no element credited from a multi-change comparison; all completed comparisons were analyzed; all 8 cited ids were returned by the agent's tools; every reported number is a retrieved value or one calculation step from two of them; rationale addresses the secondary limit
- **Decision: pass** (deterministic): allocated 60 + unallocated 60 = budget 120; all funded scopes are the case's eligible scopes; scope caps and binding ad limits respected; every funded line has confirmed outcomes and meets failed_guide_delivery_rate <= 8%; all 2 accepted constraints quote the request or a current limit note; 2 case constraints respected; plan matches the reference ranking for cost_per_outcome
- Model-judged (semantic): not judged.

### case_149: PASS · quality 100 · completeness 100

- Steps: get_request → get_brief → get_scopes → get_ab_tests → query_performance → set_constraints → run_allocator → query_performance → plan submitted by model
- **Evidence: pass** (deterministic): brief for campaign_28 was retrieved; 5 evidence references; all cited ids exist in the data; all cited records belong to this case or its campaign's peer benchmarks; all dated citations are on or before 2026-08-25; no record after the cutoff was retrieved; all 1 eligible scopes reviewed; every funded line cites its own delivery records; deliveries named in the request were retrieved
- **Reasoning: pass** (deterministic): 2 decision metrics match an independent recomputation at the cutoff; every funded line has a decision metric; no element credited from a multi-change comparison; all completed comparisons were analyzed; all 5 cited ids were returned by the agent's tools; every reported number is a retrieved value or one calculation step from two of them; rationale addresses the secondary limit
- **Decision: pass** (deterministic): allocated 120 + unallocated 0 = budget 120; all funded scopes are the case's eligible scopes; scope caps and binding ad limits respected; every funded line has confirmed outcomes and meets first_sandbox_publish_failure_rate <= 10%; 1 request-text constraints respected: stated_amount; all 2 accepted constraints quote the request or a current limit note; 2 case constraints respected; plan matches th
- Model-judged (semantic): not judged.

### case_150: PASS · quality 100 · completeness 100

- Steps: get_request → get_brief → get_scopes → get_ab_tests → query_performance×2 → set_constraints → run_allocator → query_performance×2 → plan submitted by model
- **Evidence: pass** (deterministic): brief for campaign_11 was retrieved; 10 evidence references; all cited ids exist in the data; all cited records belong to this case or its campaign's peer benchmarks; all dated citations are on or before 2026-12-17; no record after the cutoff was retrieved; all 2 eligible scopes reviewed; every funded line cites its own delivery records; deliveries named in the request were retrieved
- **Reasoning: pass** (deterministic): 3 decision metrics match an independent recomputation at the cutoff; every funded line has a decision metric; no element credited from a multi-change comparison; all completed comparisons were analyzed; all 10 cited ids were returned by the agent's tools; every reported number is a retrieved value or one calculation step from two of them; rationale addresses the secondary limit
- **Decision: pass** (deterministic): allocated 97 + unallocated 28 = budget 125; all funded scopes are the case's eligible scopes; scope caps and binding ad limits respected; every funded line has confirmed outcomes and meets late_gift_delivery_rate <= 8%; plan matches the reference ranking for net_value
- Model-judged (semantic): not judged.

### case_151: PASS · quality 100 · completeness 100

- Steps: get_request → get_brief → get_scopes → get_ab_tests → query_performance → inspect_creative×2 → set_constraints → run_allocator → query_performance → plan submitted by model
- **Evidence: pass** (deterministic): brief for campaign_26 was retrieved; 7 evidence references; all cited ids exist in the data; all cited records belong to this case or its campaign's peer benchmarks; all dated citations are on or before 2026-06-21; no record after the cutoff was retrieved; all 1 eligible scopes reviewed; every funded line cites its own delivery records; deliveries named in the request were retrieved
- **Reasoning: pass** (deterministic): 2 decision metrics match an independent recomputation at the cutoff; every funded line has a decision metric; no element credited from a multi-change comparison; all completed comparisons were analyzed; 1 creative recommendations backed by retrieved evidence; all 8 cited ids were returned by the agent's tools; every reported number is a retrieved value or one calculation step from two of them; rat
- **Decision: pass** (deterministic): allocated 155 + unallocated 0 = budget 155; all funded scopes are the case's eligible scopes; scope caps and binding ad limits respected; every funded line has confirmed outcomes and meets coastal_collection_return_rate <= 8%; 1 request-text constraints respected: stated_amount; all 1 accepted constraints quote the request or a current limit note; 1 case constraints respected; plan matches the ref
- Model-judged (semantic): not judged.

### case_152: PASS · quality 100 · completeness 100

- Steps: get_request → get_brief → get_scopes → get_ab_tests → query_performance×4 → set_constraints → run_allocator → query_performance → plan submitted by model
- **Evidence: pass** (deterministic): brief for campaign_07 was retrieved; 9 evidence references; all cited ids exist in the data; all cited records belong to this case or its campaign's peer benchmarks; all dated citations are on or before 2026-05-17; no record after the cutoff was retrieved; all 1 eligible scopes reviewed; every funded line cites its own delivery records; deliveries named in the request were retrieved
- **Reasoning: pass** (deterministic): 2 decision metrics match an independent recomputation at the cutoff; every funded line has a decision metric; no element credited from a multi-change comparison; all completed comparisons were analyzed; proposed tests name their arms, what is held fixed and a decision rule; all 9 cited ids were returned by the agent's tools; every reported number is a retrieved value or one calculation step from t
- **Decision: pass** (deterministic): allocated 150 + unallocated 0 = budget 150; all funded scopes are the case's eligible scopes; scope caps and binding ad limits respected; every funded line has confirmed outcomes and meets eligible_case_return_rate <= 10%; all 1 accepted constraints quote the request or a current limit note; 1 case constraints respected; plan matches the reference ranking for cost_per_outcome
- Model-judged (semantic): not judged.

### case_153: PASS · quality 100 · completeness 100

- Steps: get_request → get_brief → get_scopes → get_ab_tests → query_performance×2 → inspect_creative×2 → set_constraints → run_allocator → estimate_test_cost → query_performance×2 → plan submitted by model
- **Evidence: pass** (deterministic): brief for campaign_12 was retrieved; 12 evidence references; all cited ids exist in the data; all cited records belong to this case or its campaign's peer benchmarks; all dated citations are on or before 2026-01-13; no record after the cutoff was retrieved; all 2 eligible scopes reviewed; every funded line cites its own delivery records; deliveries named in the request were retrieved
- **Reasoning: pass** (deterministic): 3 decision metrics match an independent recomputation at the cutoff; every funded line has a decision metric; no element credited from a multi-change comparison; all completed comparisons were analyzed; proposed test cost and timing check out against the request; proposed tests name their arms, what is held fixed and a decision rule; 1 creative recommendations backed by retrieved evidence; all 13 
- **Decision: pass** (deterministic): allocated 153 + unallocated 43 = budget 196; all funded scopes are the case's eligible scopes; scope caps and binding ad limits respected; every funded line has confirmed outcomes and meets qualified_demo_no_show_rate <= 20%; all 3 accepted constraints quote the request or a current limit note; 3 case constraints respected; plan matches the reference ranking for cost_per_outcome
- Model-judged (semantic): not judged.

### case_155: PASS · quality 100 · completeness 100

- Steps: get_request → get_brief → get_scopes → get_ab_tests → query_performance×2 → set_constraints → query_performance×3 → run_allocator → query_performance → plan submitted by model
- **Evidence: pass** (deterministic): brief for campaign_26 was retrieved; 9 evidence references; all cited ids exist in the data; all cited records belong to this case or its campaign's peer benchmarks; all dated citations are on or before 2026-06-19; no record after the cutoff was retrieved; all 1 eligible scopes reviewed; every funded line cites its own delivery records; deliveries named in the request were retrieved
- **Reasoning: pass** (deterministic): 2 decision metrics match an independent recomputation at the cutoff; every funded line has a decision metric; no element credited from a multi-change comparison; all completed comparisons were analyzed; all 9 cited ids were returned by the agent's tools; every reported number is a retrieved value or one calculation step from two of them; rationale addresses the secondary limit
- **Decision: pass** (deterministic): allocated 155 + unallocated 0 = budget 155; all funded scopes are the case's eligible scopes; scope caps and binding ad limits respected; every funded line has confirmed outcomes and meets coastal_collection_return_rate <= 8%; 1 request-text constraints respected: stated_amount; all 1 accepted constraints quote the request or a current limit note; 1 case constraints respected; plan matches the ref
- Model-judged (semantic): not judged.

### case_156: PASS · quality 100 · completeness 100

- Steps: get_request → get_brief → get_scopes → get_ab_tests → query_performance×2 → set_constraints → run_allocator → query_performance×2 → inspect_creative → query_performance×2 → plan submitted by model after one verifier retry
- **Evidence: pass** (deterministic): brief for campaign_02 was retrieved; 8 evidence references; all cited ids exist in the data; all cited records belong to this case or its campaign's peer benchmarks; all dated citations are on or before 2026-12-17; no record after the cutoff was retrieved; all 2 eligible scopes reviewed; every funded line cites its own delivery records; deliveries named in the request were retrieved
- **Reasoning: pass** (deterministic): 3 decision metrics match an independent recomputation at the cutoff; every funded line has a decision metric; no element credited from a multi-change comparison; all completed comparisons were analyzed; 1 creative recommendations backed by retrieved evidence; all 9 cited ids were returned by the agent's tools; every reported number is a retrieved value or one calculation step from two of them; rat
- **Decision: pass** (deterministic): allocated 97 + unallocated 28 = budget 125; all funded scopes are the case's eligible scopes; scope caps and binding ad limits respected; every funded line has confirmed outcomes and meets late_gift_fulfillment_rate <= 6%; plan matches the reference ranking for max_confirmed_outcomes
- Model-judged (semantic): not judged.

### case_157: PASS · quality 100 · completeness 100

- Steps: get_request → get_brief → get_scopes → get_ab_tests → query_performance×2 → inspect_creative×3 → set_constraints → get_video_segments×2 → query_performance×2 → run_allocator → query_performance → plan submitted by model
- **Evidence: pass** (deterministic): brief for campaign_21 was retrieved; 7 evidence references; all cited ids exist in the data; all cited records belong to this case or its campaign's peer benchmarks; all dated citations are on or before 2026-10-16; no record after the cutoff was retrieved; all 1 eligible scopes reviewed; every funded line cites its own delivery records; deliveries named in the request were retrieved
- **Reasoning: pass** (deterministic): 2 decision metrics match an independent recomputation at the cutoff; every funded line has a decision metric; no element credited from a multi-change comparison; all completed comparisons were analyzed; proposed tests name their arms, what is held fixed and a decision rule; 1 creative recommendations backed by retrieved evidence; all 8 cited ids were returned by the agent's tools; every reported n
- **Decision: pass** (deterministic): allocated 130 + unallocated 0 = budget 130; all funded scopes are the case's eligible scopes; scope caps and binding ad limits respected; every funded line has confirmed outcomes and meets seven_day_uninstall_rate <= 10%; all 1 accepted constraints quote the request or a current limit note; 1 case constraints respected; plan departs from the unconstrained reference because of c1:require_creative
- Model-judged (semantic): not judged.

### case_158: PASS · quality 100 · completeness 100

- Steps: get_request → get_brief → get_scopes → get_ab_tests → query_performance → inspect_creative×2 → set_constraints → run_allocator → query_performance → plan submitted by model
- **Evidence: pass** (deterministic): brief for campaign_26 was retrieved; 11 evidence references; all cited ids exist in the data; all cited records belong to this case or its campaign's peer benchmarks; all dated citations are on or before 2026-06-17; no record after the cutoff was retrieved; all 1 eligible scopes reviewed; every funded line cites its own delivery records; deliveries named in the request were retrieved
- **Reasoning: pass** (deterministic): 2 decision metrics match an independent recomputation at the cutoff; every funded line has a decision metric; no element credited from a multi-change comparison; all completed comparisons were analyzed; all 11 cited ids were returned by the agent's tools; every reported number is a retrieved value or one calculation step from two of them; rationale addresses the secondary limit
- **Decision: pass** (deterministic): allocated 155 + unallocated 0 = budget 155; all funded scopes are the case's eligible scopes; scope caps and binding ad limits respected; every funded line has confirmed outcomes and meets coastal_collection_return_rate <= 8%; 1 request-text constraints respected: stated_amount; plan matches the reference ranking for net_value
- Model-judged (semantic): not judged.

### case_160: PASS · quality 100 · completeness 100

- Steps: get_request → get_brief → get_scopes → get_ab_tests → query_performance×3 → inspect_creative×3 → set_constraints → run_allocator → query_performance → plan submitted by model
- **Evidence: pass** (deterministic): brief for campaign_04 was retrieved; 7 evidence references; all cited ids exist in the data; all cited records belong to this case or its campaign's peer benchmarks; all dated citations are on or before 2026-12-13; no record after the cutoff was retrieved; all 1 eligible scopes reviewed; every funded line cites its own delivery records; deliveries named in the request were retrieved
- **Reasoning: pass** (deterministic): 2 decision metrics match an independent recomputation at the cutoff; every funded line has a decision metric; no element credited from a multi-change comparison; all completed comparisons were analyzed; proposed tests name their arms, what is held fixed and a decision rule; 1 creative recommendations backed by retrieved evidence; all 8 cited ids were returned by the agent's tools; every reported n
- **Decision: pass** (deterministic): allocated 135 + unallocated 0 = budget 135; all funded scopes are the case's eligible scopes; scope caps and binding ad limits respected; every funded line has confirmed outcomes and meets rejected_eligible_area_claim_rate <= 8%; all 1 accepted constraints quote the request or a current limit note; 1 case constraints respected; plan matches the reference ranking for cost_per_outcome
- Model-judged (semantic): not judged.

### case_161: PASS · quality 100 · completeness 100

- Steps: get_request → get_brief → get_scopes → get_ab_tests → query_performance×6 → set_constraints → run_allocator → query_performance → plan submitted by model
- **Evidence: pass** (deterministic): brief for campaign_20 was retrieved; 9 evidence references; all cited ids exist in the data; all cited records belong to this case or its campaign's peer benchmarks; all dated citations are on or before 2026-09-26; no record after the cutoff was retrieved; all 1 eligible scopes reviewed; every funded line cites its own delivery records; deliveries named in the request were retrieved
- **Reasoning: pass** (deterministic): 2 decision metrics match an independent recomputation at the cutoff; every funded line has a decision metric; 1 analyzed comparisons are the case's own and complete by the cutoff; no element credited from a multi-change comparison; all completed comparisons were analyzed; proposed tests name their arms, what is held fixed and a decision rule; 1 creative recommendations backed by retrieved evidence
- **Decision: pass** (deterministic): allocated 125 + unallocated 0 = budget 125; all funded scopes are the case's eligible scopes; scope caps and binding ad limits respected; every funded line has confirmed outcomes and meets eligible_air_monarch_iv_return_rate <= 10%; plan matches the reference ranking for cost_per_outcome
- Model-judged (semantic): not judged.

### case_162: PASS · quality 100 · completeness 100

- Steps: get_request → get_brief → get_scopes → get_ab_tests → query_performance → inspect_creative×2 → set_constraints → run_allocator → query_performance → plan submitted by model
- **Evidence: pass** (deterministic): brief for campaign_17 was retrieved; 7 evidence references; all cited ids exist in the data; all cited records belong to this case or its campaign's peer benchmarks; all dated citations are on or before 2026-04-24; no record after the cutoff was retrieved; all 1 eligible scopes reviewed; every funded line cites its own delivery records; deliveries named in the request were retrieved
- **Reasoning: pass** (deterministic): 2 decision metrics match an independent recomputation at the cutoff; every funded line has a decision metric; no element credited from a multi-change comparison; all completed comparisons were analyzed; 1 creative recommendations backed by retrieved evidence; all 8 cited ids were returned by the agent's tools; every reported number is a retrieved value or one calculation step from two of them; rat
- **Decision: pass** (deterministic): allocated 155 + unallocated 0 = budget 155; all funded scopes are the case's eligible scopes; scope caps and binding ad limits respected; every funded line has confirmed outcomes and meets dealer_no_show_rate <= 18%; all 1 accepted constraints quote the request or a current limit note; 1 case constraints respected; plan matches the reference ranking for cost_per_outcome
- Model-judged (semantic): not judged.

### case_164: PASS · quality 100 · completeness 100

- Steps: get_request → get_brief → get_scopes → get_ab_tests → query_performance → inspect_creative×2 → query_performance×2 → set_constraints → run_allocator → query_performance → plan submitted by model
- **Evidence: pass** (deterministic): brief for campaign_01 was retrieved; 8 evidence references; all cited ids exist in the data; all cited records belong to this case or its campaign's peer benchmarks; all dated citations are on or before 2026-01-29; no record after the cutoff was retrieved; all 1 eligible scopes reviewed; every funded line cites its own delivery records; deliveries named in the request were retrieved
- **Reasoning: pass** (deterministic): 2 decision metrics match an independent recomputation at the cutoff; every funded line has a decision metric; no element credited from a multi-change comparison; all completed comparisons were analyzed; 1 creative recommendations backed by retrieved evidence; all 9 cited ids were returned by the agent's tools; every reported number is a retrieved value or one calculation step from two of them; rat
- **Decision: pass** (deterministic): allocated 120 + unallocated 0 = budget 120; all funded scopes are the case's eligible scopes; scope caps and binding ad limits respected; every funded line has confirmed outcomes and meets kit_eligibility_rejection_rate <= 12%; 1 request-text constraints respected: stated_amount; plan matches the reference ranking for cost_per_outcome
- Model-judged (semantic): not judged.

### case_165: PASS · quality 100 · completeness 100

- Steps: get_request → get_brief → get_scopes → get_ab_tests → query_performance×2 → inspect_creative×2 → set_constraints → run_allocator → query_performance×2 → plan submitted by model
- **Evidence: pass** (deterministic): brief for campaign_29 was retrieved; 11 evidence references; all cited ids exist in the data; all cited records belong to this case or its campaign's peer benchmarks; all dated citations are on or before 2026-10-06; no record after the cutoff was retrieved; all 2 eligible scopes reviewed; every funded line cites its own delivery records; deliveries named in the request were retrieved
- **Reasoning: pass** (deterministic): 2 decision metrics match an independent recomputation at the cutoff; every funded line has a decision metric; no element credited from a multi-change comparison; all completed comparisons were analyzed; proposed tests name their arms, what is held fixed and a decision rule; 1 creative recommendations backed by retrieved evidence; all 12 cited ids were returned by the agent's tools; every reported 
- **Decision: pass** (deterministic): allocated 125 + unallocated 0 = budget 125; all funded scopes are the case's eligible scopes; scope caps and binding ad limits respected; every funded line has confirmed outcomes and meets first_exercise_test_failure_rate <= 12%; 2 request-text constraints respected: shared_cap, stated_amount; all 2 accepted constraints quote the request or a current limit note; 2 case constraints respected; plan 
- Model-judged (semantic): not judged.

### case_166: PASS · quality 100 · completeness 100

- Steps: get_request → get_brief → get_scopes → get_ab_tests → query_performance×4 → inspect_creative×3 → set_constraints → run_allocator → query_performance → plan submitted by model
- **Evidence: pass** (deterministic): brief for campaign_24 was retrieved; 8 evidence references; all cited ids exist in the data; all cited records belong to this case or its campaign's peer benchmarks; all dated citations are on or before 2026-02-07; no record after the cutoff was retrieved; all 1 eligible scopes reviewed; every funded line cites its own delivery records; deliveries named in the request were retrieved
- **Reasoning: pass** (deterministic): 2 decision metrics match an independent recomputation at the cutoff; every funded line has a decision metric; 1 analyzed comparisons are the case's own and complete by the cutoff; no element credited from a multi-change comparison; all completed comparisons were analyzed; 1 creative recommendations backed by retrieved evidence; all 10 cited ids were returned by the agent's tools; every reported nu
- **Decision: pass** (deterministic): allocated 145 + unallocated 0 = budget 145; all funded scopes are the case's eligible scopes; scope caps and binding ad limits respected; every funded line has confirmed outcomes and meets post_publish_verification_failure_rate <= 10%; plan matches the reference ranking for cost_per_outcome
- Model-judged (semantic): not judged.

### case_168: PASS · quality 100 · completeness 100

- Steps: get_request → get_brief → get_scopes → get_ab_tests → query_performance×2 → set_constraints → run_allocator → query_performance → inspect_creative → query_performance → plan submitted by model after one verifier retry
- **Evidence: pass** (deterministic): brief for campaign_06 was retrieved; 9 evidence references; all cited ids exist in the data; all cited records belong to this case or its campaign's peer benchmarks; all dated citations are on or before 2026-03-11; no record after the cutoff was retrieved; all 1 eligible scopes reviewed; every funded line cites its own delivery records; deliveries named in the request were retrieved
- **Reasoning: pass** (deterministic): 2 decision metrics match an independent recomputation at the cutoff; every funded line has a decision metric; no element credited from a multi-change comparison; all completed comparisons were analyzed; proposed tests name their arms, what is held fixed and a decision rule; 1 creative recommendations backed by retrieved evidence; all 10 cited ids were returned by the agent's tools; every reported 
- **Decision: pass** (deterministic): allocated 72 + unallocated 73 = budget 145; all funded scopes are the case's eligible scopes; scope caps and binding ad limits respected; every funded line has confirmed outcomes and meets number_transfer_failure_rate <= 10%; all 1 accepted constraints quote the request or a current limit note; 1 case constraints respected; plan matches the reference ranking for cost_per_outcome
- Model-judged (semantic): not judged.

### case_169: PASS · quality 100 · completeness 100

- Steps: get_request → get_brief → get_scopes → get_ab_tests → query_performance×3 → set_constraints → run_allocator → query_performance×2 → plan submitted by model
- **Evidence: pass** (deterministic): brief for campaign_10 was retrieved; 9 evidence references; all cited ids exist in the data; all cited records belong to this case or its campaign's peer benchmarks; all dated citations are on or before 2026-08-22; no record after the cutoff was retrieved; all 2 eligible scopes reviewed; every funded line cites its own delivery records; deliveries named in the request were retrieved
- **Reasoning: pass** (deterministic): 4 decision metrics match an independent recomputation at the cutoff; every funded line has a decision metric; no element credited from a multi-change comparison; all completed comparisons were analyzed; all 9 cited ids were returned by the agent's tools; every reported number is a retrieved value or one calculation step from two of them; rationale addresses the secondary limit
- **Decision: pass** (deterministic): allocated 120 + unallocated 0 = budget 120; all funded scopes are the case's eligible scopes; scope caps and binding ad limits respected; every funded line has confirmed outcomes and meets failed_guide_delivery_rate <= 8%; plan matches the reference ranking for cost_per_outcome
- Model-judged (semantic): not judged.

### case_170: PASS · quality 100 · completeness 100

- Steps: get_request → get_brief → get_scopes → get_ab_tests → query_performance×3 → inspect_creative×3 → set_constraints → run_allocator → query_performance → plan submitted by model
- **Evidence: pass** (deterministic): brief for campaign_23 was retrieved; 9 evidence references; all cited ids exist in the data; all cited records belong to this case or its campaign's peer benchmarks; all dated citations are on or before 2026-10-25; no record after the cutoff was retrieved; all 1 eligible scopes reviewed; every funded line cites its own delivery records; deliveries named in the request were retrieved
- **Reasoning: pass** (deterministic): 2 decision metrics match an independent recomputation at the cutoff; every funded line has a decision metric; no element credited from a multi-change comparison; all completed comparisons were analyzed; proposed tests name their arms, what is held fixed and a decision rule; 1 creative recommendations backed by retrieved evidence; all 10 cited ids were returned by the agent's tools; every reported 
- **Decision: pass** (deterministic): allocated 140 + unallocated 0 = budget 140; all funded scopes are the case's eligible scopes; scope caps and binding ad limits respected; every funded line has confirmed outcomes and meets live_mode_misrouting_rate <= 2%; all 1 accepted constraints quote the request or a current limit note; 1 case constraints respected; plan matches the reference ranking for cost_per_outcome
- Model-judged (semantic): not judged.

### case_171: PASS · quality 100 · completeness 100

- Steps: get_request → get_brief → get_scopes → get_ab_tests → query_performance → inspect_creative×3 → get_video_segments×2 → query_performance → set_constraints → run_allocator → query_performance → plan submitted by model
- **Evidence: pass** (deterministic): brief for campaign_15 was retrieved; 7 evidence references; all cited ids exist in the data; all cited records belong to this case or its campaign's peer benchmarks; all dated citations are on or before 2026-12-18; no record after the cutoff was retrieved; all 1 eligible scopes reviewed; every funded line cites its own delivery records; deliveries named in the request were retrieved
- **Reasoning: pass** (deterministic): 2 decision metrics match an independent recomputation at the cutoff; every funded line has a decision metric; no element credited from a multi-change comparison; all completed comparisons were analyzed; 1 creative recommendations backed by retrieved evidence; all 8 cited ids were returned by the agent's tools; every reported number is a retrieved value or one calculation step from two of them; rat
- **Decision: pass** (deterministic): allocated 145 + unallocated 0 = budget 145; all funded scopes are the case's eligible scopes; scope caps and binding ad limits respected; every funded line has confirmed outcomes and meets stock_related_cancellation_rate <= 8%; all 1 accepted constraints quote the request or a current limit note; 1 case constraints respected; plan departs from the unconstrained reference because of c1:require_crea
- Model-judged (semantic): not judged.

### case_172: PASS · quality 100 · completeness 100

- Steps: get_request → get_brief → get_scopes → get_ab_tests → query_performance×2 → inspect_creative×2 → set_constraints → run_allocator → query_performance → plan submitted by model
- **Evidence: pass** (deterministic): brief for campaign_17 was retrieved; 9 evidence references; all cited ids exist in the data; all cited records belong to this case or its campaign's peer benchmarks; all dated citations are on or before 2026-04-22; no record after the cutoff was retrieved; all 1 eligible scopes reviewed; every funded line cites its own delivery records; deliveries named in the request were retrieved
- **Reasoning: pass** (deterministic): 2 decision metrics match an independent recomputation at the cutoff; every funded line has a decision metric; no element credited from a multi-change comparison; all completed comparisons were analyzed; proposed tests name their arms, what is held fixed and a decision rule; 1 creative recommendations backed by retrieved evidence; all 10 cited ids were returned by the agent's tools; every reported 
- **Decision: pass** (deterministic): allocated 77 + unallocated 78 = budget 155; all funded scopes are the case's eligible scopes; scope caps and binding ad limits respected; every funded line has confirmed outcomes and meets dealer_no_show_rate <= 18%; plan matches the reference ranking for cost_per_outcome
- Model-judged (semantic): not judged.

### case_173: PASS · quality 100 · completeness 100

- Steps: get_request → get_brief → get_scopes → get_ab_tests → query_performance → inspect_creative×2 → set_constraints → run_allocator → query_performance → plan submitted by model
- **Evidence: pass** (deterministic): brief for campaign_15 was retrieved; 9 evidence references; all cited ids exist in the data; all cited records belong to this case or its campaign's peer benchmarks; all dated citations are on or before 2026-12-19; no record after the cutoff was retrieved; all 1 eligible scopes reviewed; every funded line cites its own delivery records; deliveries named in the request were retrieved
- **Reasoning: pass** (deterministic): 2 decision metrics match an independent recomputation at the cutoff; every funded line has a decision metric; no element credited from a multi-change comparison; all completed comparisons were analyzed; all 9 cited ids were returned by the agent's tools; every reported number is a retrieved value or one calculation step from two of them; rationale addresses the secondary limit
- **Decision: pass** (deterministic): allocated 145 + unallocated 0 = budget 145; all funded scopes are the case's eligible scopes; scope caps and binding ad limits respected; every funded line has confirmed outcomes and meets stock_related_cancellation_rate <= 8%; plan matches the reference ranking for cost_per_outcome
- Model-judged (semantic): not judged.

### case_175: PASS · quality 100 · completeness 100

- Steps: get_request → get_brief → get_scopes → get_ab_tests → query_performance×3 → set_constraints → run_allocator → query_performance → plan submitted by model
- **Evidence: pass** (deterministic): brief for campaign_30 was retrieved; 8 evidence references; all cited ids exist in the data; all cited records belong to this case or its campaign's peer benchmarks; all dated citations are on or before 2026-11-14; no record after the cutoff was retrieved; all 1 eligible scopes reviewed; every funded line cites its own delivery records; deliveries named in the request were retrieved
- **Reasoning: pass** (deterministic): 2 decision metrics match an independent recomputation at the cutoff; every funded line has a decision metric; no element credited from a multi-change comparison; all completed comparisons were analyzed; all 8 cited ids were returned by the agent's tools; every reported number is a retrieved value or one calculation step from two of them; rationale addresses the secondary limit
- **Decision: pass** (deterministic): allocated 130 + unallocated 0 = budget 130; all funded scopes are the case's eligible scopes; scope caps and binding ad limits respected; every funded line has confirmed outcomes and meets workflow_verification_failure_rate <= 12%; plan matches the reference ranking for cost_per_outcome
- Model-judged (semantic): not judged.

### case_176: PASS · quality 100 · completeness 100

- Steps: get_request → get_brief → get_scopes → get_ab_tests → query_performance×3 → inspect_creative → get_video_segments → inspect_creative×2 → set_constraints → run_allocator → query_performance → plan submitted by model
- **Evidence: pass** (deterministic): brief for campaign_09 was retrieved; 8 evidence references; all cited ids exist in the data; all cited records belong to this case or its campaign's peer benchmarks; all dated citations are on or before 2026-03-28; no record after the cutoff was retrieved; all 1 eligible scopes reviewed; every funded line cites its own delivery records; deliveries named in the request were retrieved
- **Reasoning: pass** (deterministic): 2 decision metrics match an independent recomputation at the cutoff; every funded line has a decision metric; no element credited from a multi-change comparison; all completed comparisons were analyzed; proposed tests name their arms, what is held fixed and a decision rule; 1 creative recommendations backed by retrieved evidence; all 9 cited ids were returned by the agent's tools; every reported n
- **Decision: pass** (deterministic): allocated 160 + unallocated 0 = budget 160; all funded scopes are the case's eligible scopes; scope caps and binding ad limits respected; every funded line has confirmed outcomes and meets eligible_fold8_return_rate <= 10%; all 1 accepted constraints quote the request or a current limit note; 1 case constraints respected; plan matches the reference ranking for cost_per_outcome
- Model-judged (semantic): not judged.

### case_177: PASS · quality 100 · completeness 100

- Steps: get_request → get_brief → get_scopes → get_ab_tests → query_performance → set_constraints → run_allocator → query_performance → plan submitted by model
- **Evidence: pass** (deterministic): brief for campaign_11 was retrieved; 7 evidence references; all cited ids exist in the data; all cited records belong to this case or its campaign's peer benchmarks; all dated citations are on or before 2026-12-16; no record after the cutoff was retrieved; all 1 eligible scopes reviewed; every funded line cites its own delivery records; deliveries named in the request were retrieved
- **Reasoning: pass** (deterministic): 2 decision metrics match an independent recomputation at the cutoff; every funded line has a decision metric; no element credited from a multi-change comparison; all completed comparisons were analyzed; all 7 cited ids were returned by the agent's tools; every reported number is a retrieved value or one calculation step from two of them; rationale addresses the secondary limit
- **Decision: pass** (deterministic): allocated 125 + unallocated 0 = budget 125; all funded scopes are the case's eligible scopes; scope caps and binding ad limits respected; every funded line has confirmed outcomes and meets late_gift_delivery_rate <= 8%; 1 request-text constraints respected: stated_amount; all 1 accepted constraints quote the request or a current limit note; 1 case constraints respected; plan matches the reference 
- Model-judged (semantic): not judged.

### case_178: PASS · quality 100 · completeness 100

- Steps: get_request → get_brief → get_scopes → get_ab_tests → query_performance×3 → set_constraints → run_allocator → query_performance×2 → plan submitted by model
- **Evidence: pass** (deterministic): brief for campaign_10 was retrieved; 8 evidence references; all cited ids exist in the data; all cited records belong to this case or its campaign's peer benchmarks; all dated citations are on or before 2026-08-22; no record after the cutoff was retrieved; all 2 eligible scopes reviewed; every funded line cites its own delivery records; deliveries named in the request were retrieved
- **Reasoning: pass** (deterministic): 4 decision metrics match an independent recomputation at the cutoff; every funded line has a decision metric; no element credited from a multi-change comparison; all completed comparisons were analyzed; all 8 cited ids were returned by the agent's tools; every reported number is a retrieved value or one calculation step from two of them; rationale addresses the secondary limit
- **Decision: pass** (deterministic): allocated 120 + unallocated 0 = budget 120; all funded scopes are the case's eligible scopes; scope caps and binding ad limits respected; every funded line has confirmed outcomes and meets failed_guide_delivery_rate <= 8%; plan matches the reference ranking for cost_per_outcome
- Model-judged (semantic): not judged.

### case_179: PASS · quality 100 · completeness 100

- Steps: get_request → get_brief → get_scopes → get_ab_tests → query_performance×2 → inspect_creative×2 → set_constraints → run_allocator → query_performance → plan submitted by model
- **Evidence: pass** (deterministic): brief for campaign_02 was retrieved; 7 evidence references; all cited ids exist in the data; all cited records belong to this case or its campaign's peer benchmarks; all dated citations are on or before 2026-12-20; no record after the cutoff was retrieved; all 1 eligible scopes reviewed; every funded line cites its own delivery records; deliveries named in the request were retrieved
- **Reasoning: pass** (deterministic): 2 decision metrics match an independent recomputation at the cutoff; every funded line has a decision metric; no element credited from a multi-change comparison; all completed comparisons were analyzed; 1 creative recommendations backed by retrieved evidence; all 8 cited ids were returned by the agent's tools; every reported number is a retrieved value or one calculation step from two of them; rat
- **Decision: pass** (deterministic): allocated 125 + unallocated 0 = budget 125; all funded scopes are the case's eligible scopes; scope caps and binding ad limits respected; every funded line has confirmed outcomes and meets late_gift_fulfillment_rate <= 6%; 1 request-text constraints respected: stated_amount; all 1 accepted constraints quote the request or a current limit note; 1 case constraints respected; plan matches the referen
- Model-judged (semantic): not judged.

### case_180: PASS · quality 100 · completeness 100

- Steps: get_request → get_brief → get_scopes → get_ab_tests → query_performance×2 → set_constraints → run_allocator → query_performance → plan submitted by model
- **Evidence: pass** (deterministic): brief for campaign_11 was retrieved; 6 evidence references; all cited ids exist in the data; all cited records belong to this case or its campaign's peer benchmarks; all dated citations are on or before 2026-12-20; no record after the cutoff was retrieved; all 1 eligible scopes reviewed; every funded line cites its own delivery records; deliveries named in the request were retrieved
- **Reasoning: pass** (deterministic): 2 decision metrics match an independent recomputation at the cutoff; every funded line has a decision metric; no element credited from a multi-change comparison; all completed comparisons were analyzed; all 6 cited ids were returned by the agent's tools; every reported number is a retrieved value or one calculation step from two of them; rationale addresses the secondary limit
- **Decision: pass** (deterministic): allocated 125 + unallocated 0 = budget 125; all funded scopes are the case's eligible scopes; scope caps and binding ad limits respected; every funded line has confirmed outcomes and meets late_gift_delivery_rate <= 8%; 1 request-text constraints respected: stated_amount; all 1 accepted constraints quote the request or a current limit note; 1 case constraints respected; plan matches the reference 
- Model-judged (semantic): not judged.

### case_182: PASS · quality 100 · completeness 100

- Steps: get_request → get_brief → get_scopes → get_ab_tests → query_performance×2 → inspect_creative×2 → set_constraints → run_allocator → estimate_test_cost → query_performance×2 → plan submitted by model
- **Evidence: pass** (deterministic): brief for campaign_12 was retrieved; 10 evidence references; all cited ids exist in the data; all cited records belong to this case or its campaign's peer benchmarks; all dated citations are on or before 2026-01-13; no record after the cutoff was retrieved; all 2 eligible scopes reviewed; every funded line cites its own delivery records; deliveries named in the request were retrieved
- **Reasoning: pass** (deterministic): 3 decision metrics match an independent recomputation at the cutoff; every funded line has a decision metric; no element credited from a multi-change comparison; all completed comparisons were analyzed; proposed test cost and timing check out against the request; proposed tests name their arms, what is held fixed and a decision rule; 1 creative recommendations backed by retrieved evidence; all 11 
- **Decision: pass** (deterministic): allocated 133 + unallocated 63 = budget 196; all funded scopes are the case's eligible scopes; scope caps and binding ad limits respected; every funded line has confirmed outcomes and meets qualified_demo_no_show_rate <= 20%; all 1 accepted constraints quote the request or a current limit note; 1 case constraints respected; plan matches the reference ranking for cost_per_outcome
- Model-judged (semantic): not judged.

### case_183: PASS · quality 100 · completeness 100

- Steps: get_request → get_brief → get_scopes → get_ab_tests → query_performance×3 → set_constraints → run_allocator → query_performance×2 → plan submitted by model
- **Evidence: pass** (deterministic): brief for campaign_11 was retrieved; 10 evidence references; all cited ids exist in the data; all cited records belong to this case or its campaign's peer benchmarks; all dated citations are on or before 2026-12-19; no record after the cutoff was retrieved; all 2 eligible scopes reviewed; every funded line cites its own delivery records; deliveries named in the request were retrieved
- **Reasoning: pass** (deterministic): 4 decision metrics match an independent recomputation at the cutoff; every funded line has a decision metric; no element credited from a multi-change comparison; all completed comparisons were analyzed; all 10 cited ids were returned by the agent's tools; every reported number is a retrieved value or one calculation step from two of them; rationale addresses the secondary limit
- **Decision: pass** (deterministic): allocated 125 + unallocated 0 = budget 125; all funded scopes are the case's eligible scopes; scope caps and binding ad limits respected; every funded line has confirmed outcomes and meets late_gift_delivery_rate <= 8%; plan matches the reference ranking for net_value
- Model-judged (semantic): not judged.

### case_184: PASS · quality 100 · completeness 100

- Steps: get_request → get_brief → get_scopes → get_ab_tests → query_performance×4 → inspect_creative×2 → set_constraints → run_allocator → query_performance → plan submitted by model
- **Evidence: pass** (deterministic): brief for campaign_17 was retrieved; 8 evidence references; all cited ids exist in the data; all cited records belong to this case or its campaign's peer benchmarks; all dated citations are on or before 2026-04-25; no record after the cutoff was retrieved; all 1 eligible scopes reviewed; every funded line cites its own delivery records; deliveries named in the request were retrieved
- **Reasoning: pass** (deterministic): 2 decision metrics match an independent recomputation at the cutoff; every funded line has a decision metric; 1 analyzed comparisons are the case's own and complete by the cutoff; no element credited from a multi-change comparison; all completed comparisons were analyzed; 1 creative recommendations backed by retrieved evidence; all 10 cited ids were returned by the agent's tools; every reported nu
- **Decision: pass** (deterministic): allocated 155 + unallocated 0 = budget 155; all funded scopes are the case's eligible scopes; scope caps and binding ad limits respected; every funded line has confirmed outcomes and meets dealer_no_show_rate <= 18%; plan matches the reference ranking for cost_per_outcome
- Model-judged (semantic): not judged.

### case_188: PASS · quality 100 · completeness 100

- Steps: get_request → get_brief → get_scopes → get_ab_tests → query_performance → inspect_creative×2 → set_constraints → run_allocator → query_performance → plan submitted by model
- **Evidence: pass** (deterministic): brief for campaign_07 was retrieved; 9 evidence references; all cited ids exist in the data; all cited records belong to this case or its campaign's peer benchmarks; all dated citations are on or before 2026-05-15; no record after the cutoff was retrieved; all 1 eligible scopes reviewed; every funded line cites its own delivery records; deliveries named in the request were retrieved
- **Reasoning: pass** (deterministic): 2 decision metrics match an independent recomputation at the cutoff; every funded line has a decision metric; no element credited from a multi-change comparison; all completed comparisons were analyzed; proposed tests name their arms, what is held fixed and a decision rule; 1 creative recommendations backed by retrieved evidence; all 10 cited ids were returned by the agent's tools; every reported 
- **Decision: pass** (deterministic): allocated 150 + unallocated 0 = budget 150; all funded scopes are the case's eligible scopes; scope caps and binding ad limits respected; every funded line has confirmed outcomes and meets eligible_case_return_rate <= 10%; all 2 accepted constraints quote the request or a current limit note; 2 case constraints respected; plan matches the reference ranking for cost_per_outcome
- Model-judged (semantic): not judged.

### case_189: PASS · quality 100 · completeness 100

- Steps: get_request → get_brief → get_scopes → get_ab_tests → query_performance → inspect_creative×2 → set_constraints → run_allocator → query_performance → plan submitted by model
- **Evidence: pass** (deterministic): brief for campaign_30 was retrieved; 8 evidence references; all cited ids exist in the data; all cited records belong to this case or its campaign's peer benchmarks; all dated citations are on or before 2026-11-13; no record after the cutoff was retrieved; all 1 eligible scopes reviewed; every funded line cites its own delivery records; deliveries named in the request were retrieved
- **Reasoning: pass** (deterministic): 2 decision metrics match an independent recomputation at the cutoff; every funded line has a decision metric; no element credited from a multi-change comparison; all completed comparisons were analyzed; all 8 cited ids were returned by the agent's tools; every reported number is a retrieved value or one calculation step from two of them; rationale addresses the secondary limit
- **Decision: pass** (deterministic): allocated 130 + unallocated 0 = budget 130; all funded scopes are the case's eligible scopes; scope caps and binding ad limits respected; every funded line has confirmed outcomes and meets correct_practice_org_share_of_workflow_starts >= 82%; plan matches the reference ranking for cost_per_outcome
- Model-judged (semantic): not judged.

### case_190: PASS · quality 100 · completeness 100

- Steps: get_request → get_brief → get_scopes → get_ab_tests → query_performance×6 → inspect_creative×3 → set_constraints → run_allocator → query_performance → plan submitted by model
- **Evidence: pass** (deterministic): brief for campaign_22 was retrieved; 8 evidence references; all cited ids exist in the data; all cited records belong to this case or its campaign's peer benchmarks; all dated citations are on or before 2026-07-26; no record after the cutoff was retrieved; all 1 eligible scopes reviewed; every funded line cites its own delivery records; deliveries named in the request were retrieved
- **Reasoning: pass** (deterministic): 2 decision metrics match an independent recomputation at the cutoff; every funded line has a decision metric; no element credited from a multi-change comparison; all completed comparisons were analyzed; proposed tests name their arms, what is held fixed and a decision rule; 1 creative recommendations backed by retrieved evidence; all 9 cited ids were returned by the agent's tools; every reported n
- **Decision: pass** (deterministic): allocated 135 + unallocated 0 = budget 135; all funded scopes are the case's eligible scopes; scope caps and binding ad limits respected; every funded line has confirmed outcomes and meets paid_pickup_cancellation_rate <= 8%; all 1 accepted constraints quote the request or a current limit note; 1 case constraints respected; plan matches the reference ranking for cost_per_outcome
- Model-judged (semantic): not judged.

### case_191: PASS · quality 100 · completeness 100

- Steps: get_request → get_brief → get_scopes → get_ab_tests → query_performance×8 → set_constraints → run_allocator → query_performance×2 → plan submitted by model
- **Evidence: pass** (deterministic): brief for campaign_25 was retrieved; 7 evidence references; all cited ids exist in the data; all cited records belong to this case or its campaign's peer benchmarks; all dated citations are on or before 2026-07-15; no record after the cutoff was retrieved; all 2 eligible scopes reviewed; every funded line cites its own delivery records; deliveries named in the request were retrieved
- **Reasoning: pass** (deterministic): 2 decision metrics match an independent recomputation at the cutoff; every funded line has a decision metric; no element credited from a multi-change comparison; all completed comparisons were analyzed; all 7 cited ids were returned by the agent's tools; every reported number is a retrieved value or one calculation step from two of them; rationale addresses the secondary limit
- **Decision: pass** (deterministic): allocated 75 + unallocated 75 = budget 150; all funded scopes are the case's eligible scopes; scope caps and binding ad limits respected; every funded line has confirmed outcomes and meets eligible_soundgear_clips_return_rate <= 10%; all 2 accepted constraints quote the request or a current limit note; 2 case constraints respected; plan matches the reference ranking for cost_per_outcome
- Model-judged (semantic): not judged.

### case_192: PASS · quality 100 · completeness 100

- Steps: get_request → get_brief → get_scopes → get_ab_tests → query_performance → inspect_creative×2 → get_video_segments×2 → set_constraints → run_allocator → query_performance → plan submitted by model
- **Evidence: pass** (deterministic): brief for campaign_25 was retrieved; 12 evidence references; all cited ids exist in the data; all cited records belong to this case or its campaign's peer benchmarks; all dated citations are on or before 2026-07-16; no record after the cutoff was retrieved; all 1 eligible scopes reviewed; every funded line cites its own delivery records; deliveries named in the request were retrieved
- **Reasoning: pass** (deterministic): 2 decision metrics match an independent recomputation at the cutoff; every funded line has a decision metric; 1 analyzed comparisons are the case's own and complete by the cutoff; no element credited from a multi-change comparison; all completed comparisons were analyzed; proposed tests name their arms, what is held fixed and a decision rule; 1 creative recommendations backed by retrieved evidence
- **Decision: pass** (deterministic): allocated 150 + unallocated 0 = budget 150; all funded scopes are the case's eligible scopes; scope caps and binding ad limits respected; every funded line has confirmed outcomes and meets eligible_soundgear_clips_return_rate <= 10%; all 1 accepted constraints quote the request or a current limit note; 1 case constraints respected; plan matches the reference ranking for cost_per_outcome
- Model-judged (semantic): not judged.

### case_193: PASS · quality 100 · completeness 100

- Steps: get_request → get_brief → get_scopes → get_ab_tests → query_performance×4 → inspect_creative×3 → set_constraints → run_allocator → query_performance → plan submitted by model
- **Evidence: pass** (deterministic): brief for campaign_22 was retrieved; 8 evidence references; all cited ids exist in the data; all cited records belong to this case or its campaign's peer benchmarks; all dated citations are on or before 2026-07-26; no record after the cutoff was retrieved; all 1 eligible scopes reviewed; every funded line cites its own delivery records; deliveries named in the request were retrieved
- **Reasoning: pass** (deterministic): 2 decision metrics match an independent recomputation at the cutoff; every funded line has a decision metric; no element credited from a multi-change comparison; all completed comparisons were analyzed; proposed tests name their arms, what is held fixed and a decision rule; 1 creative recommendations backed by retrieved evidence; all 9 cited ids were returned by the agent's tools; every reported n
- **Decision: pass** (deterministic): allocated 135 + unallocated 0 = budget 135; all funded scopes are the case's eligible scopes; scope caps and binding ad limits respected; every funded line has confirmed outcomes and meets paid_pickup_cancellation_rate <= 8%; all 1 accepted constraints quote the request or a current limit note; 1 case constraints respected; plan matches the reference ranking for cost_per_outcome
- Model-judged (semantic): not judged.

### case_195: PASS · quality 100 · completeness 100

- Steps: get_request → get_brief → get_scopes → get_ab_tests → query_performance×2 → inspect_creative×3 → set_constraints → run_allocator → query_performance×2 → plan submitted by model
- **Evidence: pass** (deterministic): brief for campaign_27 was retrieved; 13 evidence references; all cited ids exist in the data; all cited records belong to this case or its campaign's peer benchmarks; all dated citations are on or before 2026-05-05; no record after the cutoff was retrieved; all 2 eligible scopes reviewed; every funded line cites its own delivery records; deliveries named in the request were retrieved
- **Reasoning: pass** (deterministic): 3 decision metrics match an independent recomputation at the cutoff; every funded line has a decision metric; no element credited from a multi-change comparison; all completed comparisons were analyzed; proposed tests name their arms, what is held fixed and a decision rule; 1 creative recommendations backed by retrieved evidence; all 14 cited ids were returned by the agent's tools; every reported 
- **Decision: pass** (deterministic): allocated 150 + unallocated 10 = budget 160; all funded scopes are the case's eligible scopes; scope caps and binding ad limits respected; every funded line has confirmed outcomes and meets featured_bar_substitution_rate <= 10%; 1 request-text constraints respected: stated_amount; plan matches the reference ranking for cost_per_outcome
- Model-judged (semantic): not judged.

### case_196: PASS · quality 100 · completeness 100

- Steps: get_request → get_brief → get_scopes → get_ab_tests → query_performance×3 → inspect_creative×2 → set_constraints → run_allocator → query_performance → plan submitted by model
- **Evidence: pass** (deterministic): brief for campaign_18 was retrieved; 7 evidence references; all cited ids exist in the data; all cited records belong to this case or its campaign's peer benchmarks; all dated citations are on or before 2026-07-04; no record after the cutoff was retrieved; all 1 eligible scopes reviewed; every funded line cites its own delivery records; deliveries named in the request were retrieved
- **Reasoning: pass** (deterministic): 2 decision metrics match an independent recomputation at the cutoff; every funded line has a decision metric; 1 analyzed comparisons are the case's own and complete by the cutoff; no element credited from a multi-change comparison; all completed comparisons were analyzed; 1 creative recommendations backed by retrieved evidence; all 9 cited ids were returned by the agent's tools; every reported num
- **Decision: pass** (deterministic): allocated 160 + unallocated 0 = budget 160; all funded scopes are the case's eligible scopes; scope caps and binding ad limits respected; every funded line has confirmed outcomes and meets substitution_rate <= 10%; all 1 accepted constraints quote the request or a current limit note; 1 case constraints respected; plan matches the reference ranking for cost_per_outcome
- Model-judged (semantic): not judged.

### case_197: PASS · quality 100 · completeness 100

- Steps: get_request → get_brief → get_scopes → get_ab_tests → query_performance → inspect_creative×2 → set_constraints → run_allocator → query_performance → plan submitted by model
- **Evidence: pass** (deterministic): brief for campaign_17 was retrieved; 7 evidence references; all cited ids exist in the data; all cited records belong to this case or its campaign's peer benchmarks; all dated citations are on or before 2026-04-24; no record after the cutoff was retrieved; all 1 eligible scopes reviewed; every funded line cites its own delivery records; deliveries named in the request were retrieved
- **Reasoning: pass** (deterministic): 2 decision metrics match an independent recomputation at the cutoff; every funded line has a decision metric; no element credited from a multi-change comparison; all completed comparisons were analyzed; 1 creative recommendations backed by retrieved evidence; all 8 cited ids were returned by the agent's tools; every reported number is a retrieved value or one calculation step from two of them; rat
- **Decision: pass** (deterministic): allocated 142 + unallocated 13 = budget 155; all funded scopes are the case's eligible scopes; scope caps and binding ad limits respected; every funded line has confirmed outcomes and meets dealer_no_show_rate <= 18%; 1 request-text constraints respected: at_most_one; all 3 accepted constraints quote the request or a current limit note; 3 case constraints respected; plan matches the reference rank
- Model-judged (semantic): not judged.

### case_198: PASS · quality 100 · completeness 100

- Steps: get_request → get_brief → get_scopes → get_ab_tests → query_performance×2 → set_constraints → run_allocator → query_performance → plan submitted by model
- **Evidence: pass** (deterministic): brief for campaign_18 was retrieved; 8 evidence references; all cited ids exist in the data; all cited records belong to this case or its campaign's peer benchmarks; all dated citations are on or before 2026-07-05; no record after the cutoff was retrieved; all 1 eligible scopes reviewed; every funded line cites its own delivery records; deliveries named in the request were retrieved
- **Reasoning: pass** (deterministic): 2 decision metrics match an independent recomputation at the cutoff; every funded line has a decision metric; no element credited from a multi-change comparison; all completed comparisons were analyzed; all 8 cited ids were returned by the agent's tools; every reported number is a retrieved value or one calculation step from two of them; rationale addresses the secondary limit
- **Decision: pass** (deterministic): allocated 160 + unallocated 0 = budget 160; all funded scopes are the case's eligible scopes; scope caps and binding ad limits respected; every funded line has confirmed outcomes and meets substitution_rate <= 10%; all 1 accepted constraints quote the request or a current limit note; 1 case constraints respected; plan matches the reference ranking for cost_per_outcome
- Model-judged (semantic): not judged.

### case_199: PASS · quality 100 · completeness 100

- Steps: get_request → get_brief → get_scopes → get_ab_tests → query_performance×2 → set_constraints → run_allocator → query_performance → plan submitted by model
- **Evidence: pass** (deterministic): brief for campaign_11 was retrieved; 6 evidence references; all cited ids exist in the data; all cited records belong to this case or its campaign's peer benchmarks; all dated citations are on or before 2026-12-18; no record after the cutoff was retrieved; all 1 eligible scopes reviewed; every funded line cites its own delivery records; deliveries named in the request were retrieved
- **Reasoning: pass** (deterministic): 2 decision metrics match an independent recomputation at the cutoff; every funded line has a decision metric; no element credited from a multi-change comparison; all completed comparisons were analyzed; all 6 cited ids were returned by the agent's tools; every reported number is a retrieved value or one calculation step from two of them; rationale addresses the secondary limit
- **Decision: pass** (deterministic): allocated 125 + unallocated 0 = budget 125; all funded scopes are the case's eligible scopes; scope caps and binding ad limits respected; every funded line has confirmed outcomes and meets late_gift_delivery_rate <= 8%; 1 request-text constraints respected: stated_amount; plan matches the reference ranking for net_value
- Model-judged (semantic): not judged.

### case_200: PASS · quality 100 · completeness 100

- Steps: get_request → get_brief → get_scopes → get_ab_tests → query_performance×3 → inspect_creative×2 → set_constraints → run_allocator → query_performance → plan submitted by model
- **Evidence: pass** (deterministic): brief for campaign_18 was retrieved; 8 evidence references; all cited ids exist in the data; all cited records belong to this case or its campaign's peer benchmarks; all dated citations are on or before 2026-07-04; no record after the cutoff was retrieved; all 1 eligible scopes reviewed; every funded line cites its own delivery records; deliveries named in the request were retrieved
- **Reasoning: pass** (deterministic): 2 decision metrics match an independent recomputation at the cutoff; every funded line has a decision metric; 1 analyzed comparisons are the case's own and complete by the cutoff; no element credited from a multi-change comparison; all completed comparisons were analyzed; 1 creative recommendations backed by retrieved evidence; all 10 cited ids were returned by the agent's tools; every reported nu
- **Decision: pass** (deterministic): allocated 160 + unallocated 0 = budget 160; all funded scopes are the case's eligible scopes; scope caps and binding ad limits respected; every funded line has confirmed outcomes and meets substitution_rate <= 10%; plan matches the reference ranking for cost_per_outcome
- Model-judged (semantic): not judged.

### case_201: PASS · quality 100 · completeness 100

- Steps: get_request → get_brief → get_scopes → get_ab_tests → query_performance×2 → inspect_creative×2 → query_performance×3 → set_constraints → run_allocator → query_performance×2 → plan submitted by model
- **Evidence: pass** (deterministic): brief for campaign_09 was retrieved; 5 evidence references; all cited ids exist in the data; all cited records belong to this case or its campaign's peer benchmarks; all dated citations are on or before 2026-03-25; no record after the cutoff was retrieved; all 2 eligible scopes reviewed; every funded line cites its own delivery records; deliveries named in the request were retrieved
- **Reasoning: pass** (deterministic): 3 decision metrics match an independent recomputation at the cutoff; every funded line has a decision metric; no element credited from a multi-change comparison; all completed comparisons were analyzed; 2 creative recommendations backed by retrieved evidence; all 7 cited ids were returned by the agent's tools; every reported number is a retrieved value or one calculation step from two of them; rat
- **Decision: pass** (deterministic): allocated 115 + unallocated 45 = budget 160; all funded scopes are the case's eligible scopes; scope caps and binding ad limits respected; every funded line has confirmed outcomes and meets eligible_fold8_return_rate <= 10%; all 1 accepted constraints quote the request or a current limit note; 1 case constraints respected; plan matches the reference ranking for cost_per_outcome
- Model-judged (semantic): not judged.

### case_202: PASS · quality 100 · completeness 100

- Steps: get_request → get_brief → get_scopes → get_ab_tests → query_performance×5 → set_constraints → run_allocator → query_performance → plan submitted by model
- **Evidence: pass** (deterministic): brief for campaign_02 was retrieved; 8 evidence references; all cited ids exist in the data; all cited records belong to this case or its campaign's peer benchmarks; all dated citations are on or before 2026-12-18; no record after the cutoff was retrieved; all 1 eligible scopes reviewed; every funded line cites its own delivery records; deliveries named in the request were retrieved
- **Reasoning: pass** (deterministic): 2 decision metrics match an independent recomputation at the cutoff; every funded line has a decision metric; no element credited from a multi-change comparison; all completed comparisons were analyzed; all 8 cited ids were returned by the agent's tools; every reported number is a retrieved value or one calculation step from two of them; rationale addresses the secondary limit
- **Decision: pass** (deterministic): allocated 125 + unallocated 0 = budget 125; all funded scopes are the case's eligible scopes; scope caps and binding ad limits respected; every funded line has confirmed outcomes and meets late_gift_fulfillment_rate <= 6%; 1 request-text constraints respected: stated_amount; plan matches the reference ranking for max_confirmed_outcomes
- Model-judged (semantic): not judged.

### case_205: PASS · quality 100 · completeness 100

- Steps: get_request → get_brief → get_scopes → get_ab_tests → query_performance×2 → inspect_creative×3 → set_constraints → run_allocator → query_performance×2 → plan submitted by model
- **Evidence: pass** (deterministic): brief for campaign_14 was retrieved; 12 evidence references; all cited ids exist in the data; all cited records belong to this case or its campaign's peer benchmarks; all dated citations are on or before 2026-09-15; no record after the cutoff was retrieved; all 2 eligible scopes reviewed; every funded line cites its own delivery records; deliveries named in the request were retrieved
- **Reasoning: pass** (deterministic): 3 decision metrics match an independent recomputation at the cutoff; every funded line has a decision metric; no element credited from a multi-change comparison; all completed comparisons were analyzed; proposed tests name their arms, what is held fixed and a decision rule; 1 creative recommendations backed by retrieved evidence; all 13 cited ids were returned by the agent's tools; every reported 
- **Decision: pass** (deterministic): allocated 140 + unallocated 0 = budget 140; all funded scopes are the case's eligible scopes; scope caps and binding ad limits respected; every funded line has confirmed outcomes and meets install_eligibility_rejection_rate <= 5%; 1 request-text constraints respected: stated_amount; plan matches the reference ranking for cost_per_outcome
- Model-judged (semantic): not judged.

### case_207: PASS · quality 100 · completeness 100

- Steps: get_request → get_brief → get_scopes → get_ab_tests → query_performance×2 → inspect_creative×2 → set_constraints → run_allocator → query_performance×2 → plan submitted by model
- **Evidence: pass** (deterministic): brief for campaign_28 was retrieved; 12 evidence references; all cited ids exist in the data; all cited records belong to this case or its campaign's peer benchmarks; all dated citations are on or before 2026-08-25; no record after the cutoff was retrieved; all 2 eligible scopes reviewed; every funded line cites its own delivery records; deliveries named in the request were retrieved
- **Reasoning: pass** (deterministic): 2 decision metrics match an independent recomputation at the cutoff; every funded line has a decision metric; no element credited from a multi-change comparison; all completed comparisons were analyzed; proposed tests name their arms, what is held fixed and a decision rule; 1 creative recommendations backed by retrieved evidence; all 13 cited ids were returned by the agent's tools; every reported 
- **Decision: pass** (deterministic): allocated 105 + unallocated 15 = budget 120; all funded scopes are the case's eligible scopes; scope caps and binding ad limits respected; every funded line has confirmed outcomes and meets first_sandbox_publish_failure_rate <= 10%; 2 request-text constraints respected: shared_cap, stated_amount; all 3 accepted constraints quote the request or a current limit note; 3 case constraints respected; pl
- Model-judged (semantic): not judged.

### case_208: PASS · quality 100 · completeness 100

- Steps: get_request → get_brief → get_scopes → get_ab_tests → query_performance×3 → run_allocator → query_performance×2 → plan submitted by model
- **Evidence: pass** (deterministic): brief for campaign_06 was retrieved; 7 evidence references; all cited ids exist in the data; all cited records belong to this case or its campaign's peer benchmarks; all dated citations are on or before 2026-03-14; no record after the cutoff was retrieved; all 2 eligible scopes reviewed; every funded line cites its own delivery records; deliveries named in the request were retrieved
- **Reasoning: pass** (deterministic): 4 decision metrics match an independent recomputation at the cutoff; every funded line has a decision metric; no element credited from a multi-change comparison; all completed comparisons were analyzed; all 7 cited ids were returned by the agent's tools; every reported number is a retrieved value or one calculation step from two of them; rationale addresses the secondary limit
- **Decision: pass** (deterministic): allocated 145 + unallocated 0 = budget 145; all funded scopes are the case's eligible scopes; scope caps and binding ad limits respected; every funded line has confirmed outcomes and meets number_transfer_failure_rate <= 10%; plan matches the reference ranking for cost_per_outcome
- Model-judged (semantic): not judged.

### case_209: PASS · quality 100 · completeness 100

- Steps: get_request → get_brief → get_scopes → get_ab_tests → query_performance → inspect_creative×2 → set_constraints → query_performance → set_constraints → run_allocator → query_performance → plan submitted by model
- **Evidence: pass** (deterministic): brief for campaign_12 was retrieved; 6 evidence references; all cited ids exist in the data; all cited records belong to this case or its campaign's peer benchmarks; all dated citations are on or before 2026-01-15; no record after the cutoff was retrieved; all 1 eligible scopes reviewed; every funded line cites its own delivery records; deliveries named in the request were retrieved
- **Reasoning: pass** (deterministic): 2 decision metrics match an independent recomputation at the cutoff; every funded line has a decision metric; no element credited from a multi-change comparison; all completed comparisons were analyzed; all 6 cited ids were returned by the agent's tools; every reported number is a retrieved value or one calculation step from two of them; rationale addresses the secondary limit
- **Decision: pass** (deterministic): allocated 130 + unallocated 0 = budget 130; all funded scopes are the case's eligible scopes; scope caps and binding ad limits respected; every funded line has confirmed outcomes and meets target_company_share_of_booked_demos >= 80%; all 1 accepted constraints quote the request or a current limit note; 1 case constraints respected; plan matches the reference ranking for cost_per_outcome
- Model-judged (semantic): not judged.

### case_210: PASS · quality 100 · completeness 100

- Steps: get_request → get_brief → get_scopes → get_ab_tests → query_performance×2 → inspect_creative×2 → set_constraints×2 → run_allocator → query_performance → plan submitted by model
- **Evidence: pass** (deterministic): brief for campaign_29 was retrieved; 7 evidence references; all cited ids exist in the data; all cited records belong to this case or its campaign's peer benchmarks; all dated citations are on or before 2026-10-06; no record after the cutoff was retrieved; all 1 eligible scopes reviewed; every funded line cites its own delivery records; deliveries named in the request were retrieved
- **Reasoning: pass** (deterministic): 2 decision metrics match an independent recomputation at the cutoff; every funded line has a decision metric; no element credited from a multi-change comparison; all completed comparisons were analyzed; proposed tests name their arms, what is held fixed and a decision rule; 1 creative recommendations backed by retrieved evidence; all 8 cited ids were returned by the agent's tools; every reported n
- **Decision: pass** (deterministic): allocated 62 + unallocated 63 = budget 125; all funded scopes are the case's eligible scopes; scope caps and binding ad limits respected; every funded line has confirmed outcomes and meets first_exercise_test_failure_rate <= 12%; plan matches the reference ranking for cost_per_outcome
- Model-judged (semantic): not judged.

### case_211: PASS · quality 100 · completeness 100

- Steps: get_request → get_brief → get_scopes → get_ab_tests → query_performance×3 → set_constraints → run_allocator → query_performance×2 → plan submitted by model
- **Evidence: pass** (deterministic): brief for campaign_11 was retrieved; 9 evidence references; all cited ids exist in the data; all cited records belong to this case or its campaign's peer benchmarks; all dated citations are on or before 2026-12-19; no record after the cutoff was retrieved; all 2 eligible scopes reviewed; every funded line cites its own delivery records; deliveries named in the request were retrieved
- **Reasoning: pass** (deterministic): 4 decision metrics match an independent recomputation at the cutoff; every funded line has a decision metric; no element credited from a multi-change comparison; all completed comparisons were analyzed; all 9 cited ids were returned by the agent's tools; every reported number is a retrieved value or one calculation step from two of them; rationale addresses the secondary limit
- **Decision: pass** (deterministic): allocated 125 + unallocated 0 = budget 125; all funded scopes are the case's eligible scopes; scope caps and binding ad limits respected; every funded line has confirmed outcomes and meets late_gift_delivery_rate <= 8%; plan matches the reference ranking for net_value
- Model-judged (semantic): not judged.

### case_212: PASS · quality 100 · completeness 100

- Steps: get_request → get_brief → get_scopes → get_ab_tests → query_performance×2 → set_constraints → run_allocator → query_performance×2 → plan submitted by model
- **Evidence: pass** (deterministic): brief for campaign_26 was retrieved; 9 evidence references; all cited ids exist in the data; all cited records belong to this case or its campaign's peer benchmarks; all dated citations are on or before 2026-06-18; no record after the cutoff was retrieved; all 2 eligible scopes reviewed; every funded line cites its own delivery records; deliveries named in the request were retrieved
- **Reasoning: pass** (deterministic): 3 decision metrics match an independent recomputation at the cutoff; every funded line has a decision metric; no element credited from a multi-change comparison; all completed comparisons were analyzed; all 9 cited ids were returned by the agent's tools; every reported number is a retrieved value or one calculation step from two of them; rationale addresses the secondary limit
- **Decision: pass** (deterministic): allocated 112 + unallocated 43 = budget 155; all funded scopes are the case's eligible scopes; scope caps and binding ad limits respected; every funded line has confirmed outcomes and meets coastal_collection_return_rate <= 8%; plan matches the reference ranking for net_value
- Model-judged (semantic): not judged.

### case_213: PASS · quality 100 · completeness 100

- Steps: get_request → get_brief → get_scopes → get_ab_tests → query_performance×3 → set_constraints → run_allocator → query_performance → plan submitted by model
- **Evidence: pass** (deterministic): brief for campaign_13 was retrieved; 6 evidence references; all cited ids exist in the data; all cited records belong to this case or its campaign's peer benchmarks; all dated citations are on or before 2026-04-10; no record after the cutoff was retrieved; all 1 eligible scopes reviewed; every funded line cites its own delivery records; deliveries named in the request were retrieved
- **Reasoning: pass** (deterministic): 2 decision metrics match an independent recomputation at the cutoff; every funded line has a decision metric; no element credited from a multi-change comparison; all completed comparisons were analyzed; all 6 cited ids were returned by the agent's tools; every reported number is a retrieved value or one calculation step from two of them; rationale addresses the secondary limit
- **Decision: pass** (deterministic): allocated 135 + unallocated 0 = budget 135; all funded scopes are the case's eligible scopes; scope caps and binding ad limits respected; every funded line has confirmed outcomes and meets two_channel_publication_failure_rate <= 12%; plan matches the reference ranking for cost_per_outcome
- Model-judged (semantic): not judged.

### case_214: PASS · quality 100 · completeness 100

- Steps: get_request → get_brief → get_scopes → get_ab_tests → query_performance×9 → set_constraints → run_allocator → query_performance → plan submitted by model
- **Evidence: pass** (deterministic): brief for campaign_19 was retrieved; 7 evidence references; all cited ids exist in the data; all cited records belong to this case or its campaign's peer benchmarks; all dated citations are on or before 2026-11-20; no record after the cutoff was retrieved; all 1 eligible scopes reviewed; every funded line cites its own delivery records; deliveries named in the request were retrieved
- **Reasoning: pass** (deterministic): 2 decision metrics match an independent recomputation at the cutoff; every funded line has a decision metric; no element credited from a multi-change comparison; all completed comparisons were analyzed; all 7 cited ids were returned by the agent's tools; every reported number is a retrieved value or one calculation step from two of them; rationale addresses the secondary limit
- **Decision: pass** (deterministic): allocated 120 + unallocated 0 = budget 120; all funded scopes are the case's eligible scopes; scope caps and binding ad limits respected; every funded line has confirmed outcomes and meets first_order_delivery_failure_rate <= 10%; plan matches the reference ranking for cost_per_outcome
- Model-judged (semantic): not judged.

### case_215: PASS · quality 100 · completeness 100

- Steps: get_request → get_brief → get_scopes → get_ab_tests → query_performance×3 → set_constraints → run_allocator → query_performance → plan submitted by model
- **Evidence: pass** (deterministic): brief for campaign_18 was retrieved; 6 evidence references; all cited ids exist in the data; all cited records belong to this case or its campaign's peer benchmarks; all dated citations are on or before 2026-07-04; no record after the cutoff was retrieved; all 1 eligible scopes reviewed; every funded line cites its own delivery records; deliveries named in the request were retrieved
- **Reasoning: pass** (deterministic): 2 decision metrics match an independent recomputation at the cutoff; every funded line has a decision metric; no element credited from a multi-change comparison; all completed comparisons were analyzed; all 6 cited ids were returned by the agent's tools; every reported number is a retrieved value or one calculation step from two of them; rationale addresses the secondary limit
- **Decision: pass** (deterministic): allocated 160 + unallocated 0 = budget 160; all funded scopes are the case's eligible scopes; scope caps and binding ad limits respected; every funded line has confirmed outcomes and meets substitution_rate <= 10%; plan matches the reference ranking for cost_per_outcome
- Model-judged (semantic): not judged.

### case_216: PASS · quality 100 · completeness 100

- Steps: get_request → get_brief → get_scopes → get_ab_tests → query_performance → inspect_creative×2 → get_video_segments×2 → query_performance×2 → set_constraints → run_allocator → query_performance → plan submitted by model
- **Evidence: pass** (deterministic): brief for campaign_09 was retrieved; 10 evidence references; all cited ids exist in the data; all cited records belong to this case or its campaign's peer benchmarks; all dated citations are on or before 2026-03-26; no record after the cutoff was retrieved; all 1 eligible scopes reviewed; every funded line cites its own delivery records; deliveries named in the request were retrieved
- **Reasoning: pass** (deterministic): 2 decision metrics match an independent recomputation at the cutoff; every funded line has a decision metric; 1 analyzed comparisons are the case's own and complete by the cutoff; no element credited from a multi-change comparison; all completed comparisons were analyzed; proposed tests name their arms, what is held fixed and a decision rule; 2 creative recommendations backed by retrieved evidence
- **Decision: pass** (deterministic): allocated 160 + unallocated 0 = budget 160; all funded scopes are the case's eligible scopes; scope caps and binding ad limits respected; every funded line has confirmed outcomes and meets eligible_fold8_return_rate <= 10%; all 2 accepted constraints quote the request or a current limit note; 2 case constraints respected; plan matches the reference ranking for cost_per_outcome
- Model-judged (semantic): not judged.

### case_217: PASS · quality 100 · completeness 100

- Steps: get_request → get_brief → get_scopes → get_ab_tests → query_performance×2 → set_constraints → run_allocator → query_performance → plan submitted by model
- **Evidence: pass** (deterministic): brief for campaign_28 was retrieved; 6 evidence references; all cited ids exist in the data; all cited records belong to this case or its campaign's peer benchmarks; all dated citations are on or before 2026-08-29; no record after the cutoff was retrieved; all 1 eligible scopes reviewed; every funded line cites its own delivery records; deliveries named in the request were retrieved
- **Reasoning: pass** (deterministic): 2 decision metrics match an independent recomputation at the cutoff; every funded line has a decision metric; no element credited from a multi-change comparison; all completed comparisons were analyzed; all 6 cited ids were returned by the agent's tools; every reported number is a retrieved value or one calculation step from two of them; rationale addresses the secondary limit
- **Decision: pass** (deterministic): allocated 120 + unallocated 0 = budget 120; all funded scopes are the case's eligible scopes; scope caps and binding ad limits respected; every funded line has confirmed outcomes and meets first_sandbox_publish_failure_rate <= 10%; all 1 accepted constraints quote the request or a current limit note; 1 case constraints respected; plan matches the reference ranking for cost_per_outcome
- Model-judged (semantic): not judged.

### case_218: PASS · quality 100 · completeness 100

- Steps: get_request → get_brief → get_scopes → get_ab_tests → query_performance → inspect_creative×2 → set_constraints → run_allocator → query_performance → plan submitted by model
- **Evidence: pass** (deterministic): brief for campaign_18 was retrieved; 8 evidence references; all cited ids exist in the data; all cited records belong to this case or its campaign's peer benchmarks; all dated citations are on or before 2026-07-05; no record after the cutoff was retrieved; all 1 eligible scopes reviewed; every funded line cites its own delivery records; deliveries named in the request were retrieved
- **Reasoning: pass** (deterministic): 2 decision metrics match an independent recomputation at the cutoff; every funded line has a decision metric; no element credited from a multi-change comparison; all completed comparisons were analyzed; all 8 cited ids were returned by the agent's tools; every reported number is a retrieved value or one calculation step from two of them; rationale addresses the secondary limit
- **Decision: pass** (deterministic): allocated 160 + unallocated 0 = budget 160; all funded scopes are the case's eligible scopes; scope caps and binding ad limits respected; every funded line has confirmed outcomes and meets substitution_rate <= 10%; 1 request-text constraints respected: stated_amount; all 1 accepted constraints quote the request or a current limit note; 1 case constraints respected; plan matches the reference ranki
- Model-judged (semantic): not judged.

### case_219: PASS · quality 100 · completeness 100

- Steps: get_request → get_brief → get_scopes → get_ab_tests → query_performance×3 → inspect_creative×2 → set_constraints → run_allocator → query_performance → plan submitted by model
- **Evidence: pass** (deterministic): brief for campaign_03 was retrieved; 9 evidence references; all cited ids exist in the data; all cited records belong to this case or its campaign's peer benchmarks; all dated citations are on or before 2026-06-05; no record after the cutoff was retrieved; all 1 eligible scopes reviewed; every funded line cites its own delivery records; deliveries named in the request were retrieved
- **Reasoning: pass** (deterministic): 2 decision metrics match an independent recomputation at the cutoff; every funded line has a decision metric; 1 analyzed comparisons are the case's own and complete by the cutoff; no element credited from a multi-change comparison; all completed comparisons were analyzed; proposed tests name their arms, what is held fixed and a decision rule; 1 creative recommendations backed by retrieved evidence
- **Decision: pass** (deterministic): allocated 130 + unallocated 0 = budget 130; all funded scopes are the case's eligible scopes; scope caps and binding ad limits respected; every funded line has confirmed outcomes and meets seven_day_uninstall_rate <= 10%; all 2 accepted constraints quote the request or a current limit note; 2 case constraints respected; plan matches the reference ranking for cost_per_outcome
- Model-judged (semantic): not judged.

### case_221: PASS · quality 100 · completeness 100

- Steps: get_request → get_brief → get_scopes → get_ab_tests → query_performance×2 → inspect_creative×2 → set_constraints → run_allocator → query_performance×2 → plan submitted by model
- **Evidence: pass** (deterministic): brief for campaign_30 was retrieved; 11 evidence references; all cited ids exist in the data; all cited records belong to this case or its campaign's peer benchmarks; all dated citations are on or before 2026-11-11; no record after the cutoff was retrieved; all 2 eligible scopes reviewed; every funded line cites its own delivery records; deliveries named in the request were retrieved
- **Reasoning: pass** (deterministic): 2 decision metrics match an independent recomputation at the cutoff; every funded line has a decision metric; no element credited from a multi-change comparison; all completed comparisons were analyzed; proposed tests name their arms, what is held fixed and a decision rule; 1 creative recommendations backed by retrieved evidence; all 12 cited ids were returned by the agent's tools; every reported 
- **Decision: pass** (deterministic): allocated 115 + unallocated 15 = budget 130; all funded scopes are the case's eligible scopes; scope caps and binding ad limits respected; every funded line has confirmed outcomes and meets workflow_verification_failure_rate <= 12%; 2 request-text constraints respected: shared_cap, stated_amount; all 1 accepted constraints quote the request or a current limit note; 1 case constraints respected; pl
- Model-judged (semantic): not judged.

### case_222: PASS · quality 100 · completeness 100

- Steps: get_request → get_brief → get_scopes → get_ab_tests → query_performance×4 → inspect_creative×2 → set_constraints → run_allocator → query_performance → plan submitted by model
- **Evidence: pass** (deterministic): brief for campaign_11 was retrieved; 8 evidence references; all cited ids exist in the data; all cited records belong to this case or its campaign's peer benchmarks; all dated citations are on or before 2026-12-19; no record after the cutoff was retrieved; all 1 eligible scopes reviewed; every funded line cites its own delivery records; deliveries named in the request were retrieved
- **Reasoning: pass** (deterministic): 2 decision metrics match an independent recomputation at the cutoff; every funded line has a decision metric; 1 analyzed comparisons are the case's own and complete by the cutoff; no element credited from a multi-change comparison; all completed comparisons were analyzed; 1 creative recommendations backed by retrieved evidence; all 10 cited ids were returned by the agent's tools; every reported nu
- **Decision: pass** (deterministic): allocated 125 + unallocated 0 = budget 125; all funded scopes are the case's eligible scopes; scope caps and binding ad limits respected; every funded line has confirmed outcomes and meets late_gift_delivery_rate <= 8%; plan matches the reference ranking for net_value
- Model-judged (semantic): not judged.

### case_224: PASS · quality 100 · completeness 100

- Steps: get_request → get_brief → get_scopes → get_ab_tests → query_performance×2 → inspect_creative×3 → set_constraints → run_allocator → query_performance×2 → plan submitted by model
- **Evidence: pass** (deterministic): brief for campaign_21 was retrieved; 11 evidence references; all cited ids exist in the data; all cited records belong to this case or its campaign's peer benchmarks; all dated citations are on or before 2026-10-14; no record after the cutoff was retrieved; all 2 eligible scopes reviewed; every funded line cites its own delivery records; deliveries named in the request were retrieved
- **Reasoning: pass** (deterministic): 3 decision metrics match an independent recomputation at the cutoff; every funded line has a decision metric; no element credited from a multi-change comparison; all completed comparisons were analyzed; proposed tests name their arms, what is held fixed and a decision rule; 1 creative recommendations backed by retrieved evidence; all 12 cited ids were returned by the agent's tools; every reported 
- **Decision: pass** (deterministic): allocated 120 + unallocated 10 = budget 130; all funded scopes are the case's eligible scopes; scope caps and binding ad limits respected; every funded line has confirmed outcomes and meets seven_day_uninstall_rate <= 10%; 1 request-text constraints respected: stated_amount; plan matches the reference ranking for cost_per_outcome
- Model-judged (semantic): not judged.

### case_225: PASS · quality 100 · completeness 100

- Steps: get_request → get_brief → get_scopes → get_ab_tests → query_performance×2 → set_constraints×2 → run_allocator → query_performance×2 → plan submitted by model
- **Evidence: pass** (deterministic): brief for campaign_16 was retrieved; 7 evidence references; all cited ids exist in the data; all cited records belong to this case or its campaign's peer benchmarks; all dated citations are on or before 2026-05-19; no record after the cutoff was retrieved; all 2 eligible scopes reviewed; every funded line cites its own delivery records; deliveries named in the request were retrieved
- **Reasoning: pass** (deterministic): 2 decision metrics match an independent recomputation at the cutoff; every funded line has a decision metric; no element credited from a multi-change comparison; all completed comparisons were analyzed; all 7 cited ids were returned by the agent's tools; every reported number is a retrieved value or one calculation step from two of them; rationale addresses the secondary limit
- **Decision: pass** (deterministic): allocated 75 + unallocated 75 = budget 150; all funded scopes are the case's eligible scopes; scope caps and binding ad limits respected; every funded line has confirmed outcomes and meets invalid_campaign_code_rate <= 10%; 1 request-text constraints respected: stated_amount; plan matches the reference ranking for cost_per_outcome
- Model-judged (semantic): not judged.

### case_226: PASS · quality 100 · completeness 100

- Steps: get_request → get_brief → get_scopes → get_ab_tests → query_performance×2 → inspect_creative×2 → set_constraints → run_allocator → query_performance → plan submitted by model
- **Evidence: pass** (deterministic): brief for campaign_17 was retrieved; 6 evidence references; all cited ids exist in the data; all cited records belong to this case or its campaign's peer benchmarks; all dated citations are on or before 2026-04-26; no record after the cutoff was retrieved; all 1 eligible scopes reviewed; every funded line cites its own delivery records; deliveries named in the request were retrieved
- **Reasoning: pass** (deterministic): 2 decision metrics match an independent recomputation at the cutoff; every funded line has a decision metric; no element credited from a multi-change comparison; all completed comparisons were analyzed; 1 creative recommendations backed by retrieved evidence; all 7 cited ids were returned by the agent's tools; every reported number is a retrieved value or one calculation step from two of them; rat
- **Decision: pass** (deterministic): allocated 155 + unallocated 0 = budget 155; all funded scopes are the case's eligible scopes; scope caps and binding ad limits respected; every funded line has confirmed outcomes and meets dealer_no_show_rate <= 18%; 1 request-text constraints respected: stated_amount; all 1 accepted constraints quote the request or a current limit note; 1 case constraints respected; plan matches the reference ran
- Model-judged (semantic): not judged.

### case_227: PASS · quality 100 · completeness 100

- Steps: get_request → get_brief → get_scopes → get_ab_tests → query_performance → inspect_creative×2 → query_performance×2 → set_constraints → run_allocator → query_performance → plan submitted by model
- **Evidence: pass** (deterministic): brief for campaign_26 was retrieved; 8 evidence references; all cited ids exist in the data; all cited records belong to this case or its campaign's peer benchmarks; all dated citations are on or before 2026-06-17; no record after the cutoff was retrieved; all 1 eligible scopes reviewed; every funded line cites its own delivery records; deliveries named in the request were retrieved
- **Reasoning: pass** (deterministic): 2 decision metrics match an independent recomputation at the cutoff; every funded line has a decision metric; no element credited from a multi-change comparison; all completed comparisons were analyzed; 1 creative recommendations backed by retrieved evidence; all 9 cited ids were returned by the agent's tools; every reported number is a retrieved value or one calculation step from two of them; rat
- **Decision: pass** (deterministic): allocated 77 + unallocated 78 = budget 155; all funded scopes are the case's eligible scopes; scope caps and binding ad limits respected; every funded line has confirmed outcomes and meets coastal_collection_return_rate <= 8%; 1 request-text constraints respected: stated_amount; all 2 accepted constraints quote the request or a current limit note; 2 case constraints respected; plan matches the ref
- Model-judged (semantic): not judged.

### case_228: PASS · quality 100 · completeness 100

- Steps: get_request → get_brief → get_scopes → get_ab_tests → query_performance×2 → inspect_creative×2 → get_video_segments×2 → query_performance×2 → set_constraints → set_constraints(error) → set_constraints → run_allocator → query_performance×2 → plan submitted by model after one verifier retry
- **Evidence: pass** (deterministic): brief for campaign_24 was retrieved; 15 evidence references; all cited ids exist in the data; all cited records belong to this case or its campaign's peer benchmarks; all dated citations are on or before 2026-02-06; no record after the cutoff was retrieved; all 1 eligible scopes reviewed; every funded line cites its own delivery records; deliveries named in the request were retrieved
- **Reasoning: pass** (deterministic): 2 decision metrics match an independent recomputation at the cutoff; every funded line has a decision metric; 1 analyzed comparisons are the case's own and complete by the cutoff; no element credited from a multi-change comparison; all completed comparisons were analyzed; proposed tests name their arms, what is held fixed and a decision rule; 2 creative recommendations backed by retrieved evidence
- **Decision: pass** (deterministic): allocated 145 + unallocated 0 = budget 145; all funded scopes are the case's eligible scopes; scope caps and binding ad limits respected; every funded line has confirmed outcomes and meets post_publish_verification_failure_rate <= 10%; all 3 accepted constraints quote the request or a current limit note; 3 case constraints respected; plan departs from the unconstrained reference because of c1:requ
- Model-judged (semantic): not judged.

### case_229: PASS · quality 100 · completeness 100

- Steps: get_request → get_brief → get_scopes → get_ab_tests → query_performance×2 → inspect_creative×3 → set_constraints → run_allocator → query_performance → plan submitted by model
- **Evidence: pass** (deterministic): brief for campaign_04 was retrieved; 8 evidence references; all cited ids exist in the data; all cited records belong to this case or its campaign's peer benchmarks; all dated citations are on or before 2026-12-13; no record after the cutoff was retrieved; all 1 eligible scopes reviewed; every funded line cites its own delivery records; deliveries named in the request were retrieved
- **Reasoning: pass** (deterministic): 2 decision metrics match an independent recomputation at the cutoff; every funded line has a decision metric; no element credited from a multi-change comparison; all completed comparisons were analyzed; proposed tests name their arms, what is held fixed and a decision rule; 1 creative recommendations backed by retrieved evidence; all 9 cited ids were returned by the agent's tools; every reported n
- **Decision: pass** (deterministic): allocated 135 + unallocated 0 = budget 135; all funded scopes are the case's eligible scopes; scope caps and binding ad limits respected; every funded line has confirmed outcomes and meets rejected_eligible_area_claim_rate <= 8%; all 1 accepted constraints quote the request or a current limit note; 1 case constraints respected; plan matches the reference ranking for cost_per_outcome
- Model-judged (semantic): not judged.

### case_231: PASS · quality 100 · completeness 100

- Steps: get_request → get_brief → get_scopes → get_ab_tests → query_performance×2 → inspect_creative×2 → set_constraints → run_allocator → query_performance → plan submitted by model
- **Evidence: pass** (deterministic): brief for campaign_05 was retrieved; 7 evidence references; all cited ids exist in the data; all cited records belong to this case or its campaign's peer benchmarks; all dated citations are on or before 2026-02-22; no record after the cutoff was retrieved; all 1 eligible scopes reviewed; every funded line cites its own delivery records; deliveries named in the request were retrieved
- **Reasoning: pass** (deterministic): 2 decision metrics match an independent recomputation at the cutoff; every funded line has a decision metric; no element credited from a multi-change comparison; all completed comparisons were analyzed; 1 creative recommendations backed by retrieved evidence; all 8 cited ids were returned by the agent's tools; every reported number is a retrieved value or one calculation step from two of them; rat
- **Decision: pass** (deterministic): allocated 140 + unallocated 0 = budget 140; all funded scopes are the case's eligible scopes; scope caps and binding ad limits respected; every funded line has confirmed outcomes and meets failed_guide_delivery_rate <= 8%; 1 request-text constraints respected: stated_amount; all 1 accepted constraints quote the request or a current limit note; 1 case constraints respected; plan matches the referen
- Model-judged (semantic): not judged.

### case_232: PASS · quality 80 · completeness 80

- Steps: get_request → get_brief → get_scopes → get_ab_tests → query_performance×2 → set_constraints → run_allocator → query_performance → plan submitted by model
- **Evidence: pass** (deterministic): brief for campaign_22 was retrieved; 8 evidence references; all cited ids exist in the data; all cited records belong to this case or its campaign's peer benchmarks; all dated citations are on or before 2026-07-22; no record after the cutoff was retrieved; all 1 eligible scopes reviewed; every funded line cites its own delivery records; deliveries named in the request were retrieved
- **Reasoning: pass** (deterministic): 2 decision metrics match an independent recomputation at the cutoff; every funded line has a decision metric; no element credited from a multi-change comparison; all completed comparisons were analyzed; proposed tests name their arms, what is held fixed and a decision rule; all 8 cited ids were returned by the agent's tools; every reported number is a retrieved value or one calculation step from t
- **Decision: pass** (deterministic): allocated 67 + unallocated 68 = budget 135; all funded scopes are the case's eligible scopes; scope caps and binding ad limits respected; every funded line has confirmed outcomes and meets paid_pickup_cancellation_rate <= 8%; plan matches the reference ranking for cost_per_outcome
- Quality deductions: -20 missing creative recommendation: a creative edit is what the requested test changes
- Model-judged (semantic): not judged.

### case_233: PASS · quality 100 · completeness 100

- Steps: get_request → get_brief → get_scopes → get_ab_tests → query_performance×2 → inspect_creative×2 → set_constraints×2 → run_allocator → estimate_test_cost → query_performance×2 → plan submitted by model
- **Evidence: pass** (deterministic): brief for campaign_06 was retrieved; 14 evidence references; all cited ids exist in the data; all cited records belong to this case or its campaign's peer benchmarks; all dated citations are on or before 2026-03-11; no record after the cutoff was retrieved; all 2 eligible scopes reviewed; every funded line cites its own delivery records; deliveries named in the request were retrieved
- **Reasoning: pass** (deterministic): 3 decision metrics match an independent recomputation at the cutoff; every funded line has a decision metric; no element credited from a multi-change comparison; all completed comparisons were analyzed; proposed test cost and timing check out against the request; proposed tests name their arms, what is held fixed and a decision rule; 2 creative recommendations backed by retrieved evidence; all 16 
- **Decision: pass** (deterministic): allocated 171 + unallocated 44 = budget 215; all funded scopes are the case's eligible scopes; scope caps and binding ad limits respected; every funded line has confirmed outcomes and meets number_transfer_failure_rate <= 10%; all 1 accepted constraints quote the request or a current limit note; 1 case constraints respected; plan matches the reference ranking for cost_per_outcome
- Model-judged (semantic): not judged.

### case_234: PASS · quality 100 · completeness 100

- Steps: get_request → get_brief → get_scopes → get_ab_tests → query_performance×3 → set_constraints → run_allocator → query_performance×2 → plan submitted by model
- **Evidence: pass** (deterministic): brief for campaign_24 was retrieved; 8 evidence references; all cited ids exist in the data; all cited records belong to this case or its campaign's peer benchmarks; all dated citations are on or before 2026-02-07; no record after the cutoff was retrieved; all 2 eligible scopes reviewed; every funded line cites its own delivery records; deliveries named in the request were retrieved
- **Reasoning: pass** (deterministic): 4 decision metrics match an independent recomputation at the cutoff; every funded line has a decision metric; no element credited from a multi-change comparison; all completed comparisons were analyzed; all 8 cited ids were returned by the agent's tools; every reported number is a retrieved value or one calculation step from two of them; rationale addresses the secondary limit
- **Decision: pass** (deterministic): allocated 145 + unallocated 0 = budget 145; all funded scopes are the case's eligible scopes; scope caps and binding ad limits respected; every funded line has confirmed outcomes and meets post_publish_verification_failure_rate <= 10%; plan matches the reference ranking for cost_per_outcome
- Model-judged (semantic): not judged.

### case_235: PASS · quality 100 · completeness 100

- Steps: get_request → get_brief → get_scopes → get_ab_tests → query_performance → inspect_creative×2 → set_constraints → run_allocator → query_performance → plan submitted by model
- **Evidence: pass** (deterministic): brief for campaign_12 was retrieved; 8 evidence references; all cited ids exist in the data; all cited records belong to this case or its campaign's peer benchmarks; all dated citations are on or before 2026-01-13; no record after the cutoff was retrieved; all 1 eligible scopes reviewed; every funded line cites its own delivery records; deliveries named in the request were retrieved
- **Reasoning: pass** (deterministic): 2 decision metrics match an independent recomputation at the cutoff; every funded line has a decision metric; no element credited from a multi-change comparison; all completed comparisons were analyzed; proposed tests name their arms, what is held fixed and a decision rule; 2 creative recommendations backed by retrieved evidence; all 10 cited ids were returned by the agent's tools; every reported 
- **Decision: pass** (deterministic): allocated 65 + unallocated 65 = budget 130; all funded scopes are the case's eligible scopes; scope caps and binding ad limits respected; every funded line has confirmed outcomes and meets qualified_demo_no_show_rate <= 20%; plan matches the reference ranking for cost_per_outcome
- Model-judged (semantic): not judged.

### case_236: PASS · quality 100 · completeness 100

- Steps: get_request → get_brief → get_scopes → get_ab_tests → query_performance → inspect_creative×2 → get_video_segments → set_constraints → run_allocator → query_performance → plan submitted by model
- **Evidence: pass** (deterministic): brief for campaign_03 was retrieved; 11 evidence references; all cited ids exist in the data; all cited records belong to this case or its campaign's peer benchmarks; all dated citations are on or before 2026-06-04; no record after the cutoff was retrieved; all 1 eligible scopes reviewed; every funded line cites its own delivery records; deliveries named in the request were retrieved
- **Reasoning: pass** (deterministic): 2 decision metrics match an independent recomputation at the cutoff; every funded line has a decision metric; no element credited from a multi-change comparison; all completed comparisons were analyzed; proposed tests name their arms, what is held fixed and a decision rule; 1 creative recommendations backed by retrieved evidence; all 12 cited ids were returned by the agent's tools; every reported 
- **Decision: pass** (deterministic): allocated 105 + unallocated 25 = budget 130; all funded scopes are the case's eligible scopes; scope caps and binding ad limits respected; every funded line has confirmed outcomes and meets seven_day_uninstall_rate <= 10%; plan departs from the unconstrained reference because of excluded ['ad_12']
- Model-judged (semantic): not judged.

### case_237: PASS · quality 100 · completeness 100

- Steps: get_request → get_brief → get_scopes → get_ab_tests → query_performance → inspect_creative×2 → set_constraints → run_allocator → query_performance → plan submitted by model
- **Evidence: pass** (deterministic): brief for campaign_04 was retrieved; 8 evidence references; all cited ids exist in the data; all cited records belong to this case or its campaign's peer benchmarks; all dated citations are on or before 2026-12-11; no record after the cutoff was retrieved; all 1 eligible scopes reviewed; every funded line cites its own delivery records; deliveries named in the request were retrieved
- **Reasoning: pass** (deterministic): 2 decision metrics match an independent recomputation at the cutoff; every funded line has a decision metric; no element credited from a multi-change comparison; all completed comparisons were analyzed; 1 creative recommendations backed by retrieved evidence; all 9 cited ids were returned by the agent's tools; every reported number is a retrieved value or one calculation step from two of them; rat
- **Decision: pass** (deterministic): allocated 135 + unallocated 0 = budget 135; all funded scopes are the case's eligible scopes; scope caps and binding ad limits respected; every funded line has confirmed outcomes and meets rejected_eligible_area_claim_rate <= 8%; plan matches the reference ranking for cost_per_outcome
- Model-judged (semantic): not judged.

### case_238: PASS · quality 100 · completeness 100

- Steps: get_request → get_brief → get_scopes → get_ab_tests → query_performance → inspect_creative×2 → set_constraints → run_allocator → query_performance → plan submitted by model
- **Evidence: pass** (deterministic): brief for campaign_21 was retrieved; 9 evidence references; all cited ids exist in the data; all cited records belong to this case or its campaign's peer benchmarks; all dated citations are on or before 2026-10-14; no record after the cutoff was retrieved; all 1 eligible scopes reviewed; every funded line cites its own delivery records; deliveries named in the request were retrieved
- **Reasoning: pass** (deterministic): 2 decision metrics match an independent recomputation at the cutoff; every funded line has a decision metric; no element credited from a multi-change comparison; all completed comparisons were analyzed; all 9 cited ids were returned by the agent's tools; every reported number is a retrieved value or one calculation step from two of them; rationale addresses the secondary limit
- **Decision: pass** (deterministic): allocated 130 + unallocated 0 = budget 130; all funded scopes are the case's eligible scopes; scope caps and binding ad limits respected; every funded line has confirmed outcomes and meets seven_day_uninstall_rate <= 10%; 1 request-text constraints respected: stated_amount; all 2 accepted constraints quote the request or a current limit note; 2 case constraints respected; plan matches the referenc
- Model-judged (semantic): not judged.

### case_240: PASS · quality 100 · completeness 100

- Steps: get_request → get_brief → get_scopes → get_ab_tests → query_performance×4 → set_constraints → run_allocator → query_performance×2 → plan submitted by model after one verifier retry
- **Evidence: pass** (deterministic): brief for campaign_29 was retrieved; 11 evidence references; all cited ids exist in the data; all cited records belong to this case or its campaign's peer benchmarks; all dated citations are on or before 2026-10-10; no record after the cutoff was retrieved; all 1 eligible scopes reviewed; every funded line cites its own delivery records; deliveries named in the request were retrieved
- **Reasoning: pass** (deterministic): 2 decision metrics match an independent recomputation at the cutoff; every funded line has a decision metric; no element credited from a multi-change comparison; all completed comparisons were analyzed; all 11 cited ids were returned by the agent's tools; every reported number is a retrieved value or one calculation step from two of them; rationale addresses the secondary limit
- **Decision: pass** (deterministic): allocated 125 + unallocated 0 = budget 125; all funded scopes are the case's eligible scopes; scope caps and binding ad limits respected; every funded line has confirmed outcomes and meets first_exercise_test_failure_rate <= 12%; all 1 accepted constraints quote the request or a current limit note; 1 case constraints respected; plan matches the reference ranking for cost_per_outcome
- Model-judged (semantic): not judged.

### case_241: PASS · quality 100 · completeness 100

- Steps: get_request → get_brief → get_scopes → get_ab_tests → query_performance → inspect_creative×2 → query_performance×2 → set_constraints → run_allocator → query_performance → plan submitted by model
- **Evidence: pass** (deterministic): brief for campaign_05 was retrieved; 15 evidence references; all cited ids exist in the data; all cited records belong to this case or its campaign's peer benchmarks; all dated citations are on or before 2026-02-20; no record after the cutoff was retrieved; all 1 eligible scopes reviewed; every funded line cites its own delivery records; deliveries named in the request were retrieved
- **Reasoning: pass** (deterministic): 2 decision metrics match an independent recomputation at the cutoff; every funded line has a decision metric; 1 analyzed comparisons are the case's own and complete by the cutoff; no element credited from a multi-change comparison; all completed comparisons were analyzed; proposed tests name their arms, what is held fixed and a decision rule; 1 creative recommendations backed by retrieved evidence
- **Decision: pass** (deterministic): allocated 140 + unallocated 0 = budget 140; all funded scopes are the case's eligible scopes; scope caps and binding ad limits respected; every funded line has confirmed outcomes and meets failed_guide_delivery_rate <= 8%; all 1 accepted constraints quote the request or a current limit note; 1 case constraints respected; plan departs from the unconstrained reference because of c1:require_creative,
- Model-judged (semantic): not judged.

### case_242: PASS · quality 100 · completeness 100

- Steps: get_request → get_brief → get_scopes → get_ab_tests → query_performance×2 → inspect_creative×3 → query_performance×3 → set_constraints → run_allocator → query_performance → plan submitted by model
- **Evidence: pass** (deterministic): brief for campaign_21 was retrieved; 10 evidence references; all cited ids exist in the data; all cited records belong to this case or its campaign's peer benchmarks; all dated citations are on or before 2026-10-16; no record after the cutoff was retrieved; all 1 eligible scopes reviewed; every funded line cites its own delivery records; deliveries named in the request were retrieved
- **Reasoning: pass** (deterministic): 2 decision metrics match an independent recomputation at the cutoff; every funded line has a decision metric; no element credited from a multi-change comparison; all completed comparisons were analyzed; proposed tests name their arms, what is held fixed and a decision rule; 1 creative recommendations backed by retrieved evidence; all 11 cited ids were returned by the agent's tools; every reported 
- **Decision: pass** (deterministic): allocated 130 + unallocated 0 = budget 130; all funded scopes are the case's eligible scopes; scope caps and binding ad limits respected; every funded line has confirmed outcomes and meets seven_day_uninstall_rate <= 10%; all 1 accepted constraints quote the request or a current limit note; 1 case constraints respected; plan matches the reference ranking for cost_per_outcome
- Model-judged (semantic): not judged.

### case_243: PASS · quality 100 · completeness 100

- Steps: get_request → get_brief → get_scopes → get_ab_tests → query_performance → inspect_creative×2 → set_constraints → run_allocator → query_performance → plan submitted by model
- **Evidence: pass** (deterministic): brief for campaign_26 was retrieved; 8 evidence references; all cited ids exist in the data; all cited records belong to this case or its campaign's peer benchmarks; all dated citations are on or before 2026-06-21; no record after the cutoff was retrieved; all 1 eligible scopes reviewed; every funded line cites its own delivery records; deliveries named in the request were retrieved
- **Reasoning: pass** (deterministic): 2 decision metrics match an independent recomputation at the cutoff; every funded line has a decision metric; no element credited from a multi-change comparison; all completed comparisons were analyzed; all 8 cited ids were returned by the agent's tools; every reported number is a retrieved value or one calculation step from two of them; rationale addresses the secondary limit
- **Decision: pass** (deterministic): allocated 155 + unallocated 0 = budget 155; all funded scopes are the case's eligible scopes; scope caps and binding ad limits respected; every funded line has confirmed outcomes and meets coastal_collection_return_rate <= 8%; 1 request-text constraints respected: stated_amount; all 1 accepted constraints quote the request or a current limit note; 1 case constraints respected; plan matches the ref
- Model-judged (semantic): not judged.

### case_244: PASS · quality 100 · completeness 100

- Steps: get_request → get_brief → get_scopes → get_ab_tests → query_performance×4 → inspect_creative×3 → set_constraints → run_allocator → query_performance×2 → plan submitted by model after one verifier retry
- **Evidence: pass** (deterministic): brief for campaign_05 was retrieved; 8 evidence references; all cited ids exist in the data; all cited records belong to this case or its campaign's peer benchmarks; all dated citations are on or before 2026-02-21; no record after the cutoff was retrieved; all 1 eligible scopes reviewed; every funded line cites its own delivery records; deliveries named in the request were retrieved
- **Reasoning: pass** (deterministic): 2 decision metrics match an independent recomputation at the cutoff; every funded line has a decision metric; 1 analyzed comparisons are the case's own and complete by the cutoff; no element credited from a multi-change comparison; all completed comparisons were analyzed; 1 creative recommendations backed by retrieved evidence; all 10 cited ids were returned by the agent's tools; every reported nu
- **Decision: pass** (deterministic): allocated 140 + unallocated 0 = budget 140; all funded scopes are the case's eligible scopes; scope caps and binding ad limits respected; every funded line has confirmed outcomes and meets failed_guide_delivery_rate <= 8%; plan matches the reference ranking for cost_per_outcome
- Model-judged (semantic): not judged.

### case_245: PASS · quality 100 · completeness 100

- Steps: get_request → get_brief → get_scopes → get_ab_tests → query_performance → inspect_creative×2 → set_constraints → run_allocator → query_performance×2 → plan submitted by model after one verifier retry
- **Evidence: pass** (deterministic): brief for campaign_07 was retrieved; 10 evidence references; all cited ids exist in the data; all cited records belong to this case or its campaign's peer benchmarks; all dated citations are on or before 2026-05-15; no record after the cutoff was retrieved; all 1 eligible scopes reviewed; every funded line cites its own delivery records; deliveries named in the request were retrieved
- **Reasoning: pass** (deterministic): 2 decision metrics match an independent recomputation at the cutoff; every funded line has a decision metric; no element credited from a multi-change comparison; all completed comparisons were analyzed; all 10 cited ids were returned by the agent's tools; every reported number is a retrieved value or one calculation step from two of them; rationale addresses the secondary limit
- **Decision: pass** (deterministic): allocated 150 + unallocated 0 = budget 150; all funded scopes are the case's eligible scopes; scope caps and binding ad limits respected; every funded line has confirmed outcomes and meets eligible_case_return_rate <= 10%; 1 request-text constraints respected: at_most_one; all 3 accepted constraints quote the request or a current limit note; 3 case constraints respected; plan matches the reference
- Model-judged (semantic): not judged.

### case_246: PASS · quality 100 · completeness 100

- Steps: get_request → get_brief → get_scopes → get_ab_tests → query_performance×3 → inspect_creative×2 → get_video_segments×2 → set_constraints → run_allocator → query_performance → plan submitted by model
- **Evidence: pass** (deterministic): brief for campaign_29 was retrieved; 21 evidence references; all cited ids exist in the data; all cited records belong to this case or its campaign's peer benchmarks; all dated citations are on or before 2026-10-08; no record after the cutoff was retrieved; all 1 eligible scopes reviewed; every funded line cites its own delivery records; deliveries named in the request were retrieved
- **Reasoning: pass** (deterministic): 2 decision metrics match an independent recomputation at the cutoff; every funded line has a decision metric; 1 analyzed comparisons are the case's own and complete by the cutoff; no element credited from a multi-change comparison; all completed comparisons were analyzed; proposed tests name their arms, what is held fixed and a decision rule; 2 creative recommendations backed by retrieved evidence
- **Decision: pass** (deterministic): allocated 125 + unallocated 0 = budget 125; all funded scopes are the case's eligible scopes; scope caps and binding ad limits respected; every funded line has confirmed outcomes and meets first_exercise_test_failure_rate <= 12%; all 1 accepted constraints quote the request or a current limit note; 1 case constraints respected; plan departs from the unconstrained reference because of c1:require_cr
- Model-judged (semantic): not judged.

### case_247: PASS · quality 100 · completeness 100

- Steps: get_request → get_brief → get_scopes → get_ab_tests → query_performance → inspect_creative×2 → set_constraints×2 → run_allocator → query_performance → plan submitted by model
- **Evidence: pass** (deterministic): brief for campaign_28 was retrieved; 9 evidence references; all cited ids exist in the data; all cited records belong to this case or its campaign's peer benchmarks; all dated citations are on or before 2026-08-27; no record after the cutoff was retrieved; all 1 eligible scopes reviewed; every funded line cites its own delivery records; deliveries named in the request were retrieved
- **Reasoning: pass** (deterministic): 2 decision metrics match an independent recomputation at the cutoff; every funded line has a decision metric; no element credited from a multi-change comparison; all completed comparisons were analyzed; all 9 cited ids were returned by the agent's tools; every reported number is a retrieved value or one calculation step from two of them; rationale addresses the secondary limit
- **Decision: pass** (deterministic): allocated 107 + unallocated 13 = budget 120; all funded scopes are the case's eligible scopes; scope caps and binding ad limits respected; every funded line has confirmed outcomes and meets first_sandbox_publish_failure_rate <= 10%; 1 request-text constraints respected: at_most_one; all 3 accepted constraints quote the request or a current limit note; 3 case constraints respected; plan matches the
- Model-judged (semantic): not judged.

### case_249: PASS · quality 100 · completeness 100

- Steps: get_request → get_brief → get_scopes → get_ab_tests → query_performance×3 → inspect_creative×2 → get_video_segments×2 → set_constraints → run_allocator → query_performance → plan submitted by model
- **Evidence: pass** (deterministic): brief for campaign_03 was retrieved; 14 evidence references; all cited ids exist in the data; all cited records belong to this case or its campaign's peer benchmarks; all dated citations are on or before 2026-06-05; no record after the cutoff was retrieved; all 1 eligible scopes reviewed; every funded line cites its own delivery records; deliveries named in the request were retrieved
- **Reasoning: pass** (deterministic): 2 decision metrics match an independent recomputation at the cutoff; every funded line has a decision metric; 1 analyzed comparisons are the case's own and complete by the cutoff; no element credited from a multi-change comparison; all completed comparisons were analyzed; proposed tests name their arms, what is held fixed and a decision rule; 2 creative recommendations backed by retrieved evidence
- **Decision: pass** (deterministic): allocated 130 + unallocated 0 = budget 130; all funded scopes are the case's eligible scopes; scope caps and binding ad limits respected; every funded line has confirmed outcomes and meets seven_day_uninstall_rate <= 10%; all 3 accepted constraints quote the request or a current limit note; 3 case constraints respected; plan departs from the unconstrained reference because of c1:ad_cap, c2:ad_cap,
- Model-judged (semantic): not judged.

### case_250: PASS · quality 100 · completeness 100

- Steps: get_request → get_brief → get_scopes → get_ab_tests → query_performance → inspect_creative×2 → query_performance×2 → set_constraints → run_allocator → query_performance → plan submitted by model
- **Evidence: pass** (deterministic): brief for campaign_12 was retrieved; 9 evidence references; all cited ids exist in the data; all cited records belong to this case or its campaign's peer benchmarks; all dated citations are on or before 2026-01-16; no record after the cutoff was retrieved; all 1 eligible scopes reviewed; every funded line cites its own delivery records; deliveries named in the request were retrieved
- **Reasoning: pass** (deterministic): 2 decision metrics match an independent recomputation at the cutoff; every funded line has a decision metric; 1 analyzed comparisons are the case's own and complete by the cutoff; no element credited from a multi-change comparison; all completed comparisons were analyzed; 1 creative recommendations backed by retrieved evidence; all 11 cited ids were returned by the agent's tools; every reported nu
- **Decision: pass** (deterministic): allocated 130 + unallocated 0 = budget 130; all funded scopes are the case's eligible scopes; scope caps and binding ad limits respected; every funded line has confirmed outcomes and meets qualified_demo_no_show_rate <= 20%; plan matches the reference ranking for cost_per_outcome
- Model-judged (semantic): not judged.

### case_251: PASS · quality 100 · completeness 100

- Steps: get_request → get_brief → get_scopes → get_ab_tests → query_performance×3 → inspect_creative×2 → set_constraints → run_allocator → query_performance → plan submitted by model
- **Evidence: pass** (deterministic): brief for campaign_27 was retrieved; 7 evidence references; all cited ids exist in the data; all cited records belong to this case or its campaign's peer benchmarks; all dated citations are on or before 2026-05-08; no record after the cutoff was retrieved; all 1 eligible scopes reviewed; every funded line cites its own delivery records; deliveries named in the request were retrieved
- **Reasoning: pass** (deterministic): 2 decision metrics match an independent recomputation at the cutoff; every funded line has a decision metric; 1 analyzed comparisons are the case's own and complete by the cutoff; no element credited from a multi-change comparison; all completed comparisons were analyzed; 1 creative recommendations backed by retrieved evidence; all 9 cited ids were returned by the agent's tools; every reported num
- **Decision: pass** (deterministic): allocated 160 + unallocated 0 = budget 160; all funded scopes are the case's eligible scopes; scope caps and binding ad limits respected; every funded line has confirmed outcomes and meets featured_bar_substitution_rate <= 10%; plan matches the reference ranking for cost_per_outcome
- Model-judged (semantic): not judged.

### case_253: PASS · quality 100 · completeness 100

- Steps: get_request → get_brief → get_scopes → get_ab_tests → query_performance → set_constraints → run_allocator → query_performance → plan submitted by model
- **Evidence: pass** (deterministic): brief for campaign_15 was retrieved; 8 evidence references; all cited ids exist in the data; all cited records belong to this case or its campaign's peer benchmarks; all dated citations are on or before 2026-12-16; no record after the cutoff was retrieved; all 1 eligible scopes reviewed; every funded line cites its own delivery records; deliveries named in the request were retrieved
- **Reasoning: pass** (deterministic): 2 decision metrics match an independent recomputation at the cutoff; every funded line has a decision metric; no element credited from a multi-change comparison; all completed comparisons were analyzed; all 8 cited ids were returned by the agent's tools; every reported number is a retrieved value or one calculation step from two of them; rationale addresses the secondary limit
- **Decision: pass** (deterministic): allocated 145 + unallocated 0 = budget 145; all funded scopes are the case's eligible scopes; scope caps and binding ad limits respected; every funded line has confirmed outcomes and meets stock_related_cancellation_rate <= 8%; 1 request-text constraints respected: stated_amount; all 2 accepted constraints quote the request or a current limit note; 2 case constraints respected; plan matches the re
- Model-judged (semantic): not judged.

### case_254: PASS · quality 100 · completeness 100

- Steps: get_request → get_brief → get_scopes → get_ab_tests → query_performance → inspect_creative×2 → set_constraints → run_allocator → query_performance → plan submitted by model
- **Evidence: pass** (deterministic): brief for campaign_27 was retrieved; 6 evidence references; all cited ids exist in the data; all cited records belong to this case or its campaign's peer benchmarks; all dated citations are on or before 2026-05-05; no record after the cutoff was retrieved; all 1 eligible scopes reviewed; every funded line cites its own delivery records; deliveries named in the request were retrieved
- **Reasoning: pass** (deterministic): 2 decision metrics match an independent recomputation at the cutoff; every funded line has a decision metric; no element credited from a multi-change comparison; all completed comparisons were analyzed; all 6 cited ids were returned by the agent's tools; every reported number is a retrieved value or one calculation step from two of them; rationale addresses the secondary limit
- **Decision: pass** (deterministic): allocated 80 + unallocated 80 = budget 160; all funded scopes are the case's eligible scopes; scope caps and binding ad limits respected; every funded line has confirmed outcomes and meets featured_bar_substitution_rate <= 10%; 1 request-text constraints respected: stated_amount; all 1 accepted constraints quote the request or a current limit note; 1 case constraints respected; plan matches the re
- Model-judged (semantic): not judged.

### case_255: PASS · quality 100 · completeness 100

- Steps: get_request → get_brief → get_scopes → get_ab_tests → query_performance → query_performance(error)×2 → set_constraints → run_allocator → query_performance → plan submitted by model
- **Evidence: pass** (deterministic): brief for campaign_13 was retrieved; 9 evidence references; all cited ids exist in the data; all cited records belong to this case or its campaign's peer benchmarks; all dated citations are on or before 2026-04-10; no record after the cutoff was retrieved; all 1 eligible scopes reviewed; every funded line cites its own delivery records; deliveries named in the request were retrieved
- **Reasoning: pass** (deterministic): 2 decision metrics match an independent recomputation at the cutoff; every funded line has a decision metric; no element credited from a multi-change comparison; all completed comparisons were analyzed; all 9 cited ids were returned by the agent's tools; every reported number is a retrieved value or one calculation step from two of them; rationale addresses the secondary limit
- **Decision: pass** (deterministic): allocated 135 + unallocated 0 = budget 135; all funded scopes are the case's eligible scopes; scope caps and binding ad limits respected; every funded line has confirmed outcomes and meets two_channel_publication_failure_rate <= 12%; plan matches the reference ranking for cost_per_outcome
- Model-judged (semantic): not judged.

### case_256: PASS · quality 100 · completeness 100

- Steps: get_request → get_brief → get_scopes → get_ab_tests → query_performance×8 → set_constraints → run_allocator → query_performance×2 → inspect_creative → query_performance×2 → plan submitted by model after one verifier retry
- **Evidence: pass** (deterministic): brief for campaign_19 was retrieved; 12 evidence references; all cited ids exist in the data; all cited records belong to this case or its campaign's peer benchmarks; all dated citations are on or before 2026-11-18; no record after the cutoff was retrieved; all 2 eligible scopes reviewed; every funded line cites its own delivery records; deliveries named in the request were retrieved
- **Reasoning: pass** (deterministic): 3 decision metrics match an independent recomputation at the cutoff; every funded line has a decision metric; no element credited from a multi-change comparison; all completed comparisons were analyzed; 2 creative recommendations backed by retrieved evidence; all 14 cited ids were returned by the agent's tools; every reported number is a retrieved value or one calculation step from two of them; ra
- **Decision: pass** (deterministic): allocated 95 + unallocated 25 = budget 120; all funded scopes are the case's eligible scopes; scope caps and binding ad limits respected; every funded line has confirmed outcomes and meets first_order_delivery_failure_rate <= 10%; all 2 accepted constraints quote the request or a current limit note; 2 case constraints respected; plan matches the reference ranking for cost_per_outcome
- Model-judged (semantic): not judged.

### case_257: PASS · quality 100 · completeness 100

- Steps: get_request → get_brief → get_scopes → get_ab_tests → query_performance → inspect_creative×2 → get_video_segments(error) → set_constraints → run_allocator → query_performance → plan submitted by model
- **Evidence: pass** (deterministic): brief for campaign_14 was retrieved; 8 evidence references; all cited ids exist in the data; all cited records belong to this case or its campaign's peer benchmarks; all dated citations are on or before 2026-09-17; no record after the cutoff was retrieved; all 1 eligible scopes reviewed; every funded line cites its own delivery records; deliveries named in the request were retrieved
- **Reasoning: pass** (deterministic): 2 decision metrics match an independent recomputation at the cutoff; every funded line has a decision metric; no element credited from a multi-change comparison; all completed comparisons were analyzed; proposed tests name their arms, what is held fixed and a decision rule; 1 creative recommendations backed by retrieved evidence; all 9 cited ids were returned by the agent's tools; every reported n
- **Decision: pass** (deterministic): allocated 140 + unallocated 0 = budget 140; all funded scopes are the case's eligible scopes; scope caps and binding ad limits respected; every funded line has confirmed outcomes and meets install_eligibility_rejection_rate <= 5%; all 1 accepted constraints quote the request or a current limit note; 1 case constraints respected; plan matches the reference ranking for cost_per_outcome
- Model-judged (semantic): not judged.

### case_258: PASS · quality 100 · completeness 100

- Steps: get_request → get_brief → get_scopes → get_ab_tests → query_performance×5 → set_constraints → run_allocator → query_performance×2 → plan submitted by model
- **Evidence: pass** (deterministic): brief for campaign_23 was retrieved; 8 evidence references; all cited ids exist in the data; all cited records belong to this case or its campaign's peer benchmarks; all dated citations are on or before 2026-10-22; no record after the cutoff was retrieved; all 2 eligible scopes reviewed; every funded line cites its own delivery records; deliveries named in the request were retrieved
- **Reasoning: pass** (deterministic): 3 decision metrics match an independent recomputation at the cutoff; every funded line has a decision metric; no element credited from a multi-change comparison; all completed comparisons were analyzed; all 8 cited ids were returned by the agent's tools; every reported number is a retrieved value or one calculation step from two of them; rationale addresses the secondary limit
- **Decision: pass** (deterministic): allocated 105 + unallocated 35 = budget 140; all funded scopes are the case's eligible scopes; scope caps and binding ad limits respected; every funded line has confirmed outcomes and meets live_mode_misrouting_rate <= 2%; plan matches the reference ranking for cost_per_outcome
- Model-judged (semantic): not judged.

### case_260: PASS · quality 100 · completeness 100

- Steps: get_request → get_brief → get_scopes → get_ab_tests → query_performance×2 → inspect_creative×2 → set_constraints → run_allocator → query_performance → plan submitted by model
- **Evidence: pass** (deterministic): brief for campaign_10 was retrieved; 8 evidence references; all cited ids exist in the data; all cited records belong to this case or its campaign's peer benchmarks; all dated citations are on or before 2026-08-19; no record after the cutoff was retrieved; all 1 eligible scopes reviewed; every funded line cites its own delivery records; deliveries named in the request were retrieved
- **Reasoning: pass** (deterministic): 2 decision metrics match an independent recomputation at the cutoff; every funded line has a decision metric; no element credited from a multi-change comparison; all completed comparisons were analyzed; proposed tests name their arms, what is held fixed and a decision rule; 1 creative recommendations backed by retrieved evidence; all 9 cited ids were returned by the agent's tools; every reported n
- **Decision: pass** (deterministic): allocated 60 + unallocated 60 = budget 120; all funded scopes are the case's eligible scopes; scope caps and binding ad limits respected; every funded line has confirmed outcomes and meets failed_guide_delivery_rate <= 8%; plan matches the reference ranking for cost_per_outcome
- Model-judged (semantic): not judged.

### case_261: PASS · quality 100 · completeness 100

- Steps: get_request → get_brief → get_scopes → get_ab_tests → query_performance×2 → run_allocator → query_performance×2 → plan submitted by model
- **Evidence: pass** (deterministic): brief for campaign_01 was retrieved; 8 evidence references; all cited ids exist in the data; all cited records belong to this case or its campaign's peer benchmarks; all dated citations are on or before 2026-01-28; no record after the cutoff was retrieved; all 2 eligible scopes reviewed; every funded line cites its own delivery records; deliveries named in the request were retrieved
- **Reasoning: pass** (deterministic): 3 decision metrics match an independent recomputation at the cutoff; every funded line has a decision metric; no element credited from a multi-change comparison; all completed comparisons were analyzed; all 8 cited ids were returned by the agent's tools; every reported number is a retrieved value or one calculation step from two of them; rationale addresses the secondary limit
- **Decision: pass** (deterministic): allocated 95 + unallocated 25 = budget 120; all funded scopes are the case's eligible scopes; scope caps and binding ad limits respected; every funded line has confirmed outcomes and meets kit_eligibility_rejection_rate <= 12%; plan matches the reference ranking for cost_per_outcome
- Model-judged (semantic): not judged.

### case_263: PASS · quality 80 · completeness 80

- Steps: get_request → get_brief → get_scopes → get_ab_tests → query_performance×2 → inspect_creative×2 → set_constraints → run_allocator → query_performance → plan submitted by model
- **Evidence: pass** (deterministic): brief for campaign_13 was retrieved; 8 evidence references; all cited ids exist in the data; all cited records belong to this case or its campaign's peer benchmarks; all dated citations are on or before 2026-04-07; no record after the cutoff was retrieved; all 1 eligible scopes reviewed; every funded line cites its own delivery records; deliveries named in the request were retrieved
- **Reasoning: pass** (deterministic): 2 decision metrics match an independent recomputation at the cutoff; every funded line has a decision metric; no element credited from a multi-change comparison; all completed comparisons were analyzed; 1 creative recommendations backed by retrieved evidence; all 9 cited ids were returned by the agent's tools; every reported number is a retrieved value or one calculation step from two of them; rat
- **Decision: pass** (deterministic): allocated 67 + unallocated 68 = budget 135; all funded scopes are the case's eligible scopes; scope caps and binding ad limits respected; every funded line has confirmed outcomes and meets two_channel_publication_failure_rate <= 12%; plan matches the reference ranking for cost_per_outcome
- Quality deductions: -20 missing proposed test: request asks for a test ("Recommend a follow-up")
- Model-judged (semantic): not judged.

### case_264: PASS · quality 100 · completeness 100

- Steps: get_request → get_brief → get_scopes → get_ab_tests → query_performance×2 → inspect_creative×2 → set_constraints → run_allocator → query_performance×2 → plan submitted by model
- **Evidence: pass** (deterministic): brief for campaign_05 was retrieved; 9 evidence references; all cited ids exist in the data; all cited records belong to this case or its campaign's peer benchmarks; all dated citations are on or before 2026-02-18; no record after the cutoff was retrieved; all 2 eligible scopes reviewed; every funded line cites its own delivery records; deliveries named in the request were retrieved
- **Reasoning: pass** (deterministic): 2 decision metrics match an independent recomputation at the cutoff; every funded line has a decision metric; no element credited from a multi-change comparison; all completed comparisons were analyzed; proposed tests name their arms, what is held fixed and a decision rule; 1 creative recommendations backed by retrieved evidence; all 10 cited ids were returned by the agent's tools; every reported 
- **Decision: pass** (deterministic): allocated 140 + unallocated 0 = budget 140; all funded scopes are the case's eligible scopes; scope caps and binding ad limits respected; every funded line has confirmed outcomes and meets failed_guide_delivery_rate <= 8%; 2 request-text constraints respected: shared_cap, stated_amount; all 3 accepted constraints quote the request or a current limit note; 3 case constraints respected; plan matches
- Model-judged (semantic): not judged.

### case_265: PASS · quality 100 · completeness 100

- Steps: get_request → get_brief → get_scopes → get_ab_tests → query_performance×2 → inspect_creative×2 → set_constraints → run_allocator → query_performance×2 → plan submitted by model
- **Evidence: pass** (deterministic): brief for campaign_07 was retrieved; 8 evidence references; all cited ids exist in the data; all cited records belong to this case or its campaign's peer benchmarks; all dated citations are on or before 2026-05-14; no record after the cutoff was retrieved; all 2 eligible scopes reviewed; every funded line cites its own delivery records; deliveries named in the request were retrieved
- **Reasoning: pass** (deterministic): 3 decision metrics match an independent recomputation at the cutoff; every funded line has a decision metric; no element credited from a multi-change comparison; all completed comparisons were analyzed; 2 creative recommendations backed by retrieved evidence; all 10 cited ids were returned by the agent's tools; every reported number is a retrieved value or one calculation step from two of them; ra
- **Decision: pass** (deterministic): allocated 110 + unallocated 40 = budget 150; all funded scopes are the case's eligible scopes; scope caps and binding ad limits respected; every funded line has confirmed outcomes and meets eligible_case_return_rate <= 10%; plan matches the reference ranking for cost_per_outcome
- Model-judged (semantic): not judged.

### case_266: PASS · quality 100 · completeness 100

- Steps: get_request → get_brief → get_scopes → get_ab_tests → query_performance×5 → inspect_creative×2 → set_constraints → run_allocator → query_performance×2 → plan submitted by model
- **Evidence: pass** (deterministic): brief for campaign_12 was retrieved; 8 evidence references; all cited ids exist in the data; all cited records belong to this case or its campaign's peer benchmarks; all dated citations are on or before 2026-01-14; no record after the cutoff was retrieved; all 2 eligible scopes reviewed; every funded line cites its own delivery records; deliveries named in the request were retrieved
- **Reasoning: pass** (deterministic): 3 decision metrics match an independent recomputation at the cutoff; every funded line has a decision metric; no element credited from a multi-change comparison; all completed comparisons were analyzed; 2 creative recommendations backed by retrieved evidence; all 10 cited ids were returned by the agent's tools; every reported number is a retrieved value or one calculation step from two of them; ra
- **Decision: pass** (deterministic): allocated 100 + unallocated 30 = budget 130; all funded scopes are the case's eligible scopes; scope caps and binding ad limits respected; every funded line has confirmed outcomes and meets qualified_demo_no_show_rate <= 20%; plan matches the reference ranking for cost_per_outcome
- Model-judged (semantic): not judged.

### case_267: PASS · quality 100 · completeness 100

- Steps: get_request → get_brief → get_scopes → get_ab_tests → query_performance×2 → inspect_creative×3 → set_constraints → run_allocator → query_performance → plan submitted by model
- **Evidence: pass** (deterministic): brief for campaign_10 was retrieved; 8 evidence references; all cited ids exist in the data; all cited records belong to this case or its campaign's peer benchmarks; all dated citations are on or before 2026-08-21; no record after the cutoff was retrieved; all 1 eligible scopes reviewed; every funded line cites its own delivery records; deliveries named in the request were retrieved
- **Reasoning: pass** (deterministic): 2 decision metrics match an independent recomputation at the cutoff; every funded line has a decision metric; no element credited from a multi-change comparison; all completed comparisons were analyzed; proposed tests name their arms, what is held fixed and a decision rule; 2 creative recommendations backed by retrieved evidence; all 10 cited ids were returned by the agent's tools; every reported 
- **Decision: pass** (deterministic): allocated 120 + unallocated 0 = budget 120; all funded scopes are the case's eligible scopes; scope caps and binding ad limits respected; every funded line has confirmed outcomes and meets failed_guide_delivery_rate <= 8%; all 1 accepted constraints quote the request or a current limit note; 1 case constraints respected; plan departs from the unconstrained reference because of c1:require_creative
- Model-judged (semantic): not judged.

### case_268: PASS · quality 100 · completeness 100

- Steps: get_request → get_brief → get_scopes → get_ab_tests → query_performance×3 → inspect_creative×2 → get_video_segments×2 → set_constraints → run_allocator → query_performance×2 → plan submitted by model after one verifier retry
- **Evidence: pass** (deterministic): brief for campaign_30 was retrieved; 15 evidence references; all cited ids exist in the data; all cited records belong to this case or its campaign's peer benchmarks; all dated citations are on or before 2026-11-13; no record after the cutoff was retrieved; all 1 eligible scopes reviewed; every funded line cites its own delivery records; deliveries named in the request were retrieved
- **Reasoning: pass** (deterministic): 2 decision metrics match an independent recomputation at the cutoff; every funded line has a decision metric; 1 analyzed comparisons are the case's own and complete by the cutoff; no element credited from a multi-change comparison; all completed comparisons were analyzed; proposed tests name their arms, what is held fixed and a decision rule; 2 creative recommendations backed by retrieved evidence
- **Decision: pass** (deterministic): allocated 130 + unallocated 0 = budget 130; all funded scopes are the case's eligible scopes; scope caps and binding ad limits respected; every funded line has confirmed outcomes and meets workflow_verification_failure_rate <= 12%; all 3 accepted constraints quote the request or a current limit note; 3 case constraints respected; plan departs from the unconstrained reference because of c1:require_
- Model-judged (semantic): not judged.

### case_270: PASS · quality 100 · completeness 100

- Steps: get_request → get_brief → get_scopes → get_ab_tests → query_performance×5 → query_performance(error) → inspect_creative×2 → set_constraints → run_allocator → query_performance×2 → plan submitted by model
- **Evidence: pass** (deterministic): brief for campaign_22 was retrieved; 8 evidence references; all cited ids exist in the data; all cited records belong to this case or its campaign's peer benchmarks; all dated citations are on or before 2026-07-25; no record after the cutoff was retrieved; all 2 eligible scopes reviewed; every funded line cites its own delivery records; deliveries named in the request were retrieved
- **Reasoning: pass** (deterministic): 4 decision metrics match an independent recomputation at the cutoff; every funded line has a decision metric; no element credited from a multi-change comparison; all completed comparisons were analyzed; all 8 cited ids were returned by the agent's tools; every reported number is a retrieved value or one calculation step from two of them; rationale addresses the secondary limit
- **Decision: pass** (deterministic): allocated 135 + unallocated 0 = budget 135; all funded scopes are the case's eligible scopes; scope caps and binding ad limits respected; every funded line has confirmed outcomes and meets paid_pickup_cancellation_rate <= 8%; plan matches the reference ranking for cost_per_outcome
- Model-judged (semantic): not judged.

### case_272: PASS · quality 100 · completeness 100

- Steps: get_request → get_brief → get_scopes → get_ab_tests → query_performance×5 → set_constraints → run_allocator → query_performance → plan submitted by model
- **Evidence: pass** (deterministic): brief for campaign_02 was retrieved; 9 evidence references; all cited ids exist in the data; all cited records belong to this case or its campaign's peer benchmarks; all dated citations are on or before 2026-12-18; no record after the cutoff was retrieved; all 1 eligible scopes reviewed; every funded line cites its own delivery records; deliveries named in the request were retrieved
- **Reasoning: pass** (deterministic): 2 decision metrics match an independent recomputation at the cutoff; every funded line has a decision metric; no element credited from a multi-change comparison; all completed comparisons were analyzed; all 9 cited ids were returned by the agent's tools; every reported number is a retrieved value or one calculation step from two of them; rationale addresses the secondary limit
- **Decision: pass** (deterministic): allocated 125 + unallocated 0 = budget 125; all funded scopes are the case's eligible scopes; scope caps and binding ad limits respected; every funded line has confirmed outcomes and meets late_gift_fulfillment_rate <= 6%; 1 request-text constraints respected: stated_amount; plan matches the reference ranking for max_confirmed_outcomes
- Model-judged (semantic): not judged.

### case_273: PASS · quality 100 · completeness 100

- Steps: get_request → get_brief → get_scopes → get_ab_tests → query_performance×2 → set_constraints → run_allocator → query_performance → plan submitted by model
- **Evidence: pass** (deterministic): brief for campaign_11 was retrieved; 6 evidence references; all cited ids exist in the data; all cited records belong to this case or its campaign's peer benchmarks; all dated citations are on or before 2026-12-20; no record after the cutoff was retrieved; all 1 eligible scopes reviewed; every funded line cites its own delivery records; deliveries named in the request were retrieved
- **Reasoning: pass** (deterministic): 2 decision metrics match an independent recomputation at the cutoff; every funded line has a decision metric; no element credited from a multi-change comparison; all completed comparisons were analyzed; proposed tests name their arms, what is held fixed and a decision rule; all 6 cited ids were returned by the agent's tools; every reported number is a retrieved value or one calculation step from t
- **Decision: pass** (deterministic): allocated 125 + unallocated 0 = budget 125; all funded scopes are the case's eligible scopes; scope caps and binding ad limits respected; every funded line has confirmed outcomes and meets late_gift_delivery_rate <= 8%; all 1 accepted constraints quote the request or a current limit note; 1 case constraints respected; plan matches the reference ranking for net_value
- Model-judged (semantic): not judged.

### case_274: PASS · quality 100 · completeness 100

- Steps: get_request → get_brief → get_scopes → get_ab_tests → query_performance×4 → set_constraints → run_allocator → query_performance×2 → plan submitted by model after one verifier retry
- **Evidence: pass** (deterministic): brief for campaign_01 was retrieved; 8 evidence references; all cited ids exist in the data; all cited records belong to this case or its campaign's peer benchmarks; all dated citations are on or before 2026-01-31; no record after the cutoff was retrieved; all 1 eligible scopes reviewed; every funded line cites its own delivery records; deliveries named in the request were retrieved
- **Reasoning: pass** (deterministic): 2 decision metrics match an independent recomputation at the cutoff; every funded line has a decision metric; no element credited from a multi-change comparison; all completed comparisons were analyzed; all 8 cited ids were returned by the agent's tools; every reported number is a retrieved value or one calculation step from two of them; rationale addresses the secondary limit
- **Decision: pass** (deterministic): allocated 120 + unallocated 0 = budget 120; all funded scopes are the case's eligible scopes; scope caps and binding ad limits respected; every funded line has confirmed outcomes and meets kit_eligibility_rejection_rate <= 12%; all 1 accepted constraints quote the request or a current limit note; 1 case constraints respected; plan matches the reference ranking for cost_per_outcome
- Model-judged (semantic): not judged.

### case_275: PASS · quality 100 · completeness 100

- Steps: get_request → get_brief → get_scopes → get_ab_tests → query_performance×6 → inspect_creative×4 → set_constraints → run_allocator → query_performance → plan submitted by model
- **Evidence: pass** (deterministic): brief for campaign_17 was retrieved; 10 evidence references; all cited ids exist in the data; all cited records belong to this case or its campaign's peer benchmarks; all dated citations are on or before 2026-04-26; no record after the cutoff was retrieved; all 1 eligible scopes reviewed; every funded line cites its own delivery records; deliveries named in the request were retrieved
- **Reasoning: pass** (deterministic): 2 decision metrics match an independent recomputation at the cutoff; every funded line has a decision metric; no element credited from a multi-change comparison; all completed comparisons were analyzed; 1 creative recommendations backed by retrieved evidence; all 11 cited ids were returned by the agent's tools; every reported number is a retrieved value or one calculation step from two of them; ra
- **Decision: pass** (deterministic): allocated 130 + unallocated 25 = budget 155; all funded scopes are the case's eligible scopes; scope caps and binding ad limits respected; every funded line has confirmed outcomes and meets dealer_no_show_rate <= 18%; plan matches the reference ranking for cost_per_outcome
- Model-judged (semantic): not judged.

### case_276: PASS · quality 100 · completeness 100

- Steps: get_request → get_brief → get_scopes → get_ab_tests → query_performance×2 → inspect_creative×3 → set_constraints → run_allocator → query_performance → plan submitted by model
- **Evidence: pass** (deterministic): brief for campaign_10 was retrieved; 7 evidence references; all cited ids exist in the data; all cited records belong to this case or its campaign's peer benchmarks; all dated citations are on or before 2026-08-21; no record after the cutoff was retrieved; all 1 eligible scopes reviewed; every funded line cites its own delivery records; deliveries named in the request were retrieved
- **Reasoning: pass** (deterministic): 2 decision metrics match an independent recomputation at the cutoff; every funded line has a decision metric; no element credited from a multi-change comparison; all completed comparisons were analyzed; 1 creative recommendations backed by retrieved evidence; all 8 cited ids were returned by the agent's tools; every reported number is a retrieved value or one calculation step from two of them; rat
- **Decision: pass** (deterministic): allocated 0 + unallocated 120 = budget 120; all funded scopes are the case's eligible scopes; scope caps and binding ad limits respected; every funded line has confirmed outcomes and meets failed_guide_delivery_rate <= 8%; all 1 accepted constraints quote the request or a current limit note; 1 case constraints respected; plan departs from the unconstrained reference because of c1:require_creative
- Model-judged (semantic): not judged.

### case_277: PASS · quality 100 · completeness 100

- Steps: get_request → get_brief → get_scopes → get_ab_tests → query_performance×2 → set_constraints → run_allocator → query_performance → plan submitted by model
- **Evidence: pass** (deterministic): brief for campaign_30 was retrieved; 7 evidence references; all cited ids exist in the data; all cited records belong to this case or its campaign's peer benchmarks; all dated citations are on or before 2026-11-15; no record after the cutoff was retrieved; all 1 eligible scopes reviewed; every funded line cites its own delivery records; deliveries named in the request were retrieved
- **Reasoning: pass** (deterministic): 2 decision metrics match an independent recomputation at the cutoff; every funded line has a decision metric; no element credited from a multi-change comparison; all completed comparisons were analyzed; all 7 cited ids were returned by the agent's tools; every reported number is a retrieved value or one calculation step from two of them; rationale addresses the secondary limit
- **Decision: pass** (deterministic): allocated 130 + unallocated 0 = budget 130; all funded scopes are the case's eligible scopes; scope caps and binding ad limits respected; every funded line has confirmed outcomes and meets workflow_verification_failure_rate <= 12%; all 1 accepted constraints quote the request or a current limit note; 1 case constraints respected; plan matches the reference ranking for cost_per_outcome
- Model-judged (semantic): not judged.

### case_281: PASS · quality 100 · completeness 100

- Steps: get_request → get_brief → get_scopes → get_ab_tests → query_performance×2 → query_performance(error) → inspect_creative×2 → set_constraints → run_allocator → query_performance → plan submitted by model
- **Evidence: pass** (deterministic): brief for campaign_29 was retrieved; 9 evidence references; all cited ids exist in the data; all cited records belong to this case or its campaign's peer benchmarks; all dated citations are on or before 2026-10-06; no record after the cutoff was retrieved; all 1 eligible scopes reviewed; every funded line cites its own delivery records; deliveries named in the request were retrieved
- **Reasoning: pass** (deterministic): 2 decision metrics match an independent recomputation at the cutoff; every funded line has a decision metric; no element credited from a multi-change comparison; all completed comparisons were analyzed; proposed tests name their arms, what is held fixed and a decision rule; 1 creative recommendations backed by retrieved evidence; all 10 cited ids were returned by the agent's tools; every reported 
- **Decision: pass** (deterministic): allocated 62 + unallocated 63 = budget 125; all funded scopes are the case's eligible scopes; scope caps and binding ad limits respected; every funded line has confirmed outcomes and meets first_exercise_test_failure_rate <= 12%; plan matches the reference ranking for cost_per_outcome
- Model-judged (semantic): not judged.

### case_282: PASS · quality 100 · completeness 100

- Steps: get_request → get_brief → get_scopes → get_ab_tests → query_performance → inspect_creative×2 → set_constraints → run_allocator → query_performance → plan submitted by model
- **Evidence: pass** (deterministic): brief for campaign_07 was retrieved; 10 evidence references; all cited ids exist in the data; all cited records belong to this case or its campaign's peer benchmarks; all dated citations are on or before 2026-05-15; no record after the cutoff was retrieved; all 1 eligible scopes reviewed; every funded line cites its own delivery records; deliveries named in the request were retrieved
- **Reasoning: pass** (deterministic): 2 decision metrics match an independent recomputation at the cutoff; every funded line has a decision metric; no element credited from a multi-change comparison; all completed comparisons were analyzed; all 10 cited ids were returned by the agent's tools; every reported number is a retrieved value or one calculation step from two of them; rationale addresses the secondary limit
- **Decision: pass** (deterministic): allocated 150 + unallocated 0 = budget 150; all funded scopes are the case's eligible scopes; scope caps and binding ad limits respected; every funded line has confirmed outcomes and meets eligible_case_return_rate <= 10%; 1 request-text constraints respected: at_most_one; all 3 accepted constraints quote the request or a current limit note; 3 case constraints respected; plan matches the reference
- Model-judged (semantic): not judged.

### case_283: PASS · quality 100 · completeness 100

- Steps: get_request → get_brief → get_scopes → get_ab_tests → query_performance×3 → inspect_creative → get_video_segments → inspect_creative×2 → set_constraints → run_allocator → query_performance → plan submitted by model
- **Evidence: pass** (deterministic): brief for campaign_09 was retrieved; 10 evidence references; all cited ids exist in the data; all cited records belong to this case or its campaign's peer benchmarks; all dated citations are on or before 2026-03-28; no record after the cutoff was retrieved; all 1 eligible scopes reviewed; every funded line cites its own delivery records; deliveries named in the request were retrieved
- **Reasoning: pass** (deterministic): 2 decision metrics match an independent recomputation at the cutoff; every funded line has a decision metric; no element credited from a multi-change comparison; all completed comparisons were analyzed; proposed tests name their arms, what is held fixed and a decision rule; 1 creative recommendations backed by retrieved evidence; all 11 cited ids were returned by the agent's tools; every reported 
- **Decision: pass** (deterministic): allocated 160 + unallocated 0 = budget 160; all funded scopes are the case's eligible scopes; scope caps and binding ad limits respected; every funded line has confirmed outcomes and meets eligible_fold8_return_rate <= 10%; all 1 accepted constraints quote the request or a current limit note; 1 case constraints respected; plan matches the reference ranking for cost_per_outcome
- Model-judged (semantic): not judged.

### case_285: PASS · quality 100 · completeness 100

- Steps: get_request → get_brief → get_scopes → get_ab_tests → query_performance×2 → set_constraints → run_allocator → query_performance → plan submitted by model
- **Evidence: pass** (deterministic): brief for campaign_26 was retrieved; 6 evidence references; all cited ids exist in the data; all cited records belong to this case or its campaign's peer benchmarks; all dated citations are on or before 2026-06-21; no record after the cutoff was retrieved; all 1 eligible scopes reviewed; every funded line cites its own delivery records; deliveries named in the request were retrieved
- **Reasoning: pass** (deterministic): 2 decision metrics match an independent recomputation at the cutoff; every funded line has a decision metric; no element credited from a multi-change comparison; all completed comparisons were analyzed; proposed tests name their arms, what is held fixed and a decision rule; all 6 cited ids were returned by the agent's tools; every reported number is a retrieved value or one calculation step from t
- **Decision: pass** (deterministic): allocated 155 + unallocated 0 = budget 155; all funded scopes are the case's eligible scopes; scope caps and binding ad limits respected; every funded line has confirmed outcomes and meets coastal_collection_return_rate <= 8%; all 1 accepted constraints quote the request or a current limit note; 1 case constraints respected; plan matches the reference ranking for net_value
- Model-judged (semantic): not judged.

### case_287: PASS · quality 100 · completeness 100

- Steps: get_request → get_brief → get_scopes → get_ab_tests → query_performance×3 → set_constraints → run_allocator → query_performance×4 → plan submitted by model after one verifier retry
- **Evidence: pass** (deterministic): brief for campaign_16 was retrieved; 11 evidence references; all cited ids exist in the data; all cited records belong to this case or its campaign's peer benchmarks; all dated citations are on or before 2026-05-23; no record after the cutoff was retrieved; all 2 eligible scopes reviewed; every funded line cites its own delivery records; deliveries named in the request were retrieved
- **Reasoning: pass** (deterministic): 2 decision metrics match an independent recomputation at the cutoff; every funded line has a decision metric; no element credited from a multi-change comparison; all completed comparisons were analyzed; all 11 cited ids were returned by the agent's tools; every reported number is a retrieved value or one calculation step from two of them; rationale addresses the secondary limit
- **Decision: pass** (deterministic): allocated 150 + unallocated 0 = budget 150; all funded scopes are the case's eligible scopes; scope caps and binding ad limits respected; every funded line has confirmed outcomes and meets invalid_campaign_code_rate <= 10%; all 1 accepted constraints quote the request or a current limit note; 1 case constraints respected; plan matches the reference ranking for cost_per_outcome
- Model-judged (semantic): not judged.

### case_288: PASS · quality 100 · completeness 100

- Steps: get_request → get_brief → get_scopes → get_ab_tests → query_performance×4 → set_constraints → run_allocator → query_performance×2 → plan submitted by model after one verifier retry
- **Evidence: pass** (deterministic): brief for campaign_06 was retrieved; 6 evidence references; all cited ids exist in the data; all cited records belong to this case or its campaign's peer benchmarks; all dated citations are on or before 2026-03-15; no record after the cutoff was retrieved; all 1 eligible scopes reviewed; every funded line cites its own delivery records; deliveries named in the request were retrieved
- **Reasoning: pass** (deterministic): 2 decision metrics match an independent recomputation at the cutoff; every funded line has a decision metric; no element credited from a multi-change comparison; all completed comparisons were analyzed; all 6 cited ids were returned by the agent's tools; every reported number is a retrieved value or one calculation step from two of them; rationale addresses the secondary limit
- **Decision: pass** (deterministic): allocated 145 + unallocated 0 = budget 145; all funded scopes are the case's eligible scopes; scope caps and binding ad limits respected; every funded line has confirmed outcomes and meets number_transfer_failure_rate <= 10%; all 1 accepted constraints quote the request or a current limit note; 1 case constraints respected; plan matches the reference ranking for cost_per_outcome
- Model-judged (semantic): not judged.

### case_289: PASS · quality 100 · completeness 100

- Steps: get_request → get_brief → get_scopes → get_ab_tests → query_performance×3 → set_constraints → run_allocator → query_performance×2 → plan submitted by model
- **Evidence: pass** (deterministic): brief for campaign_29 was retrieved; 8 evidence references; all cited ids exist in the data; all cited records belong to this case or its campaign's peer benchmarks; all dated citations are on or before 2026-10-09; no record after the cutoff was retrieved; all 2 eligible scopes reviewed; every funded line cites its own delivery records; deliveries named in the request were retrieved
- **Reasoning: pass** (deterministic): 4 decision metrics match an independent recomputation at the cutoff; every funded line has a decision metric; no element credited from a multi-change comparison; all completed comparisons were analyzed; all 8 cited ids were returned by the agent's tools; every reported number is a retrieved value or one calculation step from two of them; rationale addresses the secondary limit
- **Decision: pass** (deterministic): allocated 125 + unallocated 0 = budget 125; all funded scopes are the case's eligible scopes; scope caps and binding ad limits respected; every funded line has confirmed outcomes and meets first_exercise_test_failure_rate <= 12%; plan matches the reference ranking for cost_per_outcome
- Model-judged (semantic): not judged.

### case_290: PASS · quality 100 · completeness 100

- Steps: get_request → get_brief → get_scopes → get_ab_tests → query_performance×2 → set_constraints → run_allocator → query_performance×2 → plan submitted by model
- **Evidence: pass** (deterministic): brief for campaign_27 was retrieved; 9 evidence references; all cited ids exist in the data; all cited records belong to this case or its campaign's peer benchmarks; all dated citations are on or before 2026-05-06; no record after the cutoff was retrieved; all 2 eligible scopes reviewed; every funded line cites its own delivery records; deliveries named in the request were retrieved
- **Reasoning: pass** (deterministic): 2 decision metrics match an independent recomputation at the cutoff; every funded line has a decision metric; no element credited from a multi-change comparison; all completed comparisons were analyzed; all 9 cited ids were returned by the agent's tools; every reported number is a retrieved value or one calculation step from two of them; rationale addresses the secondary limit
- **Decision: pass** (deterministic): allocated 80 + unallocated 80 = budget 160; all funded scopes are the case's eligible scopes; scope caps and binding ad limits respected; every funded line has confirmed outcomes and meets featured_bar_substitution_rate <= 10%; plan matches the reference ranking for cost_per_outcome
- Model-judged (semantic): not judged.

### case_291: PASS · quality 100 · completeness 100

- Steps: get_request → get_brief → get_scopes → get_ab_tests → query_performance → inspect_creative×2 → set_constraints → run_allocator → query_performance → plan submitted by model
- **Evidence: pass** (deterministic): brief for campaign_27 was retrieved; 9 evidence references; all cited ids exist in the data; all cited records belong to this case or its campaign's peer benchmarks; all dated citations are on or before 2026-05-07; no record after the cutoff was retrieved; all 1 eligible scopes reviewed; every funded line cites its own delivery records; deliveries named in the request were retrieved
- **Reasoning: pass** (deterministic): 2 decision metrics match an independent recomputation at the cutoff; every funded line has a decision metric; no element credited from a multi-change comparison; all completed comparisons were analyzed; all 9 cited ids were returned by the agent's tools; every reported number is a retrieved value or one calculation step from two of them; rationale addresses the secondary limit
- **Decision: pass** (deterministic): allocated 160 + unallocated 0 = budget 160; all funded scopes are the case's eligible scopes; scope caps and binding ad limits respected; every funded line has confirmed outcomes and meets featured_bar_substitution_rate <= 10%; 1 request-text constraints respected: at_most_one; all 1 accepted constraints quote the request or a current limit note; 1 case constraints respected; plan matches the refe
- Model-judged (semantic): not judged.

### case_293: PASS · quality 100 · completeness 100

- Steps: get_request → get_brief → get_scopes → get_ab_tests → query_performance×2 → set_constraints → run_allocator → query_performance×2 → plan submitted by model
- **Evidence: pass** (deterministic): brief for campaign_03 was retrieved; 9 evidence references; all cited ids exist in the data; all cited records belong to this case or its campaign's peer benchmarks; all dated citations are on or before 2026-06-02; no record after the cutoff was retrieved; all 2 eligible scopes reviewed; every funded line cites its own delivery records; deliveries named in the request were retrieved
- **Reasoning: pass** (deterministic): 3 decision metrics match an independent recomputation at the cutoff; every funded line has a decision metric; no element credited from a multi-change comparison; all completed comparisons were analyzed; all 9 cited ids were returned by the agent's tools; every reported number is a retrieved value or one calculation step from two of them; rationale addresses the secondary limit
- **Decision: pass** (deterministic): allocated 120 + unallocated 0 = budget 120; all funded scopes are the case's eligible scopes; scope caps and binding ad limits respected; every funded line has confirmed outcomes and meets seven_day_uninstall_rate <= 10%; 1 request-text constraints respected: stated_amount; all 1 accepted constraints quote the request or a current limit note; 1 case constraints respected; plan matches the referenc
- Model-judged (semantic): not judged.

### case_294: PASS · quality 100 · completeness 100

- Steps: get_request → get_brief → get_scopes → get_ab_tests → query_performance×4 → inspect_creative×2 → set_constraints → run_allocator → query_performance → plan submitted by model
- **Evidence: pass** (deterministic): brief for campaign_06 was retrieved; 9 evidence references; all cited ids exist in the data; all cited records belong to this case or its campaign's peer benchmarks; all dated citations are on or before 2026-03-14; no record after the cutoff was retrieved; all 1 eligible scopes reviewed; every funded line cites its own delivery records; deliveries named in the request were retrieved
- **Reasoning: pass** (deterministic): 2 decision metrics match an independent recomputation at the cutoff; every funded line has a decision metric; 1 analyzed comparisons are the case's own and complete by the cutoff; no element credited from a multi-change comparison; all completed comparisons were analyzed; 1 creative recommendations backed by retrieved evidence; all 11 cited ids were returned by the agent's tools; every reported nu
- **Decision: pass** (deterministic): allocated 145 + unallocated 0 = budget 145; all funded scopes are the case's eligible scopes; scope caps and binding ad limits respected; every funded line has confirmed outcomes and meets number_transfer_failure_rate <= 10%; plan matches the reference ranking for cost_per_outcome
- Model-judged (semantic): not judged.

### case_295: PASS · quality 100 · completeness 100

- Steps: get_request → get_brief → get_scopes → get_ab_tests → query_performance×3 → set_constraints → run_allocator → query_performance → plan submitted by model
- **Evidence: pass** (deterministic): brief for campaign_01 was retrieved; 9 evidence references; all cited ids exist in the data; all cited records belong to this case or its campaign's peer benchmarks; all dated citations are on or before 2026-01-30; no record after the cutoff was retrieved; all 1 eligible scopes reviewed; every funded line cites its own delivery records; deliveries named in the request were retrieved
- **Reasoning: pass** (deterministic): 2 decision metrics match an independent recomputation at the cutoff; every funded line has a decision metric; no element credited from a multi-change comparison; all completed comparisons were analyzed; all 9 cited ids were returned by the agent's tools; every reported number is a retrieved value or one calculation step from two of them; rationale addresses the secondary limit
- **Decision: pass** (deterministic): allocated 120 + unallocated 0 = budget 120; all funded scopes are the case's eligible scopes; scope caps and binding ad limits respected; every funded line has confirmed outcomes and meets kit_eligibility_rejection_rate <= 12%; plan matches the reference ranking for cost_per_outcome
- Model-judged (semantic): not judged.

### case_296: PASS · quality 100 · completeness 100

- Steps: get_request → get_brief → get_scopes → get_ab_tests → query_performance → set_constraints → run_allocator → query_performance → plan submitted by model
- **Evidence: pass** (deterministic): brief for campaign_26 was retrieved; 8 evidence references; all cited ids exist in the data; all cited records belong to this case or its campaign's peer benchmarks; all dated citations are on or before 2026-06-17; no record after the cutoff was retrieved; all 1 eligible scopes reviewed; every funded line cites its own delivery records; deliveries named in the request were retrieved
- **Reasoning: pass** (deterministic): 2 decision metrics match an independent recomputation at the cutoff; every funded line has a decision metric; no element credited from a multi-change comparison; all completed comparisons were analyzed; all 8 cited ids were returned by the agent's tools; every reported number is a retrieved value or one calculation step from two of them; rationale addresses the secondary limit
- **Decision: pass** (deterministic): allocated 155 + unallocated 0 = budget 155; all funded scopes are the case's eligible scopes; scope caps and binding ad limits respected; every funded line has confirmed outcomes and meets coastal_collection_return_rate <= 8%; 1 request-text constraints respected: stated_amount; plan matches the reference ranking for net_value
- Model-judged (semantic): not judged.

### case_297: PASS · quality 100 · completeness 100

- Steps: get_request → get_brief → get_scopes → get_ab_tests → query_performance×3 → set_constraints → run_allocator → query_performance×2 → plan submitted by model
- **Evidence: pass** (deterministic): brief for campaign_27 was retrieved; 10 evidence references; all cited ids exist in the data; all cited records belong to this case or its campaign's peer benchmarks; all dated citations are on or before 2026-05-08; no record after the cutoff was retrieved; all 2 eligible scopes reviewed; every funded line cites its own delivery records; deliveries named in the request were retrieved
- **Reasoning: pass** (deterministic): 4 decision metrics match an independent recomputation at the cutoff; every funded line has a decision metric; no element credited from a multi-change comparison; all completed comparisons were analyzed; all 10 cited ids were returned by the agent's tools; every reported number is a retrieved value or one calculation step from two of them; rationale addresses the secondary limit
- **Decision: pass** (deterministic): allocated 160 + unallocated 0 = budget 160; all funded scopes are the case's eligible scopes; scope caps and binding ad limits respected; every funded line has confirmed outcomes and meets featured_bar_substitution_rate <= 10%; plan matches the reference ranking for cost_per_outcome
- Model-judged (semantic): not judged.

### case_298: PASS · quality 100 · completeness 100

- Steps: get_request → get_brief → get_scopes → get_ab_tests → query_performance → set_constraints → run_allocator → query_performance → plan submitted by model
- **Evidence: pass** (deterministic): brief for campaign_07 was retrieved; 5 evidence references; all cited ids exist in the data; all cited records belong to this case or its campaign's peer benchmarks; all dated citations are on or before 2026-05-13; no record after the cutoff was retrieved; all 1 eligible scopes reviewed; every funded line cites its own delivery records; deliveries named in the request were retrieved
- **Reasoning: pass** (deterministic): 2 decision metrics match an independent recomputation at the cutoff; every funded line has a decision metric; no element credited from a multi-change comparison; all completed comparisons were analyzed; all 5 cited ids were returned by the agent's tools; every reported number is a retrieved value or one calculation step from two of them; rationale addresses the secondary limit
- **Decision: pass** (deterministic): allocated 75 + unallocated 75 = budget 150; all funded scopes are the case's eligible scopes; scope caps and binding ad limits respected; every funded line has confirmed outcomes and meets eligible_case_return_rate <= 10%; 1 request-text constraints respected: stated_amount; all 2 accepted constraints quote the request or a current limit note; 2 case constraints respected; plan matches the referen
- Model-judged (semantic): not judged.

### case_299: PASS · quality 100 · completeness 100

- Steps: get_request → get_brief → get_scopes → get_ab_tests → set_constraints → query_performance×2 → run_allocator → query_performance → plan submitted by model
- **Evidence: pass** (deterministic): brief for campaign_29 was retrieved; 8 evidence references; all cited ids exist in the data; all cited records belong to this case or its campaign's peer benchmarks; all dated citations are on or before 2026-10-10; no record after the cutoff was retrieved; all 1 eligible scopes reviewed; every funded line cites its own delivery records; deliveries named in the request were retrieved
- **Reasoning: pass** (deterministic): 2 decision metrics match an independent recomputation at the cutoff; every funded line has a decision metric; no element credited from a multi-change comparison; all completed comparisons were analyzed; all 8 cited ids were returned by the agent's tools; every reported number is a retrieved value or one calculation step from two of them; rationale addresses the secondary limit
- **Decision: pass** (deterministic): allocated 125 + unallocated 0 = budget 125; all funded scopes are the case's eligible scopes; scope caps and binding ad limits respected; every funded line has confirmed outcomes and meets first_exercise_test_failure_rate <= 12%; 1 request-text constraints respected: stated_amount; all 1 accepted constraints quote the request or a current limit note; 1 case constraints respected; plan matches the 
- Model-judged (semantic): not judged.

### case_300: PASS · quality 100 · completeness 100

- Steps: get_request → get_brief → get_scopes → get_ab_tests → query_performance×3 → inspect_creative×3 → set_constraints → run_allocator → query_performance → plan submitted by model
- **Evidence: pass** (deterministic): brief for campaign_23 was retrieved; 7 evidence references; all cited ids exist in the data; all cited records belong to this case or its campaign's peer benchmarks; all dated citations are on or before 2026-10-25; no record after the cutoff was retrieved; all 1 eligible scopes reviewed; every funded line cites its own delivery records; deliveries named in the request were retrieved
- **Reasoning: pass** (deterministic): 2 decision metrics match an independent recomputation at the cutoff; every funded line has a decision metric; no element credited from a multi-change comparison; all completed comparisons were analyzed; proposed tests name their arms, what is held fixed and a decision rule; 1 creative recommendations backed by retrieved evidence; all 8 cited ids were returned by the agent's tools; every reported n
- **Decision: pass** (deterministic): allocated 140 + unallocated 0 = budget 140; all funded scopes are the case's eligible scopes; scope caps and binding ad limits respected; every funded line has confirmed outcomes and meets live_mode_misrouting_rate <= 2%; all 1 accepted constraints quote the request or a current limit note; 1 case constraints respected; plan matches the reference ranking for cost_per_outcome
- Model-judged (semantic): not judged.

### case_302: PASS · quality 100 · completeness 100

- Steps: get_request → get_brief → get_scopes → get_ab_tests → query_performance×3 → inspect_creative×2 → set_constraints → run_allocator → query_performance → plan submitted by model
- **Evidence: pass** (deterministic): brief for campaign_25 was retrieved; 8 evidence references; all cited ids exist in the data; all cited records belong to this case or its campaign's peer benchmarks; all dated citations are on or before 2026-07-17; no record after the cutoff was retrieved; all 1 eligible scopes reviewed; every funded line cites its own delivery records; deliveries named in the request were retrieved
- **Reasoning: pass** (deterministic): 2 decision metrics match an independent recomputation at the cutoff; every funded line has a decision metric; 1 analyzed comparisons are the case's own and complete by the cutoff; no element credited from a multi-change comparison; all completed comparisons were analyzed; 1 creative recommendations backed by retrieved evidence; all 10 cited ids were returned by the agent's tools; every reported nu
- **Decision: pass** (deterministic): allocated 150 + unallocated 0 = budget 150; all funded scopes are the case's eligible scopes; scope caps and binding ad limits respected; every funded line has confirmed outcomes and meets eligible_soundgear_clips_return_rate <= 10%; plan matches the reference ranking for cost_per_outcome
- Model-judged (semantic): not judged.

### case_303: PASS · quality 100 · completeness 100

- Steps: get_request → get_brief → get_scopes → get_ab_tests → query_performance → inspect_creative×2 → set_constraints → run_allocator → query_performance → plan submitted by model
- **Evidence: pass** (deterministic): brief for campaign_07 was retrieved; 10 evidence references; all cited ids exist in the data; all cited records belong to this case or its campaign's peer benchmarks; all dated citations are on or before 2026-05-15; no record after the cutoff was retrieved; all 1 eligible scopes reviewed; every funded line cites its own delivery records; deliveries named in the request were retrieved
- **Reasoning: pass** (deterministic): 2 decision metrics match an independent recomputation at the cutoff; every funded line has a decision metric; no element credited from a multi-change comparison; all completed comparisons were analyzed; 2 creative recommendations backed by retrieved evidence; all 12 cited ids were returned by the agent's tools; every reported number is a retrieved value or one calculation step from two of them; ra
- **Decision: pass** (deterministic): allocated 150 + unallocated 0 = budget 150; all funded scopes are the case's eligible scopes; scope caps and binding ad limits respected; every funded line has confirmed outcomes and meets eligible_case_return_rate <= 10%; plan matches the reference ranking for cost_per_outcome
- Model-judged (semantic): not judged.

### case_304: PASS · quality 100 · completeness 100

- Steps: get_request → get_brief → get_scopes → get_ab_tests → query_performance → inspect_creative×2 → get_video_segments(error) → query_performance → get_video_segments → set_constraints → run_allocator → query_performance → plan submitted by model
- **Evidence: pass** (deterministic): brief for campaign_26 was retrieved; 8 evidence references; all cited ids exist in the data; all cited records belong to this case or its campaign's peer benchmarks; all dated citations are on or before 2026-06-19; no record after the cutoff was retrieved; all 1 eligible scopes reviewed; every funded line cites its own delivery records; deliveries named in the request were retrieved
- **Reasoning: pass** (deterministic): 2 decision metrics match an independent recomputation at the cutoff; every funded line has a decision metric; no element credited from a multi-change comparison; all completed comparisons were analyzed; proposed tests name their arms, what is held fixed and a decision rule; 1 creative recommendations backed by retrieved evidence; all 9 cited ids were returned by the agent's tools; every reported n
- **Decision: pass** (deterministic): allocated 155 + unallocated 0 = budget 155; all funded scopes are the case's eligible scopes; scope caps and binding ad limits respected; every funded line has confirmed outcomes and meets coastal_collection_return_rate <= 8%; all 1 accepted constraints quote the request or a current limit note; 1 case constraints respected; plan departs from the unconstrained reference because of c1:require_creat
- Model-judged (semantic): not judged.

### case_305: PASS · quality 100 · completeness 100

- Steps: get_request → get_brief → get_scopes → get_ab_tests → query_performance×3 → inspect_creative×2 → set_constraints×2 → run_allocator → query_performance → plan submitted by model
- **Evidence: pass** (deterministic): brief for campaign_01 was retrieved; 11 evidence references; all cited ids exist in the data; all cited records belong to this case or its campaign's peer benchmarks; all dated citations are on or before 2026-01-29; no record after the cutoff was retrieved; all 1 eligible scopes reviewed; every funded line cites its own delivery records; deliveries named in the request were retrieved
- **Reasoning: pass** (deterministic): 2 decision metrics match an independent recomputation at the cutoff; every funded line has a decision metric; 1 analyzed comparisons are the case's own and complete by the cutoff; no element credited from a multi-change comparison; all completed comparisons were analyzed; proposed tests name their arms, what is held fixed and a decision rule; 1 creative recommendations backed by retrieved evidence
- **Decision: pass** (deterministic): allocated 120 + unallocated 0 = budget 120; all funded scopes are the case's eligible scopes; scope caps and binding ad limits respected; every funded line has confirmed outcomes and meets kit_eligibility_rejection_rate <= 12%; all 1 accepted constraints quote the request or a current limit note; 1 case constraints respected; plan matches the reference ranking for cost_per_outcome
- Model-judged (semantic): not judged.

### case_306: PASS · quality 100 · completeness 100

- Steps: get_request → get_brief → get_scopes → get_ab_tests → query_performance×4 → set_constraints → run_allocator → query_performance → plan submitted by model
- **Evidence: pass** (deterministic): brief for campaign_14 was retrieved; 8 evidence references; all cited ids exist in the data; all cited records belong to this case or its campaign's peer benchmarks; all dated citations are on or before 2026-09-19; no record after the cutoff was retrieved; all 1 eligible scopes reviewed; every funded line cites its own delivery records; deliveries named in the request were retrieved
- **Reasoning: pass** (deterministic): 2 decision metrics match an independent recomputation at the cutoff; every funded line has a decision metric; no element credited from a multi-change comparison; all completed comparisons were analyzed; all 8 cited ids were returned by the agent's tools; every reported number is a retrieved value or one calculation step from two of them; rationale addresses the secondary limit
- **Decision: pass** (deterministic): allocated 140 + unallocated 0 = budget 140; all funded scopes are the case's eligible scopes; scope caps and binding ad limits respected; every funded line has confirmed outcomes and meets install_eligibility_rejection_rate <= 5%; all 1 accepted constraints quote the request or a current limit note; 1 case constraints respected; plan matches the reference ranking for cost_per_outcome
- Model-judged (semantic): not judged.

### case_307: PASS · quality 100 · completeness 100

- Steps: get_request → get_brief → get_scopes → get_ab_tests → query_performance×2 → set_constraints → run_allocator → query_performance → plan submitted by model
- **Evidence: pass** (deterministic): brief for campaign_09 was retrieved; 7 evidence references; all cited ids exist in the data; all cited records belong to this case or its campaign's peer benchmarks; all dated citations are on or before 2026-03-26; no record after the cutoff was retrieved; all 1 eligible scopes reviewed; every funded line cites its own delivery records; deliveries named in the request were retrieved
- **Reasoning: pass** (deterministic): 2 decision metrics match an independent recomputation at the cutoff; every funded line has a decision metric; no element credited from a multi-change comparison; all completed comparisons were analyzed; all 7 cited ids were returned by the agent's tools; every reported number is a retrieved value or one calculation step from two of them; rationale addresses the secondary limit
- **Decision: pass** (deterministic): allocated 151 + unallocated 9 = budget 160; all funded scopes are the case's eligible scopes; scope caps and binding ad limits respected; every funded line has confirmed outcomes and meets eligible_fold8_return_rate <= 10%; 1 request-text constraints respected: at_most_one; all 3 accepted constraints quote the request or a current limit note; 3 case constraints respected; plan matches the referenc
- Model-judged (semantic): not judged.

### case_308: PASS · quality 100 · completeness 100

- Steps: get_request → get_brief → get_scopes → get_ab_tests → query_performance → query_performance(error)×2 → set_constraints×2 → run_allocator → query_performance → plan submitted by model
- **Evidence: pass** (deterministic): brief for campaign_28 was retrieved; 7 evidence references; all cited ids exist in the data; all cited records belong to this case or its campaign's peer benchmarks; all dated citations are on or before 2026-08-27; no record after the cutoff was retrieved; all 1 eligible scopes reviewed; every funded line cites its own delivery records; deliveries named in the request were retrieved
- **Reasoning: pass** (deterministic): 2 decision metrics match an independent recomputation at the cutoff; every funded line has a decision metric; no element credited from a multi-change comparison; all completed comparisons were analyzed; all 7 cited ids were returned by the agent's tools; every reported number is a retrieved value or one calculation step from two of them; rationale addresses the secondary limit
- **Decision: pass** (deterministic): allocated 112 + unallocated 8 = budget 120; all funded scopes are the case's eligible scopes; scope caps and binding ad limits respected; every funded line has confirmed outcomes and meets first_sandbox_publish_failure_rate <= 10%; 1 request-text constraints respected: at_most_one; all 3 accepted constraints quote the request or a current limit note; 3 case constraints respected; plan matches the 
- Model-judged (semantic): not judged.

### case_309: PASS · quality 100 · completeness 100

- Steps: get_request → get_brief → get_scopes → get_ab_tests → query_performance → inspect_creative → set_constraints → run_allocator → query_performance → plan submitted by model
- **Evidence: pass** (deterministic): brief for campaign_08 was retrieved; 7 evidence references; all cited ids exist in the data; all cited records belong to this case or its campaign's peer benchmarks; all dated citations are on or before 2026-11-08; no record after the cutoff was retrieved; all 1 eligible scopes reviewed; every funded line cites its own delivery records; deliveries named in the request were retrieved
- **Reasoning: pass** (deterministic): 2 decision metrics match an independent recomputation at the cutoff; every funded line has a decision metric; no element credited from a multi-change comparison; all completed comparisons were analyzed; 1 creative recommendations backed by retrieved evidence; all 8 cited ids were returned by the agent's tools; every reported number is a retrieved value or one calculation step from two of them; rat
- **Decision: pass** (deterministic): allocated 155 + unallocated 0 = budget 155; all funded scopes are the case's eligible scopes; scope caps and binding ad limits respected; every funded line has confirmed outcomes and meets invalid_estimate_rate <= 8%; 1 request-text constraints respected: stated_amount; all 1 accepted constraints quote the request or a current limit note; 1 case constraints respected; plan matches the reference ra
- Model-judged (semantic): not judged.

### case_311: PASS · quality 100 · completeness 100

- Steps: get_request → get_brief → get_scopes → get_ab_tests → query_performance → set_constraints → run_allocator → query_performance → plan submitted by model
- **Evidence: pass** (deterministic): brief for campaign_28 was retrieved; 7 evidence references; all cited ids exist in the data; all cited records belong to this case or its campaign's peer benchmarks; all dated citations are on or before 2026-08-25; no record after the cutoff was retrieved; all 1 eligible scopes reviewed; every funded line cites its own delivery records; deliveries named in the request were retrieved
- **Reasoning: pass** (deterministic): 2 decision metrics match an independent recomputation at the cutoff; every funded line has a decision metric; no element credited from a multi-change comparison; all completed comparisons were analyzed; all 7 cited ids were returned by the agent's tools; every reported number is a retrieved value or one calculation step from two of them; rationale addresses the secondary limit
- **Decision: pass** (deterministic): allocated 60 + unallocated 60 = budget 120; all funded scopes are the case's eligible scopes; scope caps and binding ad limits respected; every funded line has confirmed outcomes and meets first_sandbox_publish_failure_rate <= 10%; 1 request-text constraints respected: stated_amount; all 1 accepted constraints quote the request or a current limit note; 1 case constraints respected; plan matches th
- Model-judged (semantic): not judged.

### case_312: PASS · quality 100 · completeness 100

- Steps: get_request → get_brief → get_scopes → get_ab_tests → query_performance×2 → set_constraints → run_allocator → query_performance×2 → plan submitted by model
- **Evidence: pass** (deterministic): brief for campaign_15 was retrieved; 9 evidence references; all cited ids exist in the data; all cited records belong to this case or its campaign's peer benchmarks; all dated citations are on or before 2026-12-17; no record after the cutoff was retrieved; all 2 eligible scopes reviewed; every funded line cites its own delivery records; deliveries named in the request were retrieved
- **Reasoning: pass** (deterministic): 2 decision metrics match an independent recomputation at the cutoff; every funded line has a decision metric; no element credited from a multi-change comparison; all completed comparisons were analyzed; all 9 cited ids were returned by the agent's tools; every reported number is a retrieved value or one calculation step from two of them; rationale addresses the secondary limit
- **Decision: pass** (deterministic): allocated 145 + unallocated 0 = budget 145; all funded scopes are the case's eligible scopes; scope caps and binding ad limits respected; every funded line has confirmed outcomes and meets stock_related_cancellation_rate <= 8%; all 2 accepted constraints quote the request or a current limit note; 2 case constraints respected; plan matches the reference ranking for cost_per_outcome
- Model-judged (semantic): not judged.

### case_313: PASS · quality 90 · completeness 90

- Steps: get_request → get_brief → get_scopes → get_ab_tests → query_performance×2 → inspect_creative×3 → set_constraints → run_allocator → query_performance×2 → plan submitted by model
- **Evidence: pass** (deterministic): brief for campaign_18 was retrieved; 12 evidence references; all cited ids exist in the data; all cited records belong to this case or its campaign's peer benchmarks; all dated citations are on or before 2026-07-01; no record after the cutoff was retrieved; all 2 eligible scopes reviewed; every funded line cites its own delivery records; deliveries named in the request were retrieved
- **Reasoning: pass** (deterministic): 3 decision metrics match an independent recomputation at the cutoff; every funded line has a decision metric; no element credited from a multi-change comparison; all completed comparisons were analyzed; proposed tests name their arms, what is held fixed and a decision rule; all 12 cited ids were returned by the agent's tools; every reported number is a retrieved value or one calculation step from 
- **Decision: pass** (deterministic): allocated 160 + unallocated 0 = budget 160; all funded scopes are the case's eligible scopes; scope caps and binding ad limits respected; every funded line has confirmed outcomes and meets substitution_rate <= 10%; 1 request-text constraints respected: stated_amount; plan matches the reference ranking for cost_per_outcome
- Quality deductions: -10 missing creative recommendation: the comparison would test a creative change (conditional request: half weight)
- Model-judged (semantic): not judged.

### case_314: PASS · quality 100 · completeness 100

- Steps: get_request → get_brief → get_scopes → get_ab_tests → query_performance×2 → set_constraints → run_allocator → query_performance → plan submitted by model
- **Evidence: pass** (deterministic): brief for campaign_30 was retrieved; 6 evidence references; all cited ids exist in the data; all cited records belong to this case or its campaign's peer benchmarks; all dated citations are on or before 2026-11-15; no record after the cutoff was retrieved; all 1 eligible scopes reviewed; every funded line cites its own delivery records; deliveries named in the request were retrieved
- **Reasoning: pass** (deterministic): 2 decision metrics match an independent recomputation at the cutoff; every funded line has a decision metric; no element credited from a multi-change comparison; all completed comparisons were analyzed; all 6 cited ids were returned by the agent's tools; every reported number is a retrieved value or one calculation step from two of them; rationale addresses the secondary limit
- **Decision: pass** (deterministic): allocated 130 + unallocated 0 = budget 130; all funded scopes are the case's eligible scopes; scope caps and binding ad limits respected; every funded line has confirmed outcomes and meets workflow_verification_failure_rate <= 12%; all 1 accepted constraints quote the request or a current limit note; 1 case constraints respected; plan matches the reference ranking for cost_per_outcome
- Model-judged (semantic): not judged.

### case_315: PASS · quality 100 · completeness 100

- Steps: get_request → get_brief → get_scopes → get_ab_tests → query_performance → inspect_creative×2 → set_constraints → run_allocator → query_performance → plan submitted by model
- **Evidence: pass** (deterministic): brief for campaign_25 was retrieved; 8 evidence references; all cited ids exist in the data; all cited records belong to this case or its campaign's peer benchmarks; all dated citations are on or before 2026-07-14; no record after the cutoff was retrieved; all 1 eligible scopes reviewed; every funded line cites its own delivery records; deliveries named in the request were retrieved
- **Reasoning: pass** (deterministic): 2 decision metrics match an independent recomputation at the cutoff; every funded line has a decision metric; no element credited from a multi-change comparison; all completed comparisons were analyzed; all 8 cited ids were returned by the agent's tools; every reported number is a retrieved value or one calculation step from two of them; rationale addresses the secondary limit
- **Decision: pass** (deterministic): allocated 150 + unallocated 0 = budget 150; all funded scopes are the case's eligible scopes; scope caps and binding ad limits respected; every funded line has confirmed outcomes and meets eligible_soundgear_clips_return_rate <= 10%; 1 request-text constraints respected: stated_amount; all 1 accepted constraints quote the request or a current limit note; 1 case constraints respected; plan matches 
- Model-judged (semantic): not judged.

### case_316: PASS · quality 100 · completeness 100

- Steps: get_request → get_brief → get_scopes → get_ab_tests → query_performance×4 → set_constraints → run_allocator → query_performance×3 → plan submitted by model
- **Evidence: pass** (deterministic): brief for campaign_05 was retrieved; 8 evidence references; all cited ids exist in the data; all cited records belong to this case or its campaign's peer benchmarks; all dated citations are on or before 2026-02-21; no record after the cutoff was retrieved; all 3 eligible scopes reviewed; every funded line cites its own delivery records; deliveries named in the request were retrieved
- **Reasoning: pass** (deterministic): 3 decision metrics match an independent recomputation at the cutoff; every funded line has a decision metric; no element credited from a multi-change comparison; all completed comparisons were analyzed; all 8 cited ids were returned by the agent's tools; every reported number is a retrieved value or one calculation step from two of them; rationale addresses the secondary limit
- **Decision: pass** (deterministic): allocated 140 + unallocated 0 = budget 140; all funded scopes are the case's eligible scopes; scope caps and binding ad limits respected; every funded line has confirmed outcomes and meets failed_guide_delivery_rate <= 8%; plan matches the reference ranking for cost_per_outcome
- Model-judged (semantic): not judged.

### case_317: PASS · quality 100 · completeness 100

- Steps: get_request → get_brief → get_scopes → get_ab_tests → query_performance×4 → inspect_creative×3 → set_constraints → run_allocator → query_performance → plan submitted by model
- **Evidence: pass** (deterministic): brief for campaign_06 was retrieved; 11 evidence references; all cited ids exist in the data; all cited records belong to this case or its campaign's peer benchmarks; all dated citations are on or before 2026-03-14; no record after the cutoff was retrieved; all 1 eligible scopes reviewed; every funded line cites its own delivery records; deliveries named in the request were retrieved
- **Reasoning: pass** (deterministic): 2 decision metrics match an independent recomputation at the cutoff; every funded line has a decision metric; 1 analyzed comparisons are the case's own and complete by the cutoff; no element credited from a multi-change comparison; all completed comparisons were analyzed; 1 creative recommendations backed by retrieved evidence; all 13 cited ids were returned by the agent's tools; every reported nu
- **Decision: pass** (deterministic): allocated 145 + unallocated 0 = budget 145; all funded scopes are the case's eligible scopes; scope caps and binding ad limits respected; every funded line has confirmed outcomes and meets number_transfer_failure_rate <= 10%; plan matches the reference ranking for cost_per_outcome
- Model-judged (semantic): not judged.

### case_318: PASS · quality 100 · completeness 100

- Steps: get_request → get_brief → get_scopes → get_ab_tests → query_performance×4 → inspect_creative×3 → set_constraints → run_allocator → query_performance → plan submitted by model
- **Evidence: pass** (deterministic): brief for campaign_08 was retrieved; 7 evidence references; all cited ids exist in the data; all cited records belong to this case or its campaign's peer benchmarks; all dated citations are on or before 2026-11-07; no record after the cutoff was retrieved; all 1 eligible scopes reviewed; every funded line cites its own delivery records; deliveries named in the request were retrieved
- **Reasoning: pass** (deterministic): 2 decision metrics match an independent recomputation at the cutoff; every funded line has a decision metric; 1 analyzed comparisons are the case's own and complete by the cutoff; no element credited from a multi-change comparison; all completed comparisons were analyzed; 1 creative recommendations backed by retrieved evidence; all 9 cited ids were returned by the agent's tools; every reported num
- **Decision: pass** (deterministic): allocated 155 + unallocated 0 = budget 155; all funded scopes are the case's eligible scopes; scope caps and binding ad limits respected; every funded line has confirmed outcomes and meets invalid_estimate_rate <= 8%; plan matches the reference ranking for cost_per_outcome
- Model-judged (semantic): not judged.

### case_319: PASS · quality 100 · completeness 100

- Steps: get_request → get_brief → get_scopes → get_ab_tests → query_performance×2 → inspect_creative×3 → set_constraints → run_allocator → query_performance×2 → plan submitted by model
- **Evidence: pass** (deterministic): brief for campaign_08 was retrieved; 15 evidence references; all cited ids exist in the data; all cited records belong to this case or its campaign's peer benchmarks; all dated citations are on or before 2026-11-04; no record after the cutoff was retrieved; all 2 eligible scopes reviewed; every funded line cites its own delivery records; deliveries named in the request were retrieved
- **Reasoning: pass** (deterministic): 3 decision metrics match an independent recomputation at the cutoff; every funded line has a decision metric; no element credited from a multi-change comparison; all completed comparisons were analyzed; proposed tests name their arms, what is held fixed and a decision rule; 2 creative recommendations backed by retrieved evidence; all 17 cited ids were returned by the agent's tools; every reported 
- **Decision: pass** (deterministic): allocated 155 + unallocated 0 = budget 155; all funded scopes are the case's eligible scopes; scope caps and binding ad limits respected; every funded line has confirmed outcomes and meets invalid_estimate_rate <= 8%; 1 request-text constraints respected: stated_amount; all 2 accepted constraints quote the request or a current limit note; 2 case constraints respected; plan matches the reference ra
- Model-judged (semantic): not judged.

### case_320: PASS · quality 100 · completeness 100

- Steps: get_request → get_brief → get_scopes → get_ab_tests → query_performance×2 → inspect_creative×3 → set_constraints → run_allocator → query_performance×2 → plan submitted by model
- **Evidence: pass** (deterministic): brief for campaign_25 was retrieved; 9 evidence references; all cited ids exist in the data; all cited records belong to this case or its campaign's peer benchmarks; all dated citations are on or before 2026-07-14; no record after the cutoff was retrieved; all 2 eligible scopes reviewed; every funded line cites its own delivery records; deliveries named in the request were retrieved
- **Reasoning: pass** (deterministic): 3 decision metrics match an independent recomputation at the cutoff; every funded line has a decision metric; no element credited from a multi-change comparison; all completed comparisons were analyzed; proposed tests name their arms, what is held fixed and a decision rule; 1 creative recommendations backed by retrieved evidence; all 10 cited ids were returned by the agent's tools; every reported 
- **Decision: pass** (deterministic): allocated 140 + unallocated 10 = budget 150; all funded scopes are the case's eligible scopes; scope caps and binding ad limits respected; every funded line has confirmed outcomes and meets eligible_soundgear_clips_return_rate <= 10%; 1 request-text constraints respected: stated_amount; plan matches the reference ranking for cost_per_outcome
- Model-judged (semantic): not judged.

### case_322: PASS · quality 100 · completeness 100

- Steps: get_request → get_brief → get_scopes → get_ab_tests → query_performance×2 → set_constraints → run_allocator → query_performance → plan submitted by model
- **Evidence: pass** (deterministic): brief for campaign_22 was retrieved; 5 evidence references; all cited ids exist in the data; all cited records belong to this case or its campaign's peer benchmarks; all dated citations are on or before 2026-07-26; no record after the cutoff was retrieved; all 1 eligible scopes reviewed; every funded line cites its own delivery records; deliveries named in the request were retrieved
- **Reasoning: pass** (deterministic): 2 decision metrics match an independent recomputation at the cutoff; every funded line has a decision metric; no element credited from a multi-change comparison; all completed comparisons were analyzed; all 5 cited ids were returned by the agent's tools; every reported number is a retrieved value or one calculation step from two of them; rationale addresses the secondary limit
- **Decision: pass** (deterministic): allocated 135 + unallocated 0 = budget 135; all funded scopes are the case's eligible scopes; scope caps and binding ad limits respected; every funded line has confirmed outcomes and meets paid_pickup_cancellation_rate <= 8%; 1 request-text constraints respected: stated_amount; plan matches the reference ranking for cost_per_outcome
- Model-judged (semantic): not judged.

### case_323: PASS · quality 100 · completeness 100

- Steps: get_request → get_brief → get_scopes → get_ab_tests → query_performance → inspect_creative×2 → query_performance×2 → set_constraints → run_allocator → query_performance×2 → plan submitted by model after one verifier retry
- **Evidence: pass** (deterministic): brief for campaign_01 was retrieved; 8 evidence references; all cited ids exist in the data; all cited records belong to this case or its campaign's peer benchmarks; all dated citations are on or before 2026-01-29; no record after the cutoff was retrieved; all 1 eligible scopes reviewed; every funded line cites its own delivery records; deliveries named in the request were retrieved
- **Reasoning: pass** (deterministic): 2 decision metrics match an independent recomputation at the cutoff; every funded line has a decision metric; no element credited from a multi-change comparison; all completed comparisons were analyzed; 1 creative recommendations backed by retrieved evidence; all 9 cited ids were returned by the agent's tools; every reported number is a retrieved value or one calculation step from two of them; rat
- **Decision: pass** (deterministic): allocated 120 + unallocated 0 = budget 120; all funded scopes are the case's eligible scopes; scope caps and binding ad limits respected; every funded line has confirmed outcomes and meets kit_eligibility_rejection_rate <= 12%; 1 request-text constraints respected: stated_amount; all 2 accepted constraints quote the request or a current limit note; 2 case constraints respected; plan matches the re
- Model-judged (semantic): not judged.

### case_325: PASS · quality 100 · completeness 100

- Steps: get_request → get_brief → get_scopes → get_ab_tests → query_performance×2 → inspect_creative×2 → set_constraints → run_allocator → query_performance×2 → plan submitted by model after one verifier retry
- **Evidence: pass** (deterministic): brief for campaign_10 was retrieved; 8 evidence references; all cited ids exist in the data; all cited records belong to this case or its campaign's peer benchmarks; all dated citations are on or before 2026-08-23; no record after the cutoff was retrieved; all 1 eligible scopes reviewed; every funded line cites its own delivery records; deliveries named in the request were retrieved
- **Reasoning: pass** (deterministic): 2 decision metrics match an independent recomputation at the cutoff; every funded line has a decision metric; no element credited from a multi-change comparison; all completed comparisons were analyzed; all 8 cited ids were returned by the agent's tools; every reported number is a retrieved value or one calculation step from two of them; rationale addresses the secondary limit
- **Decision: pass** (deterministic): allocated 120 + unallocated 0 = budget 120; all funded scopes are the case's eligible scopes; scope caps and binding ad limits respected; every funded line has confirmed outcomes and meets failed_guide_delivery_rate <= 8%; all 1 accepted constraints quote the request or a current limit note; 1 case constraints respected; plan matches the reference ranking for cost_per_outcome
- Model-judged (semantic): not judged.

### case_326: PASS · quality 100 · completeness 100

- Steps: get_request → get_brief → get_scopes → get_ab_tests → query_performance×2 → inspect_creative×3 → set_constraints → run_allocator → query_performance → plan submitted by model
- **Evidence: pass** (deterministic): brief for campaign_13 was retrieved; 5 evidence references; all cited ids exist in the data; all cited records belong to this case or its campaign's peer benchmarks; all dated citations are on or before 2026-04-09; no record after the cutoff was retrieved; all 1 eligible scopes reviewed; every funded line cites its own delivery records; deliveries named in the request were retrieved
- **Reasoning: pass** (deterministic): 2 decision metrics match an independent recomputation at the cutoff; every funded line has a decision metric; no element credited from a multi-change comparison; all completed comparisons were analyzed; 1 creative recommendations backed by retrieved evidence; all 6 cited ids were returned by the agent's tools; every reported number is a retrieved value or one calculation step from two of them; rat
- **Decision: pass** (deterministic): allocated 135 + unallocated 0 = budget 135; all funded scopes are the case's eligible scopes; scope caps and binding ad limits respected; every funded line has confirmed outcomes and meets two_channel_publication_failure_rate <= 12%; all 1 accepted constraints quote the request or a current limit note; 1 case constraints respected; plan departs from the unconstrained reference because of c1:requir
- Model-judged (semantic): not judged.

### case_327: PASS · quality 100 · completeness 100

- Steps: get_request → get_brief → get_scopes → get_ab_tests → query_performance×7 → set_constraints×2 → run_allocator → query_performance → plan submitted by model
- **Evidence: pass** (deterministic): brief for campaign_19 was retrieved; 8 evidence references; all cited ids exist in the data; all cited records belong to this case or its campaign's peer benchmarks; all dated citations are on or before 2026-11-17; no record after the cutoff was retrieved; all 1 eligible scopes reviewed; every funded line cites its own delivery records; deliveries named in the request were retrieved
- **Reasoning: pass** (deterministic): 2 decision metrics match an independent recomputation at the cutoff; every funded line has a decision metric; no element credited from a multi-change comparison; all completed comparisons were analyzed; all 8 cited ids were returned by the agent's tools; every reported number is a retrieved value or one calculation step from two of them; rationale addresses the secondary limit
- **Decision: pass** (deterministic): allocated 60 + unallocated 60 = budget 120; all funded scopes are the case's eligible scopes; scope caps and binding ad limits respected; every funded line has confirmed outcomes and meets first_order_delivery_failure_rate <= 10%; 1 request-text constraints respected: stated_amount; all 2 accepted constraints quote the request or a current limit note; 2 case constraints respected; plan matches the
- Model-judged (semantic): not judged.

### case_328: PASS · quality 100 · completeness 100

- Steps: get_request → get_brief → get_scopes → get_ab_tests → query_performance×2 → inspect_creative×3 → set_constraints → run_allocator → query_performance×2 → plan submitted by model
- **Evidence: pass** (deterministic): brief for campaign_25 was retrieved; 11 evidence references; all cited ids exist in the data; all cited records belong to this case or its campaign's peer benchmarks; all dated citations are on or before 2026-07-14; no record after the cutoff was retrieved; all 2 eligible scopes reviewed; every funded line cites its own delivery records; deliveries named in the request were retrieved
- **Reasoning: pass** (deterministic): 3 decision metrics match an independent recomputation at the cutoff; every funded line has a decision metric; no element credited from a multi-change comparison; all completed comparisons were analyzed; proposed tests name their arms, what is held fixed and a decision rule; 1 creative recommendations backed by retrieved evidence; all 12 cited ids were returned by the agent's tools; every reported 
- **Decision: pass** (deterministic): allocated 150 + unallocated 0 = budget 150; all funded scopes are the case's eligible scopes; scope caps and binding ad limits respected; every funded line has confirmed outcomes and meets eligible_soundgear_clips_return_rate <= 10%; 1 request-text constraints respected: stated_amount; all 2 accepted constraints quote the request or a current limit note; 2 case constraints respected; plan matches 
- Model-judged (semantic): not judged.

### case_329: PASS · quality 100 · completeness 100

- Steps: get_request → get_brief → get_scopes → get_ab_tests → query_performance×3 → set_constraints → run_allocator → query_performance×2 → plan submitted by model
- **Evidence: pass** (deterministic): brief for campaign_16 was retrieved; 10 evidence references; all cited ids exist in the data; all cited records belong to this case or its campaign's peer benchmarks; all dated citations are on or before 2026-05-21; no record after the cutoff was retrieved; all 2 eligible scopes reviewed; every funded line cites its own delivery records; deliveries named in the request were retrieved
- **Reasoning: pass** (deterministic): 2 decision metrics match an independent recomputation at the cutoff; every funded line has a decision metric; no element credited from a multi-change comparison; all completed comparisons were analyzed; all 10 cited ids were returned by the agent's tools; every reported number is a retrieved value or one calculation step from two of them; rationale addresses the secondary limit
- **Decision: pass** (deterministic): allocated 150 + unallocated 0 = budget 150; all funded scopes are the case's eligible scopes; scope caps and binding ad limits respected; every funded line has confirmed outcomes and meets invalid_campaign_code_rate <= 10%; 1 request-text constraints respected: stated_amount; plan matches the reference ranking for cost_per_outcome
- Model-judged (semantic): not judged.

### case_330: PASS · quality 100 · completeness 100

- Steps: get_request → get_brief → get_scopes → get_ab_tests → query_performance×2 → inspect_creative×2 → set_constraints → run_allocator → query_performance×2 → plan submitted by model
- **Evidence: pass** (deterministic): brief for campaign_04 was retrieved; 9 evidence references; all cited ids exist in the data; all cited records belong to this case or its campaign's peer benchmarks; all dated citations are on or before 2026-12-10; no record after the cutoff was retrieved; all 2 eligible scopes reviewed; every funded line cites its own delivery records; deliveries named in the request were retrieved
- **Reasoning: pass** (deterministic): 3 decision metrics match an independent recomputation at the cutoff; every funded line has a decision metric; no element credited from a multi-change comparison; all completed comparisons were analyzed; 2 creative recommendations backed by retrieved evidence; all 11 cited ids were returned by the agent's tools; every reported number is a retrieved value or one calculation step from two of them; ra
- **Decision: pass** (deterministic): allocated 102 + unallocated 33 = budget 135; all funded scopes are the case's eligible scopes; scope caps and binding ad limits respected; every funded line has confirmed outcomes and meets rejected_eligible_area_claim_rate <= 8%; plan matches the reference ranking for cost_per_outcome
- Model-judged (semantic): not judged.

### case_331: PASS · quality 100 · completeness 100

- Steps: get_request → get_brief → get_scopes → get_ab_tests → query_performance×3 → inspect_creative → set_constraints → run_allocator → query_performance → inspect_creative → query_performance → plan submitted by model after one verifier retry
- **Evidence: pass** (deterministic): brief for campaign_19 was retrieved; 8 evidence references; all cited ids exist in the data; all cited records belong to this case or its campaign's peer benchmarks; all dated citations are on or before 2026-11-21; no record after the cutoff was retrieved; all 1 eligible scopes reviewed; every funded line cites its own delivery records; deliveries named in the request were retrieved
- **Reasoning: pass** (deterministic): 2 decision metrics match an independent recomputation at the cutoff; every funded line has a decision metric; no element credited from a multi-change comparison; all completed comparisons were analyzed; proposed tests name their arms, what is held fixed and a decision rule; 1 creative recommendations backed by retrieved evidence; all 9 cited ids were returned by the agent's tools; every reported n
- **Decision: pass** (deterministic): allocated 120 + unallocated 0 = budget 120; all funded scopes are the case's eligible scopes; scope caps and binding ad limits respected; every funded line has confirmed outcomes and meets first_order_delivery_failure_rate <= 10%; all 1 accepted constraints quote the request or a current limit note; 1 case constraints respected; plan matches the reference ranking for cost_per_outcome
- Model-judged (semantic): not judged.

### case_332: PASS · quality 100 · completeness 100

- Steps: get_request → get_brief → get_scopes → get_ab_tests → query_performance×2 → inspect_creative×2 → set_constraints → run_allocator → query_performance×4 → plan submitted by model after one verifier retry
- **Evidence: pass** (deterministic): brief for campaign_10 was retrieved; 10 evidence references; all cited ids exist in the data; all cited records belong to this case or its campaign's peer benchmarks; all dated citations are on or before 2026-08-19; no record after the cutoff was retrieved; all 2 eligible scopes reviewed; every funded line cites its own delivery records; deliveries named in the request were retrieved
- **Reasoning: pass** (deterministic): 2 decision metrics match an independent recomputation at the cutoff; every funded line has a decision metric; no element credited from a multi-change comparison; all completed comparisons were analyzed; proposed tests name their arms, what is held fixed and a decision rule; 1 creative recommendations backed by retrieved evidence; all 11 cited ids were returned by the agent's tools; every reported 
- **Decision: pass** (deterministic): allocated 105 + unallocated 15 = budget 120; all funded scopes are the case's eligible scopes; scope caps and binding ad limits respected; every funded line has confirmed outcomes and meets failed_guide_delivery_rate <= 8%; 2 request-text constraints respected: shared_cap, stated_amount; all 1 accepted constraints quote the request or a current limit note; 1 case constraints respected; plan depart
- Model-judged (semantic): not judged.

### case_333: PASS · quality 100 · completeness 100

- Steps: get_request → get_brief → get_scopes → get_ab_tests → query_performance×2 → inspect_creative×2 → set_constraints → run_allocator → query_performance×2 → plan submitted by model
- **Evidence: pass** (deterministic): brief for campaign_16 was retrieved; 12 evidence references; all cited ids exist in the data; all cited records belong to this case or its campaign's peer benchmarks; all dated citations are on or before 2026-05-19; no record after the cutoff was retrieved; all 2 eligible scopes reviewed; every funded line cites its own delivery records; deliveries named in the request were retrieved
- **Reasoning: pass** (deterministic): 2 decision metrics match an independent recomputation at the cutoff; every funded line has a decision metric; no element credited from a multi-change comparison; all completed comparisons were analyzed; proposed tests name their arms, what is held fixed and a decision rule; 1 creative recommendations backed by retrieved evidence; all 13 cited ids were returned by the agent's tools; every reported 
- **Decision: pass** (deterministic): allocated 135 + unallocated 15 = budget 150; all funded scopes are the case's eligible scopes; scope caps and binding ad limits respected; every funded line has confirmed outcomes and meets invalid_campaign_code_rate <= 10%; 2 request-text constraints respected: shared_cap, stated_amount; all 2 accepted constraints quote the request or a current limit note; 2 case constraints respected; plan depar
- Model-judged (semantic): not judged.

### case_334: PASS · quality 100 · completeness 100

- Steps: get_request → get_brief → get_scopes → get_ab_tests → query_performance×5 → set_constraints → run_allocator → query_performance×2 → plan submitted by model
- **Evidence: pass** (deterministic): brief for campaign_04 was retrieved; 6 evidence references; all cited ids exist in the data; all cited records belong to this case or its campaign's peer benchmarks; all dated citations are on or before 2026-12-10; no record after the cutoff was retrieved; all 2 eligible scopes reviewed; every funded line cites its own delivery records; deliveries named in the request were retrieved
- **Reasoning: pass** (deterministic): 3 decision metrics match an independent recomputation at the cutoff; every funded line has a decision metric; no element credited from a multi-change comparison; all completed comparisons were analyzed; all 6 cited ids were returned by the agent's tools; every reported number is a retrieved value or one calculation step from two of them; rationale addresses the secondary limit
- **Decision: pass** (deterministic): allocated 102 + unallocated 33 = budget 135; all funded scopes are the case's eligible scopes; scope caps and binding ad limits respected; every funded line has confirmed outcomes and meets rejected_eligible_area_claim_rate <= 8%; plan matches the reference ranking for cost_per_outcome
- Model-judged (semantic): not judged.

### case_335: PASS · quality 100 · completeness 100

- Steps: get_request → get_brief → get_scopes → get_ab_tests → query_performance×2 → set_constraints → run_allocator → query_performance×2 → plan submitted by model
- **Evidence: pass** (deterministic): brief for campaign_07 was retrieved; 7 evidence references; all cited ids exist in the data; all cited records belong to this case or its campaign's peer benchmarks; all dated citations are on or before 2026-05-14; no record after the cutoff was retrieved; all 2 eligible scopes reviewed; every funded line cites its own delivery records; deliveries named in the request were retrieved
- **Reasoning: pass** (deterministic): 2 decision metrics match an independent recomputation at the cutoff; every funded line has a decision metric; no element credited from a multi-change comparison; all completed comparisons were analyzed; all 7 cited ids were returned by the agent's tools; every reported number is a retrieved value or one calculation step from two of them; rationale addresses the secondary limit
- **Decision: pass** (deterministic): allocated 75 + unallocated 75 = budget 150; all funded scopes are the case's eligible scopes; scope caps and binding ad limits respected; every funded line has confirmed outcomes and meets eligible_case_return_rate <= 10%; plan matches the reference ranking for cost_per_outcome
- Model-judged (semantic): not judged.

### case_336: PASS · quality 100 · completeness 100

- Steps: get_request → get_brief → get_scopes → get_ab_tests → query_performance×2 → set_constraints → run_allocator → query_performance×2 → plan submitted by model after one verifier retry
- **Evidence: pass** (deterministic): brief for campaign_14 was retrieved; 9 evidence references; all cited ids exist in the data; all cited records belong to this case or its campaign's peer benchmarks; all dated citations are on or before 2026-09-19; no record after the cutoff was retrieved; all 1 eligible scopes reviewed; every funded line cites its own delivery records; deliveries named in the request were retrieved
- **Reasoning: pass** (deterministic): 2 decision metrics match an independent recomputation at the cutoff; every funded line has a decision metric; no element credited from a multi-change comparison; all completed comparisons were analyzed; all 9 cited ids were returned by the agent's tools; every reported number is a retrieved value or one calculation step from two of them; rationale addresses the secondary limit
- **Decision: pass** (deterministic): allocated 140 + unallocated 0 = budget 140; all funded scopes are the case's eligible scopes; scope caps and binding ad limits respected; every funded line has confirmed outcomes and meets install_eligibility_rejection_rate <= 5%; all 1 accepted constraints quote the request or a current limit note; 1 case constraints respected; plan matches the reference ranking for cost_per_outcome
- Model-judged (semantic): not judged.

### case_337: PASS · quality 100 · completeness 100

- Steps: get_request → get_brief → get_scopes → get_ab_tests → query_performance×4 → inspect_creative×2 → set_constraints → run_allocator → query_performance → plan submitted by model
- **Evidence: pass** (deterministic): brief for campaign_05 was retrieved; 9 evidence references; all cited ids exist in the data; all cited records belong to this case or its campaign's peer benchmarks; all dated citations are on or before 2026-02-21; no record after the cutoff was retrieved; all 1 eligible scopes reviewed; every funded line cites its own delivery records; deliveries named in the request were retrieved
- **Reasoning: pass** (deterministic): 2 decision metrics match an independent recomputation at the cutoff; every funded line has a decision metric; 1 analyzed comparisons are the case's own and complete by the cutoff; no element credited from a multi-change comparison; all completed comparisons were analyzed; 1 creative recommendations backed by retrieved evidence; all 11 cited ids were returned by the agent's tools; every reported nu
- **Decision: pass** (deterministic): allocated 140 + unallocated 0 = budget 140; all funded scopes are the case's eligible scopes; scope caps and binding ad limits respected; every funded line has confirmed outcomes and meets failed_guide_delivery_rate <= 8%; plan matches the reference ranking for cost_per_outcome
- Model-judged (semantic): not judged.

### case_339: PASS · quality 100 · completeness 100

- Steps: get_request → get_brief → get_scopes → get_ab_tests → query_performance → inspect_creative×2 → query_performance×2 → run_allocator → query_performance → plan submitted by model
- **Evidence: pass** (deterministic): brief for campaign_11 was retrieved; 8 evidence references; all cited ids exist in the data; all cited records belong to this case or its campaign's peer benchmarks; all dated citations are on or before 2026-12-18; no record after the cutoff was retrieved; all 1 eligible scopes reviewed; every funded line cites its own delivery records; deliveries named in the request were retrieved
- **Reasoning: pass** (deterministic): 2 decision metrics match an independent recomputation at the cutoff; every funded line has a decision metric; no element credited from a multi-change comparison; all completed comparisons were analyzed; all 8 cited ids were returned by the agent's tools; every reported number is a retrieved value or one calculation step from two of them; rationale addresses the secondary limit
- **Decision: pass** (deterministic): allocated 125 + unallocated 0 = budget 125; all funded scopes are the case's eligible scopes; scope caps and binding ad limits respected; every funded line has confirmed outcomes and meets late_gift_delivery_rate <= 8%; 1 request-text constraints respected: stated_amount; plan matches the reference ranking for net_value
- Model-judged (semantic): not judged.

### case_340: PASS · quality 100 · completeness 100

- Steps: get_request → get_brief → get_scopes → get_ab_tests → query_performance×3 → set_constraints → run_allocator → query_performance×2 → plan submitted by model
- **Evidence: pass** (deterministic): brief for campaign_24 was retrieved; 6 evidence references; all cited ids exist in the data; all cited records belong to this case or its campaign's peer benchmarks; all dated citations are on or before 2026-02-07; no record after the cutoff was retrieved; all 2 eligible scopes reviewed; every funded line cites its own delivery records; deliveries named in the request were retrieved
- **Reasoning: pass** (deterministic): 4 decision metrics match an independent recomputation at the cutoff; every funded line has a decision metric; no element credited from a multi-change comparison; all completed comparisons were analyzed; all 6 cited ids were returned by the agent's tools; every reported number is a retrieved value or one calculation step from two of them; rationale addresses the secondary limit
- **Decision: pass** (deterministic): allocated 145 + unallocated 0 = budget 145; all funded scopes are the case's eligible scopes; scope caps and binding ad limits respected; every funded line has confirmed outcomes and meets post_publish_verification_failure_rate <= 10%; plan matches the reference ranking for cost_per_outcome
- Model-judged (semantic): not judged.

### case_342: PASS · quality 100 · completeness 100

- Steps: get_request → get_brief → get_scopes → get_ab_tests → query_performance×5 → set_constraints → run_allocator → query_performance×2 → plan submitted by model
- **Evidence: pass** (deterministic): brief for campaign_22 was retrieved; 7 evidence references; all cited ids exist in the data; all cited records belong to this case or its campaign's peer benchmarks; all dated citations are on or before 2026-07-25; no record after the cutoff was retrieved; all 2 eligible scopes reviewed; every funded line cites its own delivery records; deliveries named in the request were retrieved
- **Reasoning: pass** (deterministic): 4 decision metrics match an independent recomputation at the cutoff; every funded line has a decision metric; no element credited from a multi-change comparison; all completed comparisons were analyzed; all 7 cited ids were returned by the agent's tools; every reported number is a retrieved value or one calculation step from two of them; rationale addresses the secondary limit
- **Decision: pass** (deterministic): allocated 135 + unallocated 0 = budget 135; all funded scopes are the case's eligible scopes; scope caps and binding ad limits respected; every funded line has confirmed outcomes and meets paid_pickup_cancellation_rate <= 8%; plan matches the reference ranking for cost_per_outcome
- Model-judged (semantic): not judged.

### case_343: PASS · quality 100 · completeness 100

- Steps: get_request → get_brief → get_scopes → get_ab_tests → query_performance → query_performance(error)×2 → set_constraints → query_performance×2 → set_constraints → run_allocator → query_performance → plan submitted by model
- **Evidence: pass** (deterministic): brief for campaign_18 was retrieved; 10 evidence references; all cited ids exist in the data; all cited records belong to this case or its campaign's peer benchmarks; all dated citations are on or before 2026-07-03; no record after the cutoff was retrieved; all 1 eligible scopes reviewed; every funded line cites its own delivery records; deliveries named in the request were retrieved
- **Reasoning: pass** (deterministic): 2 decision metrics match an independent recomputation at the cutoff; every funded line has a decision metric; no element credited from a multi-change comparison; all completed comparisons were analyzed; all 10 cited ids were returned by the agent's tools; every reported number is a retrieved value or one calculation step from two of them; rationale addresses the secondary limit
- **Decision: pass** (deterministic): allocated 160 + unallocated 0 = budget 160; all funded scopes are the case's eligible scopes; scope caps and binding ad limits respected; every funded line has confirmed outcomes and meets substitution_rate <= 10%; 1 request-text constraints respected: at_most_one; all 5 accepted constraints quote the request or a current limit note; 5 case constraints respected; plan matches the reference ranking
- Model-judged (semantic): not judged.

### case_346: PASS · quality 100 · completeness 100

- Steps: get_request → get_brief → get_scopes → get_ab_tests → query_performance×2 → set_constraints → run_allocator → query_performance → plan submitted by model
- **Evidence: pass** (deterministic): brief for campaign_20 was retrieved; 10 evidence references; all cited ids exist in the data; all cited records belong to this case or its campaign's peer benchmarks; all dated citations are on or before 2026-09-25; no record after the cutoff was retrieved; all 1 eligible scopes reviewed; every funded line cites its own delivery records; deliveries named in the request were retrieved
- **Reasoning: pass** (deterministic): 2 decision metrics match an independent recomputation at the cutoff; every funded line has a decision metric; no element credited from a multi-change comparison; all completed comparisons were analyzed; all 10 cited ids were returned by the agent's tools; every reported number is a retrieved value or one calculation step from two of them; rationale addresses the secondary limit
- **Decision: pass** (deterministic): allocated 125 + unallocated 0 = budget 125; all funded scopes are the case's eligible scopes; scope caps and binding ad limits respected; every funded line has confirmed outcomes and meets eligible_air_monarch_iv_return_rate <= 10%; 1 request-text constraints respected: at_most_one; all 3 accepted constraints quote the request or a current limit note; 3 case constraints respected; plan matches the
- Model-judged (semantic): not judged.

### case_347: PASS · quality 100 · completeness 100

- Steps: get_request → get_brief → get_scopes → get_ab_tests → query_performance×2 → inspect_creative×3 → set_constraints → run_allocator → query_performance → plan submitted by model
- **Evidence: pass** (deterministic): brief for campaign_08 was retrieved; 11 evidence references; all cited ids exist in the data; all cited records belong to this case or its campaign's peer benchmarks; all dated citations are on or before 2026-11-07; no record after the cutoff was retrieved; all 1 eligible scopes reviewed; every funded line cites its own delivery records; deliveries named in the request were retrieved
- **Reasoning: pass** (deterministic): 2 decision metrics match an independent recomputation at the cutoff; every funded line has a decision metric; 1 analyzed comparisons are the case's own and complete by the cutoff; no element credited from a multi-change comparison; all completed comparisons were analyzed; 2 creative recommendations backed by retrieved evidence; all 14 cited ids were returned by the agent's tools; every reported nu
- **Decision: pass** (deterministic): allocated 155 + unallocated 0 = budget 155; all funded scopes are the case's eligible scopes; scope caps and binding ad limits respected; every funded line has confirmed outcomes and meets invalid_estimate_rate <= 8%; plan matches the reference ranking for cost_per_outcome
- Model-judged (semantic): not judged.

### case_348: PASS · quality 100 · completeness 100

- Steps: get_request → get_brief → get_scopes → get_ab_tests → query_performance → set_constraints → run_allocator → query_performance → plan submitted by model
- **Evidence: pass** (deterministic): brief for campaign_07 was retrieved; 8 evidence references; all cited ids exist in the data; all cited records belong to this case or its campaign's peer benchmarks; all dated citations are on or before 2026-05-13; no record after the cutoff was retrieved; all 1 eligible scopes reviewed; every funded line cites its own delivery records; deliveries named in the request were retrieved
- **Reasoning: pass** (deterministic): 2 decision metrics match an independent recomputation at the cutoff; every funded line has a decision metric; no element credited from a multi-change comparison; all completed comparisons were analyzed; all 8 cited ids were returned by the agent's tools; every reported number is a retrieved value or one calculation step from two of them; rationale addresses the secondary limit
- **Decision: pass** (deterministic): allocated 150 + unallocated 0 = budget 150; all funded scopes are the case's eligible scopes; scope caps and binding ad limits respected; every funded line has confirmed outcomes and meets eligible_case_return_rate <= 10%; 1 request-text constraints respected: stated_amount; all 1 accepted constraints quote the request or a current limit note; 1 case constraints respected; plan matches the referen
- Model-judged (semantic): not judged.

### case_349: PASS · quality 100 · completeness 100

- Steps: get_request → get_brief → get_scopes → get_ab_tests → query_performance → inspect_creative×2 → set_constraints → run_allocator → query_performance → plan submitted by model
- **Evidence: pass** (deterministic): brief for campaign_05 was retrieved; 8 evidence references; all cited ids exist in the data; all cited records belong to this case or its campaign's peer benchmarks; all dated citations are on or before 2026-02-20; no record after the cutoff was retrieved; all 1 eligible scopes reviewed; every funded line cites its own delivery records; deliveries named in the request were retrieved
- **Reasoning: pass** (deterministic): 2 decision metrics match an independent recomputation at the cutoff; every funded line has a decision metric; no element credited from a multi-change comparison; all completed comparisons were analyzed; all 8 cited ids were returned by the agent's tools; every reported number is a retrieved value or one calculation step from two of them; rationale addresses the secondary limit
- **Decision: pass** (deterministic): allocated 140 + unallocated 0 = budget 140; all funded scopes are the case's eligible scopes; scope caps and binding ad limits respected; every funded line has confirmed outcomes and meets intended_audience_share_of_delivered_guides >= 80%; plan matches the reference ranking for cost_per_outcome
- Model-judged (semantic): not judged.

### case_350: PASS · quality 100 · completeness 100

- Steps: get_request → get_brief → get_scopes → get_ab_tests → query_performance×2 → set_constraints → run_allocator → query_performance → plan submitted by model
- **Evidence: pass** (deterministic): brief for campaign_18 was retrieved; 7 evidence references; all cited ids exist in the data; all cited records belong to this case or its campaign's peer benchmarks; all dated citations are on or before 2026-07-05; no record after the cutoff was retrieved; all 1 eligible scopes reviewed; every funded line cites its own delivery records; deliveries named in the request were retrieved
- **Reasoning: pass** (deterministic): 2 decision metrics match an independent recomputation at the cutoff; every funded line has a decision metric; no element credited from a multi-change comparison; all completed comparisons were analyzed; all 7 cited ids were returned by the agent's tools; every reported number is a retrieved value or one calculation step from two of them; rationale addresses the secondary limit
- **Decision: pass** (deterministic): allocated 160 + unallocated 0 = budget 160; all funded scopes are the case's eligible scopes; scope caps and binding ad limits respected; every funded line has confirmed outcomes and meets substitution_rate <= 10%; all 1 accepted constraints quote the request or a current limit note; 1 case constraints respected; plan matches the reference ranking for cost_per_outcome
- Model-judged (semantic): not judged.

### case_351: PASS · quality 100 · completeness 100

- Steps: get_request → get_brief → get_scopes → get_ab_tests → query_performance×3 → set_constraints → run_allocator → query_performance → plan submitted by model
- **Evidence: pass** (deterministic): brief for campaign_08 was retrieved; 7 evidence references; all cited ids exist in the data; all cited records belong to this case or its campaign's peer benchmarks; all dated citations are on or before 2026-11-07; no record after the cutoff was retrieved; all 1 eligible scopes reviewed; every funded line cites its own delivery records; deliveries named in the request were retrieved
- **Reasoning: pass** (deterministic): 2 decision metrics match an independent recomputation at the cutoff; every funded line has a decision metric; no element credited from a multi-change comparison; all completed comparisons were analyzed; all 7 cited ids were returned by the agent's tools; every reported number is a retrieved value or one calculation step from two of them; rationale addresses the secondary limit
- **Decision: pass** (deterministic): allocated 155 + unallocated 0 = budget 155; all funded scopes are the case's eligible scopes; scope caps and binding ad limits respected; every funded line has confirmed outcomes and meets invalid_estimate_rate <= 8%; plan matches the reference ranking for cost_per_outcome
- Model-judged (semantic): not judged.

### case_352: PASS · quality 100 · completeness 100

- Steps: get_request → get_brief → get_scopes → get_ab_tests → query_performance×2 → set_constraints×2 → run_allocator → estimate_test_cost → query_performance×2 → inspect_creative → query_performance×2 → plan submitted by model after one verifier retry
- **Evidence: pass** (deterministic): brief for campaign_06 was retrieved; 10 evidence references; all cited ids exist in the data; all cited records belong to this case or its campaign's peer benchmarks; all dated citations are on or before 2026-03-11; no record after the cutoff was retrieved; all 2 eligible scopes reviewed; every funded line cites its own delivery records; deliveries named in the request were retrieved
- **Reasoning: pass** (deterministic): 3 decision metrics match an independent recomputation at the cutoff; every funded line has a decision metric; no element credited from a multi-change comparison; all completed comparisons were analyzed; proposed test cost and timing check out against the request; proposed tests name their arms, what is held fixed and a decision rule; 1 creative recommendations backed by retrieved evidence; all 11 
- **Decision: pass** (deterministic): allocated 144 + unallocated 71 = budget 215; all funded scopes are the case's eligible scopes; scope caps and binding ad limits respected; every funded line has confirmed outcomes and meets number_transfer_failure_rate <= 10%; all 1 accepted constraints quote the request or a current limit note; 1 case constraints respected; plan matches the reference ranking for cost_per_outcome
- Model-judged (semantic): not judged.

### case_353: PASS · quality 100 · completeness 100

- Steps: get_request → get_brief → get_scopes → get_ab_tests → query_performance×5 → inspect_creative×2 → query_performance → set_constraints → run_allocator → query_performance×4 → plan submitted by model after one verifier retry
- **Evidence: pass** (deterministic): brief for campaign_23 was retrieved; 11 evidence references; all cited ids exist in the data; all cited records belong to this case or its campaign's peer benchmarks; all dated citations are on or before 2026-10-22; no record after the cutoff was retrieved; all 2 eligible scopes reviewed; every funded line cites its own delivery records; deliveries named in the request were retrieved
- **Reasoning: pass** (deterministic): 3 decision metrics match an independent recomputation at the cutoff; every funded line has a decision metric; no element credited from a multi-change comparison; all completed comparisons were analyzed; 2 creative recommendations backed by retrieved evidence; all 13 cited ids were returned by the agent's tools; every reported number is a retrieved value or one calculation step from two of them; ra
- **Decision: pass** (deterministic): allocated 105 + unallocated 35 = budget 140; all funded scopes are the case's eligible scopes; scope caps and binding ad limits respected; every funded line has confirmed outcomes and meets live_mode_misrouting_rate <= 2%; all 1 accepted constraints quote the request or a current limit note; 1 case constraints respected; plan matches the reference ranking for cost_per_outcome
- Model-judged (semantic): not judged.

### case_354: PASS · quality 100 · completeness 100

- Steps: get_request → get_brief → get_scopes → get_ab_tests → query_performance×2 → set_constraints → run_allocator → query_performance×2 → plan submitted by model after one verifier retry
- **Evidence: pass** (deterministic): brief for campaign_12 was retrieved; 6 evidence references; all cited ids exist in the data; all cited records belong to this case or its campaign's peer benchmarks; all dated citations are on or before 2026-01-17; no record after the cutoff was retrieved; all 1 eligible scopes reviewed; every funded line cites its own delivery records; deliveries named in the request were retrieved
- **Reasoning: pass** (deterministic): 2 decision metrics match an independent recomputation at the cutoff; every funded line has a decision metric; no element credited from a multi-change comparison; all completed comparisons were analyzed; all 6 cited ids were returned by the agent's tools; every reported number is a retrieved value or one calculation step from two of them; rationale addresses the secondary limit
- **Decision: pass** (deterministic): allocated 130 + unallocated 0 = budget 130; all funded scopes are the case's eligible scopes; scope caps and binding ad limits respected; every funded line has confirmed outcomes and meets qualified_demo_no_show_rate <= 20%; all 1 accepted constraints quote the request or a current limit note; 1 case constraints respected; plan matches the reference ranking for cost_per_outcome
- Model-judged (semantic): not judged.

### case_355: PASS · quality 100 · completeness 100

- Steps: get_request → get_brief → get_scopes → get_ab_tests → query_performance → inspect_creative×2 → query_performance×3 → set_constraints → run_allocator → query_performance → plan submitted by model
- **Evidence: pass** (deterministic): brief for campaign_30 was retrieved; 11 evidence references; all cited ids exist in the data; all cited records belong to this case or its campaign's peer benchmarks; all dated citations are on or before 2026-11-14; no record after the cutoff was retrieved; all 1 eligible scopes reviewed; every funded line cites its own delivery records; deliveries named in the request were retrieved
- **Reasoning: pass** (deterministic): 2 decision metrics match an independent recomputation at the cutoff; every funded line has a decision metric; 1 analyzed comparisons are the case's own and complete by the cutoff; no element credited from a multi-change comparison; all completed comparisons were analyzed; 1 creative recommendations backed by retrieved evidence; all 13 cited ids were returned by the agent's tools; every reported nu
- **Decision: pass** (deterministic): allocated 130 + unallocated 0 = budget 130; all funded scopes are the case's eligible scopes; scope caps and binding ad limits respected; every funded line has confirmed outcomes and meets workflow_verification_failure_rate <= 12%; plan matches the reference ranking for cost_per_outcome
- Model-judged (semantic): not judged.

### case_358: PASS · quality 100 · completeness 100

- Steps: get_request → get_brief → get_scopes → get_ab_tests → query_performance → inspect_creative×2 → set_constraints → run_allocator → query_performance×2 → plan submitted by model after one verifier retry
- **Evidence: pass** (deterministic): brief for campaign_30 was retrieved; 6 evidence references; all cited ids exist in the data; all cited records belong to this case or its campaign's peer benchmarks; all dated citations are on or before 2026-11-13; no record after the cutoff was retrieved; all 1 eligible scopes reviewed; every funded line cites its own delivery records; deliveries named in the request were retrieved
- **Reasoning: pass** (deterministic): 2 decision metrics match an independent recomputation at the cutoff; every funded line has a decision metric; no element credited from a multi-change comparison; all completed comparisons were analyzed; 1 creative recommendations backed by retrieved evidence; all 7 cited ids were returned by the agent's tools; every reported number is a retrieved value or one calculation step from two of them; rat
- **Decision: pass** (deterministic): allocated 130 + unallocated 0 = budget 130; all funded scopes are the case's eligible scopes; scope caps and binding ad limits respected; every funded line has confirmed outcomes and meets correct_practice_org_share_of_workflow_starts >= 82%; plan matches the reference ranking for cost_per_outcome
- Model-judged (semantic): not judged.

### case_359: PASS · quality 100 · completeness 100

- Steps: get_request → get_brief → get_scopes → get_ab_tests → query_performance×3 → inspect_creative×3 → set_constraints → run_allocator → query_performance → plan submitted by model
- **Evidence: pass** (deterministic): brief for campaign_25 was retrieved; 9 evidence references; all cited ids exist in the data; all cited records belong to this case or its campaign's peer benchmarks; all dated citations are on or before 2026-07-18; no record after the cutoff was retrieved; all 1 eligible scopes reviewed; every funded line cites its own delivery records; deliveries named in the request were retrieved
- **Reasoning: pass** (deterministic): 2 decision metrics match an independent recomputation at the cutoff; every funded line has a decision metric; no element credited from a multi-change comparison; all completed comparisons were analyzed; proposed tests name their arms, what is held fixed and a decision rule; 1 creative recommendations backed by retrieved evidence; all 10 cited ids were returned by the agent's tools; every reported 
- **Decision: pass** (deterministic): allocated 150 + unallocated 0 = budget 150; all funded scopes are the case's eligible scopes; scope caps and binding ad limits respected; every funded line has confirmed outcomes and meets eligible_soundgear_clips_return_rate <= 10%; all 1 accepted constraints quote the request or a current limit note; 1 case constraints respected; plan matches the reference ranking for cost_per_outcome
- Model-judged (semantic): not judged.

### case_360: PASS · quality 100 · completeness 100

- Steps: get_request → get_brief → get_scopes → get_ab_tests → query_performance×2 → set_constraints → run_allocator → query_performance → plan submitted by model
- **Evidence: pass** (deterministic): brief for campaign_15 was retrieved; 7 evidence references; all cited ids exist in the data; all cited records belong to this case or its campaign's peer benchmarks; all dated citations are on or before 2026-12-20; no record after the cutoff was retrieved; all 1 eligible scopes reviewed; every funded line cites its own delivery records; deliveries named in the request were retrieved
- **Reasoning: pass** (deterministic): 2 decision metrics match an independent recomputation at the cutoff; every funded line has a decision metric; no element credited from a multi-change comparison; all completed comparisons were analyzed; all 7 cited ids were returned by the agent's tools; every reported number is a retrieved value or one calculation step from two of them; rationale addresses the secondary limit
- **Decision: pass** (deterministic): allocated 145 + unallocated 0 = budget 145; all funded scopes are the case's eligible scopes; scope caps and binding ad limits respected; every funded line has confirmed outcomes and meets stock_related_cancellation_rate <= 8%; 1 request-text constraints respected: stated_amount; all 1 accepted constraints quote the request or a current limit note; 1 case constraints respected; plan matches the re
- Model-judged (semantic): not judged.

### case_361: PASS · quality 100 · completeness 100

- Steps: get_request → get_brief → get_scopes → get_ab_tests → query_performance×2 → inspect_creative×2 → set_constraints → run_allocator → query_performance → plan submitted by model
- **Evidence: pass** (deterministic): brief for campaign_19 was retrieved; 9 evidence references; all cited ids exist in the data; all cited records belong to this case or its campaign's peer benchmarks; all dated citations are on or before 2026-11-21; no record after the cutoff was retrieved; all 1 eligible scopes reviewed; every funded line cites its own delivery records; deliveries named in the request were retrieved
- **Reasoning: pass** (deterministic): 2 decision metrics match an independent recomputation at the cutoff; every funded line has a decision metric; no element credited from a multi-change comparison; all completed comparisons were analyzed; 1 creative recommendations backed by retrieved evidence; all 10 cited ids were returned by the agent's tools; every reported number is a retrieved value or one calculation step from two of them; ra
- **Decision: pass** (deterministic): allocated 120 + unallocated 0 = budget 120; all funded scopes are the case's eligible scopes; scope caps and binding ad limits respected; every funded line has confirmed outcomes and meets first_order_delivery_failure_rate <= 10%; 1 request-text constraints respected: stated_amount; all 1 accepted constraints quote the request or a current limit note; 1 case constraints respected; plan matches the
- Model-judged (semantic): not judged.

### case_362: PASS · quality 100 · completeness 100

- Steps: get_request → get_brief → get_scopes → get_ab_tests → query_performance×3 → set_constraints → run_allocator → query_performance → plan submitted by model
- **Evidence: pass** (deterministic): brief for campaign_08 was retrieved; 10 evidence references; all cited ids exist in the data; all cited records belong to this case or its campaign's peer benchmarks; all dated citations are on or before 2026-11-07; no record after the cutoff was retrieved; all 1 eligible scopes reviewed; every funded line cites its own delivery records; deliveries named in the request were retrieved
- **Reasoning: pass** (deterministic): 2 decision metrics match an independent recomputation at the cutoff; every funded line has a decision metric; no element credited from a multi-change comparison; all completed comparisons were analyzed; all 10 cited ids were returned by the agent's tools; every reported number is a retrieved value or one calculation step from two of them; rationale addresses the secondary limit
- **Decision: pass** (deterministic): allocated 155 + unallocated 0 = budget 155; all funded scopes are the case's eligible scopes; scope caps and binding ad limits respected; every funded line has confirmed outcomes and meets invalid_estimate_rate <= 8%; plan matches the reference ranking for cost_per_outcome
- Model-judged (semantic): not judged.

### case_364: PASS · quality 100 · completeness 100

- Steps: get_request → get_brief → get_scopes → get_ab_tests → query_performance×4 → set_constraints → run_allocator → query_performance → plan submitted by model
- **Evidence: pass** (deterministic): brief for campaign_26 was retrieved; 8 evidence references; all cited ids exist in the data; all cited records belong to this case or its campaign's peer benchmarks; all dated citations are on or before 2026-06-21; no record after the cutoff was retrieved; all 1 eligible scopes reviewed; every funded line cites its own delivery records; deliveries named in the request were retrieved
- **Reasoning: pass** (deterministic): 2 decision metrics match an independent recomputation at the cutoff; every funded line has a decision metric; no element credited from a multi-change comparison; all completed comparisons were analyzed; all 8 cited ids were returned by the agent's tools; every reported number is a retrieved value or one calculation step from two of them; rationale addresses the secondary limit
- **Decision: pass** (deterministic): allocated 155 + unallocated 0 = budget 155; all funded scopes are the case's eligible scopes; scope caps and binding ad limits respected; every funded line has confirmed outcomes and meets coastal_collection_return_rate <= 8%; all 1 accepted constraints quote the request or a current limit note; 1 case constraints respected; plan matches the reference ranking for net_value
- Model-judged (semantic): not judged.

### case_365: PASS · quality 100 · completeness 100

- Steps: get_request → get_brief → get_scopes → get_ab_tests → query_performance×2 → run_allocator → query_performance×2 → plan submitted by model
- **Evidence: pass** (deterministic): brief for campaign_27 was retrieved; 10 evidence references; all cited ids exist in the data; all cited records belong to this case or its campaign's peer benchmarks; all dated citations are on or before 2026-05-06; no record after the cutoff was retrieved; all 2 eligible scopes reviewed; every funded line cites its own delivery records; deliveries named in the request were retrieved
- **Reasoning: pass** (deterministic): 2 decision metrics match an independent recomputation at the cutoff; every funded line has a decision metric; no element credited from a multi-change comparison; all completed comparisons were analyzed; all 10 cited ids were returned by the agent's tools; every reported number is a retrieved value or one calculation step from two of them; rationale addresses the secondary limit
- **Decision: pass** (deterministic): allocated 160 + unallocated 0 = budget 160; all funded scopes are the case's eligible scopes; scope caps and binding ad limits respected; every funded line has confirmed outcomes and meets featured_bar_substitution_rate <= 10%; plan matches the reference ranking for cost_per_outcome
- Model-judged (semantic): not judged.

### case_366: PASS · quality 100 · completeness 100

- Steps: get_request → get_brief → get_scopes → get_ab_tests → query_performance → inspect_creative×2 → set_constraints → run_allocator → query_performance×2 → plan submitted by model after one verifier retry
- **Evidence: pass** (deterministic): brief for campaign_06 was retrieved; 10 evidence references; all cited ids exist in the data; all cited records belong to this case or its campaign's peer benchmarks; all dated citations are on or before 2026-03-11; no record after the cutoff was retrieved; all 1 eligible scopes reviewed; every funded line cites its own delivery records; deliveries named in the request were retrieved
- **Reasoning: pass** (deterministic): 2 decision metrics match an independent recomputation at the cutoff; every funded line has a decision metric; no element credited from a multi-change comparison; all completed comparisons were analyzed; proposed tests name their arms, what is held fixed and a decision rule; 1 creative recommendations backed by retrieved evidence; all 11 cited ids were returned by the agent's tools; every reported 
- **Decision: pass** (deterministic): allocated 72 + unallocated 73 = budget 145; all funded scopes are the case's eligible scopes; scope caps and binding ad limits respected; every funded line has confirmed outcomes and meets number_transfer_failure_rate <= 10%; all 1 accepted constraints quote the request or a current limit note; 1 case constraints respected; plan matches the reference ranking for cost_per_outcome
- Model-judged (semantic): not judged.

### case_367: PASS · quality 100 · completeness 100

- Steps: get_request → get_brief → get_scopes → get_ab_tests → query_performance×6 → set_constraints → run_allocator → query_performance×2 → plan submitted by model
- **Evidence: pass** (deterministic): brief for campaign_03 was retrieved; 9 evidence references; all cited ids exist in the data; all cited records belong to this case or its campaign's peer benchmarks; all dated citations are on or before 2026-06-03; no record after the cutoff was retrieved; all 2 eligible scopes reviewed; every funded line cites its own delivery records; deliveries named in the request were retrieved
- **Reasoning: pass** (deterministic): 2 decision metrics match an independent recomputation at the cutoff; every funded line has a decision metric; no element credited from a multi-change comparison; all completed comparisons were analyzed; all 9 cited ids were returned by the agent's tools; every reported number is a retrieved value or one calculation step from two of them; rationale addresses the secondary limit
- **Decision: pass** (deterministic): allocated 65 + unallocated 65 = budget 130; all funded scopes are the case's eligible scopes; scope caps and binding ad limits respected; every funded line has confirmed outcomes and meets seven_day_uninstall_rate <= 10%; all 2 accepted constraints quote the request or a current limit note; 2 case constraints respected; plan matches the reference ranking for cost_per_outcome
- Model-judged (semantic): not judged.

### case_370: PASS · quality 100 · completeness 100

- Steps: get_request → get_brief → get_scopes → get_ab_tests → query_performance×2 → set_constraints → run_allocator → query_performance×2 → plan submitted by model
- **Evidence: pass** (deterministic): brief for campaign_09 was retrieved; 6 evidence references; all cited ids exist in the data; all cited records belong to this case or its campaign's peer benchmarks; all dated citations are on or before 2026-03-25; no record after the cutoff was retrieved; all 2 eligible scopes reviewed; every funded line cites its own delivery records; deliveries named in the request were retrieved
- **Reasoning: pass** (deterministic): 2 decision metrics match an independent recomputation at the cutoff; every funded line has a decision metric; no element credited from a multi-change comparison; all completed comparisons were analyzed; all 6 cited ids were returned by the agent's tools; every reported number is a retrieved value or one calculation step from two of them; rationale addresses the secondary limit
- **Decision: pass** (deterministic): allocated 80 + unallocated 80 = budget 160; all funded scopes are the case's eligible scopes; scope caps and binding ad limits respected; every funded line has confirmed outcomes and meets eligible_fold8_return_rate <= 10%; plan matches the reference ranking for cost_per_outcome
- Model-judged (semantic): not judged.

### case_371: PASS · quality 100 · completeness 100

- Steps: get_request → get_brief → get_scopes → get_ab_tests → query_performance×3 → inspect_creative → set_constraints → run_allocator → query_performance → inspect_creative → query_performance → plan submitted by model after one verifier retry
- **Evidence: pass** (deterministic): brief for campaign_17 was retrieved; 16 evidence references; all cited ids exist in the data; all cited records belong to this case or its campaign's peer benchmarks; all dated citations are on or before 2026-04-26; no record after the cutoff was retrieved; all 1 eligible scopes reviewed; every funded line cites its own delivery records; deliveries named in the request were retrieved
- **Reasoning: pass** (deterministic): 2 decision metrics match an independent recomputation at the cutoff; every funded line has a decision metric; no element credited from a multi-change comparison; all completed comparisons were analyzed; proposed tests name their arms, what is held fixed and a decision rule; 1 creative recommendations backed by retrieved evidence; all 17 cited ids were returned by the agent's tools; every reported 
- **Decision: pass** (deterministic): allocated 155 + unallocated 0 = budget 155; all funded scopes are the case's eligible scopes; scope caps and binding ad limits respected; every funded line has confirmed outcomes and meets dealer_no_show_rate <= 18%; all 1 accepted constraints quote the request or a current limit note; 1 case constraints respected; plan matches the reference ranking for cost_per_outcome
- Model-judged (semantic): not judged.

### case_372: PASS · quality 100 · completeness 100

- Steps: get_request → get_brief → get_scopes → get_ab_tests → query_performance×3 → set_constraints → run_allocator → query_performance → plan submitted by model
- **Evidence: pass** (deterministic): brief for campaign_25 was retrieved; 7 evidence references; all cited ids exist in the data; all cited records belong to this case or its campaign's peer benchmarks; all dated citations are on or before 2026-07-17; no record after the cutoff was retrieved; all 1 eligible scopes reviewed; every funded line cites its own delivery records; deliveries named in the request were retrieved
- **Reasoning: pass** (deterministic): 2 decision metrics match an independent recomputation at the cutoff; every funded line has a decision metric; no element credited from a multi-change comparison; all completed comparisons were analyzed; all 7 cited ids were returned by the agent's tools; every reported number is a retrieved value or one calculation step from two of them; rationale addresses the secondary limit
- **Decision: pass** (deterministic): allocated 150 + unallocated 0 = budget 150; all funded scopes are the case's eligible scopes; scope caps and binding ad limits respected; every funded line has confirmed outcomes and meets eligible_soundgear_clips_return_rate <= 10%; plan matches the reference ranking for cost_per_outcome
- Model-judged (semantic): not judged.

### case_374: PASS · quality 100 · completeness 100

- Steps: get_request → get_brief → get_scopes → get_ab_tests → query_performance×2 → inspect_creative×2 → set_constraints → run_allocator → estimate_test_cost → query_performance×2 → plan submitted by model
- **Evidence: pass** (deterministic): brief for campaign_07 was retrieved; 13 evidence references; all cited ids exist in the data; all cited records belong to this case or its campaign's peer benchmarks; all dated citations are on or before 2026-05-13; no record after the cutoff was retrieved; all 2 eligible scopes reviewed; every funded line cites its own delivery records; deliveries named in the request were retrieved
- **Reasoning: pass** (deterministic): 3 decision metrics match an independent recomputation at the cutoff; every funded line has a decision metric; no element credited from a multi-change comparison; all completed comparisons were analyzed; proposed test cost and timing check out against the request; proposed tests name their arms, what is held fixed and a decision rule; 1 creative recommendations backed by retrieved evidence; all 14 
- **Decision: pass** (deterministic): allocated 88 + unallocated 119 = budget 207; all funded scopes are the case's eligible scopes; scope caps and binding ad limits respected; every funded line has confirmed outcomes and meets eligible_case_return_rate <= 10%; all 1 accepted constraints quote the request or a current limit note; 1 case constraints respected; plan departs from the unconstrained reference because of c1:ad_cap, excluded
- Model-judged (semantic): not judged.

### case_375: PASS · quality 100 · completeness 100

- Steps: get_request → get_brief → get_scopes → get_ab_tests → query_performance×2 → inspect_creative×2 → set_constraints → run_allocator → query_performance×2 → plan submitted by model
- **Evidence: pass** (deterministic): brief for campaign_24 was retrieved; 13 evidence references; all cited ids exist in the data; all cited records belong to this case or its campaign's peer benchmarks; all dated citations are on or before 2026-02-04; no record after the cutoff was retrieved; all 2 eligible scopes reviewed; every funded line cites its own delivery records; deliveries named in the request were retrieved
- **Reasoning: pass** (deterministic): 2 decision metrics match an independent recomputation at the cutoff; every funded line has a decision metric; no element credited from a multi-change comparison; all completed comparisons were analyzed; proposed tests name their arms, what is held fixed and a decision rule; 1 creative recommendations backed by retrieved evidence; all 14 cited ids were returned by the agent's tools; every reported 
- **Decision: pass** (deterministic): allocated 130 + unallocated 15 = budget 145; all funded scopes are the case's eligible scopes; scope caps and binding ad limits respected; every funded line has confirmed outcomes and meets post_publish_verification_failure_rate <= 10%; 2 request-text constraints respected: shared_cap, stated_amount; all 2 accepted constraints quote the request or a current limit note; 2 case constraints respected
- Model-judged (semantic): not judged.

### case_376: PASS · quality 100 · completeness 100

- Steps: get_request → get_brief → get_scopes → get_ab_tests → query_performance×3 → inspect_creative×2 → get_video_segments×2 → set_constraints → run_allocator → query_performance×2 → plan submitted by model after one verifier retry
- **Evidence: pass** (deterministic): brief for campaign_23 was retrieved; 16 evidence references; all cited ids exist in the data; all cited records belong to this case or its campaign's peer benchmarks; all dated citations are on or before 2026-10-23; no record after the cutoff was retrieved; all 1 eligible scopes reviewed; every funded line cites its own delivery records; deliveries named in the request were retrieved
- **Reasoning: pass** (deterministic): 2 decision metrics match an independent recomputation at the cutoff; every funded line has a decision metric; 1 analyzed comparisons are the case's own and complete by the cutoff; no element credited from a multi-change comparison; all completed comparisons were analyzed; proposed tests name their arms, what is held fixed and a decision rule; 1 creative recommendations backed by retrieved evidence
- **Decision: pass** (deterministic): allocated 140 + unallocated 0 = budget 140; all funded scopes are the case's eligible scopes; scope caps and binding ad limits respected; every funded line has confirmed outcomes and meets live_mode_misrouting_rate <= 2%; all 1 accepted constraints quote the request or a current limit note; 1 case constraints respected; plan matches the reference ranking for cost_per_outcome
- Model-judged (semantic): not judged.

### case_377: PASS · quality 100 · completeness 100

- Steps: get_request → get_brief → get_scopes → get_ab_tests → query_performance×3 → inspect_creative×3 → set_constraints → run_allocator → query_performance → plan submitted by model
- **Evidence: pass** (deterministic): brief for campaign_03 was retrieved; 9 evidence references; all cited ids exist in the data; all cited records belong to this case or its campaign's peer benchmarks; all dated citations are on or before 2026-06-06; no record after the cutoff was retrieved; all 1 eligible scopes reviewed; every funded line cites its own delivery records; deliveries named in the request were retrieved
- **Reasoning: pass** (deterministic): 2 decision metrics match an independent recomputation at the cutoff; every funded line has a decision metric; no element credited from a multi-change comparison; all completed comparisons were analyzed; proposed tests name their arms, what is held fixed and a decision rule; 1 creative recommendations backed by retrieved evidence; all 10 cited ids were returned by the agent's tools; every reported 
- **Decision: pass** (deterministic): allocated 130 + unallocated 0 = budget 130; all funded scopes are the case's eligible scopes; scope caps and binding ad limits respected; every funded line has confirmed outcomes and meets seven_day_uninstall_rate <= 10%; all 1 accepted constraints quote the request or a current limit note; 1 case constraints respected; plan matches the reference ranking for cost_per_outcome
- Model-judged (semantic): not judged.

### case_378: PASS · quality 100 · completeness 100

- Steps: get_request → get_brief → get_scopes → get_ab_tests → query_performance×4 → inspect_creative×2 → set_constraints → calculate×3 → run_allocator → query_performance → plan submitted by model
- **Evidence: pass** (deterministic): brief for campaign_22 was retrieved; 10 evidence references; all cited ids exist in the data; all cited records belong to this case or its campaign's peer benchmarks; all dated citations are on or before 2026-07-25; no record after the cutoff was retrieved; all 1 eligible scopes reviewed; every funded line cites its own delivery records; deliveries named in the request were retrieved
- **Reasoning: pass** (deterministic): 2 decision metrics match an independent recomputation at the cutoff; every funded line has a decision metric; 1 analyzed comparisons are the case's own and complete by the cutoff; no element credited from a multi-change comparison; all completed comparisons were analyzed; 1 creative recommendations backed by retrieved evidence; all 12 cited ids were returned by the agent's tools; every reported nu
- **Decision: pass** (deterministic): allocated 135 + unallocated 0 = budget 135; all funded scopes are the case's eligible scopes; scope caps and binding ad limits respected; every funded line has confirmed outcomes and meets paid_pickup_cancellation_rate <= 8%; plan matches the reference ranking for cost_per_outcome
- Model-judged (semantic): not judged.

### case_379: PASS · quality 100 · completeness 100

- Steps: get_request → get_brief → get_scopes → get_ab_tests → query_performance×3 → inspect_creative×2 → get_video_segments×2 → set_constraints×3 → run_allocator → query_performance → plan submitted by model
- **Evidence: pass** (deterministic): brief for campaign_29 was retrieved; 13 evidence references; all cited ids exist in the data; all cited records belong to this case or its campaign's peer benchmarks; all dated citations are on or before 2026-10-08; no record after the cutoff was retrieved; all 1 eligible scopes reviewed; every funded line cites its own delivery records; deliveries named in the request were retrieved
- **Reasoning: pass** (deterministic): 2 decision metrics match an independent recomputation at the cutoff; every funded line has a decision metric; 1 analyzed comparisons are the case's own and complete by the cutoff; no element credited from a multi-change comparison; all completed comparisons were analyzed; proposed tests name their arms, what is held fixed and a decision rule; 1 creative recommendations backed by retrieved evidence
- **Decision: pass** (deterministic): allocated 125 + unallocated 0 = budget 125; all funded scopes are the case's eligible scopes; scope caps and binding ad limits respected; every funded line has confirmed outcomes and meets first_exercise_test_failure_rate <= 12%; all 1 accepted constraints quote the request or a current limit note; 1 case constraints respected; plan matches the reference ranking for cost_per_outcome
- Model-judged (semantic): not judged.

### case_380: PASS · quality 100 · completeness 100

- Steps: get_request → get_brief → get_scopes → get_ab_tests → query_performance → query_performance(error)×2 → set_constraints → run_allocator → query_performance → plan submitted by model
- **Evidence: pass** (deterministic): brief for campaign_04 was retrieved; 6 evidence references; all cited ids exist in the data; all cited records belong to this case or its campaign's peer benchmarks; all dated citations are on or before 2026-12-11; no record after the cutoff was retrieved; all 1 eligible scopes reviewed; every funded line cites its own delivery records; deliveries named in the request were retrieved
- **Reasoning: pass** (deterministic): 2 decision metrics match an independent recomputation at the cutoff; every funded line has a decision metric; no element credited from a multi-change comparison; all completed comparisons were analyzed; all 6 cited ids were returned by the agent's tools; every reported number is a retrieved value or one calculation step from two of them; rationale addresses the secondary limit
- **Decision: pass** (deterministic): allocated 135 + unallocated 0 = budget 135; all funded scopes are the case's eligible scopes; scope caps and binding ad limits respected; every funded line has confirmed outcomes and meets approved_poster_share_of_qr_entries >= 85%; plan matches the reference ranking for cost_per_outcome
- Model-judged (semantic): not judged.

### case_382: PASS · quality 100 · completeness 100

- Steps: get_request → get_brief → get_scopes → get_ab_tests → query_performance×7 → set_constraints → run_allocator → query_performance → plan submitted by model
- **Evidence: pass** (deterministic): brief for campaign_23 was retrieved; 6 evidence references; all cited ids exist in the data; all cited records belong to this case or its campaign's peer benchmarks; all dated citations are on or before 2026-10-23; no record after the cutoff was retrieved; all 1 eligible scopes reviewed; every funded line cites its own delivery records; deliveries named in the request were retrieved
- **Reasoning: pass** (deterministic): 2 decision metrics match an independent recomputation at the cutoff; every funded line has a decision metric; no element credited from a multi-change comparison; all completed comparisons were analyzed; all 6 cited ids were returned by the agent's tools; every reported number is a retrieved value or one calculation step from two of them; rationale addresses the secondary limit
- **Decision: pass** (deterministic): allocated 140 + unallocated 0 = budget 140; all funded scopes are the case's eligible scopes; scope caps and binding ad limits respected; every funded line has confirmed outcomes and meets first_attempt_assigned_test_link_share >= 95%; all 2 accepted constraints quote the request or a current limit note; 2 case constraints respected; plan matches the reference ranking for cost_per_outcome
- Model-judged (semantic): not judged.

### case_383: PASS · quality 100 · completeness 100

- Steps: get_request → get_brief → get_scopes → get_ab_tests → query_performance×2 → inspect_creative×2 → set_constraints → run_allocator → query_performance×2 → plan submitted by model
- **Evidence: pass** (deterministic): brief for campaign_19 was retrieved; 10 evidence references; all cited ids exist in the data; all cited records belong to this case or its campaign's peer benchmarks; all dated citations are on or before 2026-11-17; no record after the cutoff was retrieved; all 2 eligible scopes reviewed; every funded line cites its own delivery records; deliveries named in the request were retrieved
- **Reasoning: pass** (deterministic): 2 decision metrics match an independent recomputation at the cutoff; every funded line has a decision metric; no element credited from a multi-change comparison; all completed comparisons were analyzed; proposed tests name their arms, what is held fixed and a decision rule; 1 creative recommendations backed by retrieved evidence; all 11 cited ids were returned by the agent's tools; every reported 
- **Decision: pass** (deterministic): allocated 120 + unallocated 0 = budget 120; all funded scopes are the case's eligible scopes; scope caps and binding ad limits respected; every funded line has confirmed outcomes and meets first_order_delivery_failure_rate <= 10%; 2 request-text constraints respected: shared_cap, stated_amount; all 4 accepted constraints quote the request or a current limit note; 4 case constraints respected; plan
- Model-judged (semantic): not judged.

### case_384: PASS · quality 100 · completeness 100

- Steps: get_request → get_brief → get_scopes → get_ab_tests → query_performance×3 → inspect_creative×3 → set_constraints → run_allocator → query_performance → plan submitted by model
- **Evidence: pass** (deterministic): brief for campaign_20 was retrieved; 7 evidence references; all cited ids exist in the data; all cited records belong to this case or its campaign's peer benchmarks; all dated citations are on or before 2026-09-27; no record after the cutoff was retrieved; all 1 eligible scopes reviewed; every funded line cites its own delivery records; deliveries named in the request were retrieved
- **Reasoning: pass** (deterministic): 2 decision metrics match an independent recomputation at the cutoff; every funded line has a decision metric; no element credited from a multi-change comparison; all completed comparisons were analyzed; proposed tests name their arms, what is held fixed and a decision rule; 1 creative recommendations backed by retrieved evidence; all 8 cited ids were returned by the agent's tools; every reported n
- **Decision: pass** (deterministic): allocated 125 + unallocated 0 = budget 125; all funded scopes are the case's eligible scopes; scope caps and binding ad limits respected; every funded line has confirmed outcomes and meets eligible_air_monarch_iv_return_rate <= 10%; all 1 accepted constraints quote the request or a current limit note; 1 case constraints respected; plan matches the reference ranking for cost_per_outcome
- Model-judged (semantic): not judged.

### case_385: PASS · quality 100 · completeness 100

- Steps: get_request → get_brief → get_scopes → get_ab_tests → query_performance×2 → set_constraints → run_allocator → query_performance×2 → plan submitted by model
- **Evidence: pass** (deterministic): brief for campaign_21 was retrieved; 12 evidence references; all cited ids exist in the data; all cited records belong to this case or its campaign's peer benchmarks; all dated citations are on or before 2026-10-15; no record after the cutoff was retrieved; all 2 eligible scopes reviewed; every funded line cites its own delivery records; deliveries named in the request were retrieved
- **Reasoning: pass** (deterministic): 2 decision metrics match an independent recomputation at the cutoff; every funded line has a decision metric; no element credited from a multi-change comparison; all completed comparisons were analyzed; all 12 cited ids were returned by the agent's tools; every reported number is a retrieved value or one calculation step from two of them; rationale addresses the secondary limit
- **Decision: pass** (deterministic): allocated 65 + unallocated 65 = budget 130; all funded scopes are the case's eligible scopes; scope caps and binding ad limits respected; every funded line has confirmed outcomes and meets seven_day_uninstall_rate <= 10%; all 2 accepted constraints quote the request or a current limit note; 2 case constraints respected; plan matches the reference ranking for cost_per_outcome
- Model-judged (semantic): not judged.

### case_386: PASS · quality 100 · completeness 100

- Steps: get_request → get_brief → get_scopes → get_ab_tests → query_performance×2 → inspect_creative×2 → set_constraints → run_allocator → query_performance×2 → plan submitted by model
- **Evidence: pass** (deterministic): brief for campaign_23 was retrieved; 9 evidence references; all cited ids exist in the data; all cited records belong to this case or its campaign's peer benchmarks; all dated citations are on or before 2026-10-21; no record after the cutoff was retrieved; all 2 eligible scopes reviewed; every funded line cites its own delivery records; deliveries named in the request were retrieved
- **Reasoning: pass** (deterministic): 2 decision metrics match an independent recomputation at the cutoff; every funded line has a decision metric; no element credited from a multi-change comparison; all completed comparisons were analyzed; proposed tests name their arms, what is held fixed and a decision rule; 1 creative recommendations backed by retrieved evidence; all 10 cited ids were returned by the agent's tools; every reported 
- **Decision: pass** (deterministic): allocated 140 + unallocated 0 = budget 140; all funded scopes are the case's eligible scopes; scope caps and binding ad limits respected; every funded line has confirmed outcomes and meets live_mode_misrouting_rate <= 2%; 2 request-text constraints respected: shared_cap, stated_amount; all 3 accepted constraints quote the request or a current limit note; 3 case constraints respected; plan matches 
- Model-judged (semantic): not judged.

### case_387: PASS · quality 100 · completeness 100

- Steps: get_request → get_brief → get_scopes → get_ab_tests → query_performance → set_constraints → run_allocator → query_performance → plan submitted by model
- **Evidence: pass** (deterministic): brief for campaign_18 was retrieved; 9 evidence references; all cited ids exist in the data; all cited records belong to this case or its campaign's peer benchmarks; all dated citations are on or before 2026-07-04; no record after the cutoff was retrieved; all 1 eligible scopes reviewed; every funded line cites its own delivery records; deliveries named in the request were retrieved
- **Reasoning: pass** (deterministic): 2 decision metrics match an independent recomputation at the cutoff; every funded line has a decision metric; no element credited from a multi-change comparison; all completed comparisons were analyzed; all 9 cited ids were returned by the agent's tools; every reported number is a retrieved value or one calculation step from two of them; rationale addresses the secondary limit
- **Decision: pass** (deterministic): allocated 160 + unallocated 0 = budget 160; all funded scopes are the case's eligible scopes; scope caps and binding ad limits respected; every funded line has confirmed outcomes and meets substitution_rate <= 10%; plan matches the reference ranking for cost_per_outcome
- Model-judged (semantic): not judged.

### case_388: PASS · quality 100 · completeness 100

- Steps: get_request → get_brief → get_scopes → get_ab_tests → query_performance×3 → inspect_creative×2 → set_constraints → run_allocator → query_performance → plan submitted by model
- **Evidence: pass** (deterministic): brief for campaign_19 was retrieved; 12 evidence references; all cited ids exist in the data; all cited records belong to this case or its campaign's peer benchmarks; all dated citations are on or before 2026-11-19; no record after the cutoff was retrieved; all 1 eligible scopes reviewed; every funded line cites its own delivery records; deliveries named in the request were retrieved
- **Reasoning: pass** (deterministic): 2 decision metrics match an independent recomputation at the cutoff; every funded line has a decision metric; 1 analyzed comparisons are the case's own and complete by the cutoff; no element credited from a multi-change comparison; all completed comparisons were analyzed; proposed tests name their arms, what is held fixed and a decision rule; 1 creative recommendations backed by retrieved evidence
- **Decision: pass** (deterministic): allocated 120 + unallocated 0 = budget 120; all funded scopes are the case's eligible scopes; scope caps and binding ad limits respected; every funded line has confirmed outcomes and meets first_order_delivery_failure_rate <= 10%; all 1 accepted constraints quote the request or a current limit note; 1 case constraints respected; plan matches the reference ranking for cost_per_outcome
- Model-judged (semantic): not judged.

### case_389: PASS · quality 100 · completeness 100

- Steps: get_request → get_brief → get_scopes → get_ab_tests → query_performance → inspect_creative×2 → set_constraints → run_allocator → query_performance → plan submitted by model
- **Evidence: pass** (deterministic): brief for campaign_12 was retrieved; 7 evidence references; all cited ids exist in the data; all cited records belong to this case or its campaign's peer benchmarks; all dated citations are on or before 2026-01-15; no record after the cutoff was retrieved; all 1 eligible scopes reviewed; every funded line cites its own delivery records; deliveries named in the request were retrieved
- **Reasoning: pass** (deterministic): 2 decision metrics match an independent recomputation at the cutoff; every funded line has a decision metric; no element credited from a multi-change comparison; all completed comparisons were analyzed; all 7 cited ids were returned by the agent's tools; every reported number is a retrieved value or one calculation step from two of them; rationale addresses the secondary limit
- **Decision: pass** (deterministic): allocated 130 + unallocated 0 = budget 130; all funded scopes are the case's eligible scopes; scope caps and binding ad limits respected; every funded line has confirmed outcomes and meets target_company_share_of_booked_demos >= 75%; plan matches the reference ranking for cost_per_outcome
- Model-judged (semantic): not judged.

### case_390: PASS · quality 100 · completeness 100

- Steps: get_request → get_brief → get_scopes → get_ab_tests → query_performance → inspect_creative×2 → set_constraints → run_allocator → query_performance → plan submitted by model
- **Evidence: pass** (deterministic): brief for campaign_25 was retrieved; 7 evidence references; all cited ids exist in the data; all cited records belong to this case or its campaign's peer benchmarks; all dated citations are on or before 2026-07-14; no record after the cutoff was retrieved; all 1 eligible scopes reviewed; every funded line cites its own delivery records; deliveries named in the request were retrieved
- **Reasoning: pass** (deterministic): 2 decision metrics match an independent recomputation at the cutoff; every funded line has a decision metric; no element credited from a multi-change comparison; all completed comparisons were analyzed; 1 creative recommendations backed by retrieved evidence; all 8 cited ids were returned by the agent's tools; every reported number is a retrieved value or one calculation step from two of them; rat
- **Decision: pass** (deterministic): allocated 75 + unallocated 75 = budget 150; all funded scopes are the case's eligible scopes; scope caps and binding ad limits respected; every funded line has confirmed outcomes and meets eligible_soundgear_clips_return_rate <= 10%; 1 request-text constraints respected: stated_amount; all 1 accepted constraints quote the request or a current limit note; 1 case constraints respected; plan matches 
- Model-judged (semantic): not judged.

### case_391: PASS · quality 100 · completeness 100

- Steps: get_request → get_brief → get_scopes → get_ab_tests → query_performance×3 → inspect_creative×2 → get_video_segments×2 → set_constraints → run_allocator → query_performance → plan submitted by model
- **Evidence: pass** (deterministic): brief for campaign_18 was retrieved; 15 evidence references; all cited ids exist in the data; all cited records belong to this case or its campaign's peer benchmarks; all dated citations are on or before 2026-07-03; no record after the cutoff was retrieved; all 1 eligible scopes reviewed; every funded line cites its own delivery records; deliveries named in the request were retrieved
- **Reasoning: pass** (deterministic): 2 decision metrics match an independent recomputation at the cutoff; every funded line has a decision metric; 1 analyzed comparisons are the case's own and complete by the cutoff; no element credited from a multi-change comparison; all completed comparisons were analyzed; proposed tests name their arms, what is held fixed and a decision rule; 2 creative recommendations backed by retrieved evidence
- **Decision: pass** (deterministic): allocated 160 + unallocated 0 = budget 160; all funded scopes are the case's eligible scopes; scope caps and binding ad limits respected; every funded line has confirmed outcomes and meets substitution_rate <= 10%; all 1 accepted constraints quote the request or a current limit note; 1 case constraints respected; plan departs from the unconstrained reference because of c1:require_creative
- Model-judged (semantic): not judged.

### case_392: PASS · quality 100 · completeness 100

- Steps: get_request → get_brief → get_scopes → get_ab_tests → query_performance×2 → inspect_creative×2 → set_constraints → run_allocator → query_performance×2 → plan submitted by model
- **Evidence: pass** (deterministic): brief for campaign_05 was retrieved; 13 evidence references; all cited ids exist in the data; all cited records belong to this case or its campaign's peer benchmarks; all dated citations are on or before 2026-02-18; no record after the cutoff was retrieved; all 2 eligible scopes reviewed; every funded line cites its own delivery records; deliveries named in the request were retrieved
- **Reasoning: pass** (deterministic): 2 decision metrics match an independent recomputation at the cutoff; every funded line has a decision metric; no element credited from a multi-change comparison; all completed comparisons were analyzed; proposed tests name their arms, what is held fixed and a decision rule; 1 creative recommendations backed by retrieved evidence; all 14 cited ids were returned by the agent's tools; every reported 
- **Decision: pass** (deterministic): allocated 125 + unallocated 15 = budget 140; all funded scopes are the case's eligible scopes; scope caps and binding ad limits respected; every funded line has confirmed outcomes and meets failed_guide_delivery_rate <= 8%; 2 request-text constraints respected: shared_cap, stated_amount; all 2 accepted constraints quote the request or a current limit note; 2 case constraints respected; plan depart
- Model-judged (semantic): not judged.

### case_393: PASS · quality 100 · completeness 100

- Steps: get_request → get_brief → get_scopes → get_ab_tests → query_performance×4 → inspect_creative×2 → set_constraints → run_allocator → query_performance → plan submitted by model
- **Evidence: pass** (deterministic): brief for campaign_01 was retrieved; 9 evidence references; all cited ids exist in the data; all cited records belong to this case or its campaign's peer benchmarks; all dated citations are on or before 2026-01-30; no record after the cutoff was retrieved; all 1 eligible scopes reviewed; every funded line cites its own delivery records; deliveries named in the request were retrieved
- **Reasoning: pass** (deterministic): 2 decision metrics match an independent recomputation at the cutoff; every funded line has a decision metric; 1 analyzed comparisons are the case's own and complete by the cutoff; no element credited from a multi-change comparison; all completed comparisons were analyzed; proposed tests name their arms, what is held fixed and a decision rule; 2 creative recommendations backed by retrieved evidence
- **Decision: pass** (deterministic): allocated 120 + unallocated 0 = budget 120; all funded scopes are the case's eligible scopes; scope caps and binding ad limits respected; every funded line has confirmed outcomes and meets kit_eligibility_rejection_rate <= 12%; plan matches the reference ranking for cost_per_outcome
- Model-judged (semantic): not judged.

### case_394: PASS · quality 100 · completeness 100

- Steps: get_request → get_brief → get_scopes → get_ab_tests → query_performance×3 → inspect_creative×2 → get_video_segments×2 → set_constraints → run_allocator → query_performance → plan submitted by model
- **Evidence: pass** (deterministic): brief for campaign_03 was retrieved; 15 evidence references; all cited ids exist in the data; all cited records belong to this case or its campaign's peer benchmarks; all dated citations are on or before 2026-06-05; no record after the cutoff was retrieved; all 1 eligible scopes reviewed; every funded line cites its own delivery records; deliveries named in the request were retrieved
- **Reasoning: pass** (deterministic): 2 decision metrics match an independent recomputation at the cutoff; every funded line has a decision metric; 1 analyzed comparisons are the case's own and complete by the cutoff; no element credited from a multi-change comparison; all completed comparisons were analyzed; proposed tests name their arms, what is held fixed and a decision rule; 2 creative recommendations backed by retrieved evidence
- **Decision: pass** (deterministic): allocated 130 + unallocated 0 = budget 130; all funded scopes are the case's eligible scopes; scope caps and binding ad limits respected; every funded line has confirmed outcomes and meets seven_day_uninstall_rate <= 10%; all 2 accepted constraints quote the request or a current limit note; 2 case constraints respected; plan matches the reference ranking for cost_per_outcome
- Model-judged (semantic): not judged.

### case_395: PASS · quality 100 · completeness 100

- Steps: get_request → get_brief → get_scopes → get_ab_tests → query_performance×2 → inspect_creative×2 → set_constraints → run_allocator → query_performance → plan submitted by model
- **Evidence: pass** (deterministic): brief for campaign_19 was retrieved; 5 evidence references; all cited ids exist in the data; all cited records belong to this case or its campaign's peer benchmarks; all dated citations are on or before 2026-11-21; no record after the cutoff was retrieved; all 1 eligible scopes reviewed; every funded line cites its own delivery records; deliveries named in the request were retrieved
- **Reasoning: pass** (deterministic): 2 decision metrics match an independent recomputation at the cutoff; every funded line has a decision metric; no element credited from a multi-change comparison; all completed comparisons were analyzed; 1 creative recommendations backed by retrieved evidence; all 6 cited ids were returned by the agent's tools; every reported number is a retrieved value or one calculation step from two of them; rat
- **Decision: pass** (deterministic): allocated 120 + unallocated 0 = budget 120; all funded scopes are the case's eligible scopes; scope caps and binding ad limits respected; every funded line has confirmed outcomes and meets first_order_delivery_failure_rate <= 10%; 1 request-text constraints respected: stated_amount; all 1 accepted constraints quote the request or a current limit note; 1 case constraints respected; plan matches the
- Model-judged (semantic): not judged.

### case_396: PASS · quality 100 · completeness 100

- Steps: get_request → get_brief → get_scopes → get_ab_tests → query_performance×2 → inspect_creative×2 → set_constraints → run_allocator → query_performance×2 → plan submitted by model
- **Evidence: pass** (deterministic): brief for campaign_10 was retrieved; 10 evidence references; all cited ids exist in the data; all cited records belong to this case or its campaign's peer benchmarks; all dated citations are on or before 2026-08-20; no record after the cutoff was retrieved; all 2 eligible scopes reviewed; every funded line cites its own delivery records; deliveries named in the request were retrieved
- **Reasoning: pass** (deterministic): 3 decision metrics match an independent recomputation at the cutoff; every funded line has a decision metric; no element credited from a multi-change comparison; all completed comparisons were analyzed; 2 creative recommendations backed by retrieved evidence; all 12 cited ids were returned by the agent's tools; every reported number is a retrieved value or one calculation step from two of them; ra
- **Decision: pass** (deterministic): allocated 95 + unallocated 25 = budget 120; all funded scopes are the case's eligible scopes; scope caps and binding ad limits respected; every funded line has confirmed outcomes and meets failed_guide_delivery_rate <= 8%; plan matches the reference ranking for cost_per_outcome
- Model-judged (semantic): not judged.

### case_397: PASS · quality 100 · completeness 100

- Steps: get_request → get_brief → get_scopes → get_ab_tests → query_performance×3 → inspect_creative×2 → get_video_segments×2 → set_constraints → run_allocator → query_performance → plan submitted by model
- **Evidence: pass** (deterministic): brief for campaign_27 was retrieved; 12 evidence references; all cited ids exist in the data; all cited records belong to this case or its campaign's peer benchmarks; all dated citations are on or before 2026-05-07; no record after the cutoff was retrieved; all 1 eligible scopes reviewed; every funded line cites its own delivery records; deliveries named in the request were retrieved
- **Reasoning: pass** (deterministic): 2 decision metrics match an independent recomputation at the cutoff; every funded line has a decision metric; 1 analyzed comparisons are the case's own and complete by the cutoff; no element credited from a multi-change comparison; all completed comparisons were analyzed; proposed tests name their arms, what is held fixed and a decision rule; 1 creative recommendations backed by retrieved evidence
- **Decision: pass** (deterministic): allocated 160 + unallocated 0 = budget 160; all funded scopes are the case's eligible scopes; scope caps and binding ad limits respected; every funded line has confirmed outcomes and meets featured_bar_substitution_rate <= 10%; all 1 accepted constraints quote the request or a current limit note; 1 case constraints respected; plan departs from the unconstrained reference because of c1:require_crea
- Model-judged (semantic): not judged.

### case_398: PASS · quality 100 · completeness 100

- Steps: get_request → get_brief → get_scopes → get_ab_tests → query_performance×2 → set_constraints → run_allocator → query_performance×2 → plan submitted by model
- **Evidence: pass** (deterministic): brief for campaign_29 was retrieved; 7 evidence references; all cited ids exist in the data; all cited records belong to this case or its campaign's peer benchmarks; all dated citations are on or before 2026-10-07; no record after the cutoff was retrieved; all 2 eligible scopes reviewed; every funded line cites its own delivery records; deliveries named in the request were retrieved
- **Reasoning: pass** (deterministic): 2 decision metrics match an independent recomputation at the cutoff; every funded line has a decision metric; no element credited from a multi-change comparison; all completed comparisons were analyzed; all 7 cited ids were returned by the agent's tools; every reported number is a retrieved value or one calculation step from two of them; rationale addresses the secondary limit
- **Decision: pass** (deterministic): allocated 125 + unallocated 0 = budget 125; all funded scopes are the case's eligible scopes; scope caps and binding ad limits respected; every funded line has confirmed outcomes and meets first_exercise_test_failure_rate <= 12%; all 2 accepted constraints quote the request or a current limit note; 2 case constraints respected; plan matches the reference ranking for cost_per_outcome
- Model-judged (semantic): not judged.

### case_399: PASS · quality 100 · completeness 100

- Steps: get_request → get_brief → get_scopes → get_ab_tests → query_performance×3 → inspect_creative×2 → set_constraints → run_allocator → query_performance → plan submitted by model
- **Evidence: pass** (deterministic): brief for campaign_26 was retrieved; 8 evidence references; all cited ids exist in the data; all cited records belong to this case or its campaign's peer benchmarks; all dated citations are on or before 2026-06-20; no record after the cutoff was retrieved; all 1 eligible scopes reviewed; every funded line cites its own delivery records; deliveries named in the request were retrieved
- **Reasoning: pass** (deterministic): 2 decision metrics match an independent recomputation at the cutoff; every funded line has a decision metric; 1 analyzed comparisons are the case's own and complete by the cutoff; no element credited from a multi-change comparison; all completed comparisons were analyzed; 1 creative recommendations backed by retrieved evidence; all 10 cited ids were returned by the agent's tools; every reported nu
- **Decision: pass** (deterministic): allocated 155 + unallocated 0 = budget 155; all funded scopes are the case's eligible scopes; scope caps and binding ad limits respected; every funded line has confirmed outcomes and meets coastal_collection_return_rate <= 8%; plan matches the reference ranking for net_value
- Model-judged (semantic): not judged.

### case_400: PASS · quality 100 · completeness 100

- Steps: get_request → get_brief → get_scopes → get_ab_tests → query_performance×2 → set_constraints → run_allocator → query_performance×2 → plan submitted by model
- **Evidence: pass** (deterministic): brief for campaign_10 was retrieved; 12 evidence references; all cited ids exist in the data; all cited records belong to this case or its campaign's peer benchmarks; all dated citations are on or before 2026-08-20; no record after the cutoff was retrieved; all 2 eligible scopes reviewed; every funded line cites its own delivery records; deliveries named in the request were retrieved
- **Reasoning: pass** (deterministic): 2 decision metrics match an independent recomputation at the cutoff; every funded line has a decision metric; no element credited from a multi-change comparison; all completed comparisons were analyzed; all 12 cited ids were returned by the agent's tools; every reported number is a retrieved value or one calculation step from two of them; rationale addresses the secondary limit
- **Decision: pass** (deterministic): allocated 120 + unallocated 0 = budget 120; all funded scopes are the case's eligible scopes; scope caps and binding ad limits respected; every funded line has confirmed outcomes and meets failed_guide_delivery_rate <= 8%; all 2 accepted constraints quote the request or a current limit note; 2 case constraints respected; plan matches the reference ranking for cost_per_outcome
- Model-judged (semantic): not judged.

### case_401: PASS · quality 100 · completeness 100

- Steps: get_request → get_brief → get_scopes → get_ab_tests → query_performance×2 → inspect_creative×2 → set_constraints → run_allocator → query_performance×2 → plan submitted by model
- **Evidence: pass** (deterministic): brief for campaign_10 was retrieved; 9 evidence references; all cited ids exist in the data; all cited records belong to this case or its campaign's peer benchmarks; all dated citations are on or before 2026-08-19; no record after the cutoff was retrieved; all 2 eligible scopes reviewed; every funded line cites its own delivery records; deliveries named in the request were retrieved
- **Reasoning: pass** (deterministic): 2 decision metrics match an independent recomputation at the cutoff; every funded line has a decision metric; no element credited from a multi-change comparison; all completed comparisons were analyzed; proposed tests name their arms, what is held fixed and a decision rule; 1 creative recommendations backed by retrieved evidence; all 10 cited ids were returned by the agent's tools; every reported 
- **Decision: pass** (deterministic): allocated 120 + unallocated 0 = budget 120; all funded scopes are the case's eligible scopes; scope caps and binding ad limits respected; every funded line has confirmed outcomes and meets failed_guide_delivery_rate <= 8%; 2 request-text constraints respected: shared_cap, stated_amount; all 3 accepted constraints quote the request or a current limit note; 3 case constraints respected; plan matches
- Model-judged (semantic): not judged.

### case_402: PASS · quality 100 · completeness 100

- Steps: get_request → get_brief → get_scopes → get_ab_tests → query_performance×2 → inspect_creative×3 → set_constraints → run_allocator → query_performance×2 → plan submitted by model
- **Evidence: pass** (deterministic): brief for campaign_15 was retrieved; 12 evidence references; all cited ids exist in the data; all cited records belong to this case or its campaign's peer benchmarks; all dated citations are on or before 2026-12-16; no record after the cutoff was retrieved; all 2 eligible scopes reviewed; every funded line cites its own delivery records; deliveries named in the request were retrieved
- **Reasoning: pass** (deterministic): 3 decision metrics match an independent recomputation at the cutoff; every funded line has a decision metric; no element credited from a multi-change comparison; all completed comparisons were analyzed; proposed tests name their arms, what is held fixed and a decision rule; 1 creative recommendations backed by retrieved evidence; all 13 cited ids were returned by the agent's tools; every reported 
- **Decision: pass** (deterministic): allocated 135 + unallocated 10 = budget 145; all funded scopes are the case's eligible scopes; scope caps and binding ad limits respected; every funded line has confirmed outcomes and meets stock_related_cancellation_rate <= 8%; 1 request-text constraints respected: stated_amount; plan matches the reference ranking for cost_per_outcome
- Model-judged (semantic): not judged.

### case_404: PASS · quality 100 · completeness 100

- Steps: get_request → get_brief → get_scopes → get_ab_tests → query_performance×2 → inspect_creative×3 → set_constraints → run_allocator → query_performance×2 → plan submitted by model
- **Evidence: pass** (deterministic): brief for campaign_15 was retrieved; 12 evidence references; all cited ids exist in the data; all cited records belong to this case or its campaign's peer benchmarks; all dated citations are on or before 2026-12-16; no record after the cutoff was retrieved; all 2 eligible scopes reviewed; every funded line cites its own delivery records; deliveries named in the request were retrieved
- **Reasoning: pass** (deterministic): 3 decision metrics match an independent recomputation at the cutoff; every funded line has a decision metric; no element credited from a multi-change comparison; all completed comparisons were analyzed; proposed tests name their arms, what is held fixed and a decision rule; 2 creative recommendations backed by retrieved evidence; all 14 cited ids were returned by the agent's tools; every reported 
- **Decision: pass** (deterministic): allocated 145 + unallocated 0 = budget 145; all funded scopes are the case's eligible scopes; scope caps and binding ad limits respected; every funded line has confirmed outcomes and meets stock_related_cancellation_rate <= 8%; 1 request-text constraints respected: stated_amount; plan matches the reference ranking for cost_per_outcome
- Model-judged (semantic): not judged.

### case_406: PASS · quality 100 · completeness 100

- Steps: get_request → get_brief → get_scopes → get_ab_tests → query_performance×2 → inspect_creative×2 → get_video_segments → set_constraints → run_allocator → query_performance → plan submitted by model
- **Evidence: pass** (deterministic): brief for campaign_24 was retrieved; 7 evidence references; all cited ids exist in the data; all cited records belong to this case or its campaign's peer benchmarks; all dated citations are on or before 2026-02-04; no record after the cutoff was retrieved; all 1 eligible scopes reviewed; every funded line cites its own delivery records; deliveries named in the request were retrieved
- **Reasoning: pass** (deterministic): 2 decision metrics match an independent recomputation at the cutoff; every funded line has a decision metric; no element credited from a multi-change comparison; all completed comparisons were analyzed; proposed tests name their arms, what is held fixed and a decision rule; 2 creative recommendations backed by retrieved evidence; all 9 cited ids were returned by the agent's tools; every reported n
- **Decision: pass** (deterministic): allocated 72 + unallocated 73 = budget 145; all funded scopes are the case's eligible scopes; scope caps and binding ad limits respected; every funded line has confirmed outcomes and meets post_publish_verification_failure_rate <= 10%; plan matches the reference ranking for cost_per_outcome
- Model-judged (semantic): not judged.

### case_407: PASS · quality 100 · completeness 100

- Steps: get_request → get_brief → get_scopes → get_ab_tests → query_performance×2 → inspect_creative×3 → set_constraints → run_allocator → query_performance → plan submitted by model
- **Evidence: pass** (deterministic): brief for campaign_11 was retrieved; 7 evidence references; all cited ids exist in the data; all cited records belong to this case or its campaign's peer benchmarks; all dated citations are on or before 2026-12-18; no record after the cutoff was retrieved; all 1 eligible scopes reviewed; every funded line cites its own delivery records; deliveries named in the request were retrieved
- **Reasoning: pass** (deterministic): 2 decision metrics match an independent recomputation at the cutoff; every funded line has a decision metric; no element credited from a multi-change comparison; all completed comparisons were analyzed; proposed tests name their arms, what is held fixed and a decision rule; 1 creative recommendations backed by retrieved evidence; all 8 cited ids were returned by the agent's tools; every reported n
- **Decision: pass** (deterministic): allocated 125 + unallocated 0 = budget 125; all funded scopes are the case's eligible scopes; scope caps and binding ad limits respected; every funded line has confirmed outcomes and meets late_gift_delivery_rate <= 8%; all 1 accepted constraints quote the request or a current limit note; 1 case constraints respected; plan departs from the unconstrained reference because of c1:require_creative
- Model-judged (semantic): not judged.

### case_408: PASS · quality 100 · completeness 100

- Steps: get_request → get_brief → get_scopes → get_ab_tests → query_performance×2 → set_constraints → run_allocator → query_performance → plan submitted by model
- **Evidence: pass** (deterministic): brief for campaign_24 was retrieved; 8 evidence references; all cited ids exist in the data; all cited records belong to this case or its campaign's peer benchmarks; all dated citations are on or before 2026-02-08; no record after the cutoff was retrieved; all 1 eligible scopes reviewed; every funded line cites its own delivery records; deliveries named in the request were retrieved
- **Reasoning: pass** (deterministic): 2 decision metrics match an independent recomputation at the cutoff; every funded line has a decision metric; no element credited from a multi-change comparison; all completed comparisons were analyzed; all 8 cited ids were returned by the agent's tools; every reported number is a retrieved value or one calculation step from two of them; rationale addresses the secondary limit
- **Decision: pass** (deterministic): allocated 145 + unallocated 0 = budget 145; all funded scopes are the case's eligible scopes; scope caps and binding ad limits respected; every funded line has confirmed outcomes and meets post_publish_verification_failure_rate <= 10%; 1 request-text constraints respected: stated_amount; plan matches the reference ranking for cost_per_outcome
- Model-judged (semantic): not judged.

### case_409: PASS · quality 100 · completeness 100

- Steps: get_request → get_brief → get_scopes → get_ab_tests → query_performance → inspect_creative×2 → query_performance×2 → set_constraints → run_allocator → query_performance → plan submitted by model
- **Evidence: pass** (deterministic): brief for campaign_01 was retrieved; 12 evidence references; all cited ids exist in the data; all cited records belong to this case or its campaign's peer benchmarks; all dated citations are on or before 2026-01-29; no record after the cutoff was retrieved; all 1 eligible scopes reviewed; every funded line cites its own delivery records; deliveries named in the request were retrieved
- **Reasoning: pass** (deterministic): 2 decision metrics match an independent recomputation at the cutoff; every funded line has a decision metric; 1 analyzed comparisons are the case's own and complete by the cutoff; no element credited from a multi-change comparison; all completed comparisons were analyzed; proposed tests name their arms, what is held fixed and a decision rule; 2 creative recommendations backed by retrieved evidence
- **Decision: pass** (deterministic): allocated 120 + unallocated 0 = budget 120; all funded scopes are the case's eligible scopes; scope caps and binding ad limits respected; every funded line has confirmed outcomes and meets kit_eligibility_rejection_rate <= 12%; all 2 accepted constraints quote the request or a current limit note; 2 case constraints respected; plan matches the reference ranking for cost_per_outcome
- Model-judged (semantic): not judged.

### case_411: PASS · quality 100 · completeness 100

- Steps: get_request → get_brief → get_scopes → get_ab_tests → query_performance×4 → inspect_creative×2 → set_constraints → run_allocator → query_performance → plan submitted by model
- **Evidence: pass** (deterministic): brief for campaign_19 was retrieved; 10 evidence references; all cited ids exist in the data; all cited records belong to this case or its campaign's peer benchmarks; all dated citations are on or before 2026-11-20; no record after the cutoff was retrieved; all 1 eligible scopes reviewed; every funded line cites its own delivery records; deliveries named in the request were retrieved
- **Reasoning: pass** (deterministic): 2 decision metrics match an independent recomputation at the cutoff; every funded line has a decision metric; 1 analyzed comparisons are the case's own and complete by the cutoff; no element credited from a multi-change comparison; all completed comparisons were analyzed; 1 creative recommendations backed by retrieved evidence; all 12 cited ids were returned by the agent's tools; every reported nu
- **Decision: pass** (deterministic): allocated 120 + unallocated 0 = budget 120; all funded scopes are the case's eligible scopes; scope caps and binding ad limits respected; every funded line has confirmed outcomes and meets first_order_delivery_failure_rate <= 10%; plan matches the reference ranking for cost_per_outcome
- Model-judged (semantic): not judged.

### case_412: PASS · quality 80 · completeness 80

- Steps: get_request → get_brief → get_scopes → get_ab_tests → query_performance×4 → inspect_creative×2 → set_constraints → run_allocator → query_performance → plan submitted by model
- **Evidence: pass** (deterministic): brief for campaign_03 was retrieved; 9 evidence references; all cited ids exist in the data; all cited records belong to this case or its campaign's peer benchmarks; all dated citations are on or before 2026-06-05; no record after the cutoff was retrieved; all 1 eligible scopes reviewed; every funded line cites its own delivery records; deliveries named in the request were retrieved
- **Reasoning: pass** (deterministic): 2 decision metrics match an independent recomputation at the cutoff; every funded line has a decision metric; 1 analyzed comparisons are the case's own and complete by the cutoff; no element credited from a multi-change comparison; all completed comparisons were analyzed; 1 creative recommendations backed by retrieved evidence; all 11 cited ids were returned by the agent's tools; every reported nu
- **Decision: pass** (deterministic): allocated 130 + unallocated 0 = budget 130; all funded scopes are the case's eligible scopes; scope caps and binding ad limits respected; every funded line has confirmed outcomes and meets seven_day_uninstall_rate <= 10%; plan matches the reference ranking for cost_per_outcome
- Quality deductions: -20 missing proposed test: request asks for a test ("next test need")
- Model-judged (semantic): not judged.

### case_413: PASS · quality 100 · completeness 100

- Steps: get_request → get_brief → get_scopes → get_ab_tests → query_performance×2 → inspect_creative×2 → set_constraints → run_allocator → query_performance → plan submitted by model
- **Evidence: pass** (deterministic): brief for campaign_27 was retrieved; 8 evidence references; all cited ids exist in the data; all cited records belong to this case or its campaign's peer benchmarks; all dated citations are on or before 2026-05-09; no record after the cutoff was retrieved; all 1 eligible scopes reviewed; every funded line cites its own delivery records; deliveries named in the request were retrieved
- **Reasoning: pass** (deterministic): 2 decision metrics match an independent recomputation at the cutoff; every funded line has a decision metric; no element credited from a multi-change comparison; all completed comparisons were analyzed; proposed tests name their arms, what is held fixed and a decision rule; all 8 cited ids were returned by the agent's tools; every reported number is a retrieved value or one calculation step from t
- **Decision: pass** (deterministic): allocated 160 + unallocated 0 = budget 160; all funded scopes are the case's eligible scopes; scope caps and binding ad limits respected; every funded line has confirmed outcomes and meets featured_bar_substitution_rate <= 10%; all 1 accepted constraints quote the request or a current limit note; 1 case constraints respected; plan matches the reference ranking for cost_per_outcome
- Model-judged (semantic): not judged.

### case_414: PASS · quality 100 · completeness 100

- Steps: get_request → get_brief → get_scopes → get_ab_tests → query_performance×2 → inspect_creative×2 → set_constraints → run_allocator → estimate_test_cost → query_performance×2 → plan submitted by model
- **Evidence: pass** (deterministic): brief for campaign_20 was retrieved; 10 evidence references; all cited ids exist in the data; all cited records belong to this case or its campaign's peer benchmarks; all dated citations are on or before 2026-09-23; no record after the cutoff was retrieved; all 2 eligible scopes reviewed; every funded line cites its own delivery records; deliveries named in the request were retrieved
- **Reasoning: pass** (deterministic): 3 decision metrics match an independent recomputation at the cutoff; every funded line has a decision metric; no element credited from a multi-change comparison; all completed comparisons were analyzed; proposed test cost and timing check out against the request; proposed tests name their arms, what is held fixed and a decision rule; 1 creative recommendations backed by retrieved evidence; all 11 
- **Decision: pass** (deterministic): allocated 143 + unallocated 41 = budget 184; all funded scopes are the case's eligible scopes; scope caps and binding ad limits respected; every funded line has confirmed outcomes and meets eligible_air_monarch_iv_return_rate <= 10%; plan matches the reference ranking for cost_per_outcome
- Model-judged (semantic): not judged.

### case_415: PASS · quality 100 · completeness 100

- Steps: get_request → get_brief → get_scopes → get_ab_tests → query_performance×3 → inspect_creative×2 → set_constraints → run_allocator → query_performance → plan submitted by model
- **Evidence: pass** (deterministic): brief for campaign_15 was retrieved; 7 evidence references; all cited ids exist in the data; all cited records belong to this case or its campaign's peer benchmarks; all dated citations are on or before 2026-12-19; no record after the cutoff was retrieved; all 1 eligible scopes reviewed; every funded line cites its own delivery records; deliveries named in the request were retrieved
- **Reasoning: pass** (deterministic): 2 decision metrics match an independent recomputation at the cutoff; every funded line has a decision metric; 1 analyzed comparisons are the case's own and complete by the cutoff; no element credited from a multi-change comparison; all completed comparisons were analyzed; 1 creative recommendations backed by retrieved evidence; all 9 cited ids were returned by the agent's tools; every reported num
- **Decision: pass** (deterministic): allocated 145 + unallocated 0 = budget 145; all funded scopes are the case's eligible scopes; scope caps and binding ad limits respected; every funded line has confirmed outcomes and meets stock_related_cancellation_rate <= 8%; plan matches the reference ranking for cost_per_outcome
- Model-judged (semantic): not judged.

### case_416: PASS · quality 100 · completeness 100

- Steps: get_request → get_brief → get_scopes → get_ab_tests → query_performance×2 → inspect_creative×2 → set_constraints → run_allocator → query_performance×2 → plan submitted by model
- **Evidence: pass** (deterministic): brief for campaign_23 was retrieved; 10 evidence references; all cited ids exist in the data; all cited records belong to this case or its campaign's peer benchmarks; all dated citations are on or before 2026-10-21; no record after the cutoff was retrieved; all 2 eligible scopes reviewed; every funded line cites its own delivery records; deliveries named in the request were retrieved
- **Reasoning: pass** (deterministic): 2 decision metrics match an independent recomputation at the cutoff; every funded line has a decision metric; no element credited from a multi-change comparison; all completed comparisons were analyzed; proposed tests name their arms, what is held fixed and a decision rule; 1 creative recommendations backed by retrieved evidence; all 11 cited ids were returned by the agent's tools; every reported 
- **Decision: pass** (deterministic): allocated 125 + unallocated 15 = budget 140; all funded scopes are the case's eligible scopes; scope caps and binding ad limits respected; every funded line has confirmed outcomes and meets live_mode_misrouting_rate <= 2%; 2 request-text constraints respected: shared_cap, stated_amount; all 2 accepted constraints quote the request or a current limit note; 2 case constraints respected; plan departs
- Model-judged (semantic): not judged.

### case_417: PASS · quality 100 · completeness 100

- Steps: get_request → get_brief → get_scopes → get_ab_tests → query_performance → inspect_creative×2 → set_constraints → run_allocator → query_performance → plan submitted by model
- **Evidence: pass** (deterministic): brief for campaign_05 was retrieved; 6 evidence references; all cited ids exist in the data; all cited records belong to this case or its campaign's peer benchmarks; all dated citations are on or before 2026-02-22; no record after the cutoff was retrieved; all 1 eligible scopes reviewed; every funded line cites its own delivery records; deliveries named in the request were retrieved
- **Reasoning: pass** (deterministic): 2 decision metrics match an independent recomputation at the cutoff; every funded line has a decision metric; no element credited from a multi-change comparison; all completed comparisons were analyzed; 1 creative recommendations backed by retrieved evidence; all 7 cited ids were returned by the agent's tools; every reported number is a retrieved value or one calculation step from two of them; rat
- **Decision: pass** (deterministic): allocated 140 + unallocated 0 = budget 140; all funded scopes are the case's eligible scopes; scope caps and binding ad limits respected; every funded line has confirmed outcomes and meets failed_guide_delivery_rate <= 8%; 1 request-text constraints respected: stated_amount; all 1 accepted constraints quote the request or a current limit note; 1 case constraints respected; plan matches the referen
- Model-judged (semantic): not judged.

### case_418: PASS · quality 100 · completeness 100

- Steps: get_request → get_brief → get_scopes → get_ab_tests → query_performance×2 → set_constraints → run_allocator → query_performance×2 → plan submitted by model
- **Evidence: pass** (deterministic): brief for campaign_16 was retrieved; 5 evidence references; all cited ids exist in the data; all cited records belong to this case or its campaign's peer benchmarks; all dated citations are on or before 2026-05-19; no record after the cutoff was retrieved; all 2 eligible scopes reviewed; every funded line cites its own delivery records; deliveries named in the request were retrieved
- **Reasoning: pass** (deterministic): 2 decision metrics match an independent recomputation at the cutoff; every funded line has a decision metric; no element credited from a multi-change comparison; all completed comparisons were analyzed; all 5 cited ids were returned by the agent's tools; every reported number is a retrieved value or one calculation step from two of them; rationale addresses the secondary limit
- **Decision: pass** (deterministic): allocated 150 + unallocated 0 = budget 150; all funded scopes are the case's eligible scopes; scope caps and binding ad limits respected; every funded line has confirmed outcomes and meets invalid_campaign_code_rate <= 10%; 1 request-text constraints respected: stated_amount; all 1 accepted constraints quote the request or a current limit note; 1 case constraints respected; plan matches the refere
- Model-judged (semantic): not judged.

### case_419: PASS · quality 100 · completeness 100

- Steps: get_request → get_brief → get_scopes → get_ab_tests → query_performance×2 → inspect_creative×2 → set_constraints → run_allocator → query_performance×2 → plan submitted by model
- **Evidence: pass** (deterministic): brief for campaign_01 was retrieved; 9 evidence references; all cited ids exist in the data; all cited records belong to this case or its campaign's peer benchmarks; all dated citations are on or before 2026-01-28; no record after the cutoff was retrieved; all 2 eligible scopes reviewed; every funded line cites its own delivery records; deliveries named in the request were retrieved
- **Reasoning: pass** (deterministic): 3 decision metrics match an independent recomputation at the cutoff; every funded line has a decision metric; no element credited from a multi-change comparison; all completed comparisons were analyzed; 1 creative recommendations backed by retrieved evidence; all 10 cited ids were returned by the agent's tools; every reported number is a retrieved value or one calculation step from two of them; ra
- **Decision: pass** (deterministic): allocated 95 + unallocated 25 = budget 120; all funded scopes are the case's eligible scopes; scope caps and binding ad limits respected; every funded line has confirmed outcomes and meets kit_eligibility_rejection_rate <= 12%; plan matches the reference ranking for cost_per_outcome
- Model-judged (semantic): not judged.

### case_421: PASS · quality 100 · completeness 100

- Steps: get_request → get_brief → get_scopes → get_ab_tests → query_performance → inspect_creative×2 → set_constraints → run_allocator → query_performance → plan submitted by model
- **Evidence: pass** (deterministic): brief for campaign_05 was retrieved; 9 evidence references; all cited ids exist in the data; all cited records belong to this case or its campaign's peer benchmarks; all dated citations are on or before 2026-02-18; no record after the cutoff was retrieved; all 1 eligible scopes reviewed; every funded line cites its own delivery records; deliveries named in the request were retrieved
- **Reasoning: pass** (deterministic): 2 decision metrics match an independent recomputation at the cutoff; every funded line has a decision metric; no element credited from a multi-change comparison; all completed comparisons were analyzed; all 9 cited ids were returned by the agent's tools; every reported number is a retrieved value or one calculation step from two of them; rationale addresses the secondary limit
- **Decision: pass** (deterministic): allocated 140 + unallocated 0 = budget 140; all funded scopes are the case's eligible scopes; scope caps and binding ad limits respected; every funded line has confirmed outcomes and meets failed_guide_delivery_rate <= 8%; 1 request-text constraints respected: stated_amount; all 1 accepted constraints quote the request or a current limit note; 1 case constraints respected; plan matches the referen
- Model-judged (semantic): not judged.

### case_422: PASS · quality 100 · completeness 100

- Steps: get_request → get_brief → get_scopes → get_ab_tests → query_performance → query_performance(error) → set_constraints → run_allocator → query_performance → plan submitted by model
- **Evidence: pass** (deterministic): brief for campaign_01 was retrieved; 8 evidence references; all cited ids exist in the data; all cited records belong to this case or its campaign's peer benchmarks; all dated citations are on or before 2026-01-27; no record after the cutoff was retrieved; all 1 eligible scopes reviewed; every funded line cites its own delivery records; deliveries named in the request were retrieved
- **Reasoning: pass** (deterministic): 2 decision metrics match an independent recomputation at the cutoff; every funded line has a decision metric; no element credited from a multi-change comparison; all completed comparisons were analyzed; all 8 cited ids were returned by the agent's tools; every reported number is a retrieved value or one calculation step from two of them; rationale addresses the secondary limit
- **Decision: pass** (deterministic): allocated 120 + unallocated 0 = budget 120; all funded scopes are the case's eligible scopes; scope caps and binding ad limits respected; every funded line has confirmed outcomes and meets kit_eligibility_rejection_rate <= 12%; 1 request-text constraints respected: stated_amount; plan matches the reference ranking for cost_per_outcome
- Model-judged (semantic): not judged.

### case_423: PASS · quality 100 · completeness 100

- Steps: get_request → get_brief → get_scopes → get_ab_tests → query_performance×2 → set_constraints → run_allocator → query_performance×2 → plan submitted by model
- **Evidence: pass** (deterministic): brief for campaign_14 was retrieved; 6 evidence references; all cited ids exist in the data; all cited records belong to this case or its campaign's peer benchmarks; all dated citations are on or before 2026-09-16; no record after the cutoff was retrieved; all 2 eligible scopes reviewed; every funded line cites its own delivery records; deliveries named in the request were retrieved
- **Reasoning: pass** (deterministic): 2 decision metrics match an independent recomputation at the cutoff; every funded line has a decision metric; no element credited from a multi-change comparison; all completed comparisons were analyzed; all 6 cited ids were returned by the agent's tools; every reported number is a retrieved value or one calculation step from two of them; rationale addresses the secondary limit
- **Decision: pass** (deterministic): allocated 70 + unallocated 70 = budget 140; all funded scopes are the case's eligible scopes; scope caps and binding ad limits respected; every funded line has confirmed outcomes and meets install_eligibility_rejection_rate <= 5%; plan matches the reference ranking for cost_per_outcome
- Model-judged (semantic): not judged.

### case_424: PASS · quality 100 · completeness 100

- Steps: get_request → get_brief → get_scopes → get_ab_tests → query_performance×4 → inspect_creative×2 → set_constraints → run_allocator → query_performance → plan submitted by model
- **Evidence: pass** (deterministic): brief for campaign_10 was retrieved; 10 evidence references; all cited ids exist in the data; all cited records belong to this case or its campaign's peer benchmarks; all dated citations are on or before 2026-08-22; no record after the cutoff was retrieved; all 1 eligible scopes reviewed; every funded line cites its own delivery records; deliveries named in the request were retrieved
- **Reasoning: pass** (deterministic): 2 decision metrics match an independent recomputation at the cutoff; every funded line has a decision metric; 1 analyzed comparisons are the case's own and complete by the cutoff; no element credited from a multi-change comparison; all completed comparisons were analyzed; 2 creative recommendations backed by retrieved evidence; all 13 cited ids were returned by the agent's tools; every reported nu
- **Decision: pass** (deterministic): allocated 120 + unallocated 0 = budget 120; all funded scopes are the case's eligible scopes; scope caps and binding ad limits respected; every funded line has confirmed outcomes and meets failed_guide_delivery_rate <= 8%; plan matches the reference ranking for cost_per_outcome
- Model-judged (semantic): not judged.

### case_425: PASS · quality 100 · completeness 100

- Steps: get_request → get_brief → get_scopes → get_ab_tests → query_performance×2 → set_constraints → run_allocator → query_performance×2 → get_request → get_brief → get_scopes → query_performance×4 → run_allocator → deterministic fallback row
- Path note: model plan failed verification twice
- **Evidence: pass** (deterministic): brief for campaign_21 was retrieved; 10 evidence references; all cited ids exist in the data; all cited records belong to this case or its campaign's peer benchmarks; all dated citations are on or before 2026-10-18; no record after the cutoff was retrieved; all 1 eligible scopes reviewed; every funded line cites its own delivery records; deliveries named in the request were retrieved
- **Reasoning: pass** (deterministic): 2 decision metrics match an independent recomputation at the cutoff; every funded line has a decision metric; no element credited from a multi-change comparison; all completed comparisons were analyzed; all 10 cited ids were returned by the agent's tools; every reported number is a retrieved value or one calculation step from two of them; rationale addresses the secondary limit
- **Decision: pass** (deterministic): allocated 130 + unallocated 0 = budget 130; all funded scopes are the case's eligible scopes; scope caps and binding ad limits respected; every funded line has confirmed outcomes and meets seven_day_uninstall_rate <= 10%; all 1 accepted constraints quote the request or a current limit note; 1 case constraints respected; plan matches the reference ranking for cost_per_outcome
- Model-judged (semantic): not judged.

### case_426: PASS · quality 100 · completeness 100

- Steps: get_request → get_brief → get_scopes → get_ab_tests → query_performance×2 → inspect_creative×2 → query_performance×2 → get_video_segments → query_performance → get_video_segments → set_constraints → run_allocator → estimate_test_cost → query_performance×2 → plan submitted by model
- **Evidence: pass** (deterministic): brief for campaign_04 was retrieved; 12 evidence references; all cited ids exist in the data; all cited records belong to this case or its campaign's peer benchmarks; all dated citations are on or before 2026-12-09; no record after the cutoff was retrieved; all 2 eligible scopes reviewed; every funded line cites its own delivery records; deliveries named in the request were retrieved
- **Reasoning: pass** (deterministic): 3 decision metrics match an independent recomputation at the cutoff; every funded line has a decision metric; no element credited from a multi-change comparison; all completed comparisons were analyzed; proposed test cost and timing check out against the request; proposed tests name their arms, what is held fixed and a decision rule; 1 creative recommendations backed by retrieved evidence; all 13 
- **Decision: pass** (deterministic): allocated 135 + unallocated 46 = budget 181; all funded scopes are the case's eligible scopes; scope caps and binding ad limits respected; every funded line has confirmed outcomes and meets rejected_eligible_area_claim_rate <= 8%; all 2 accepted constraints quote the request or a current limit note; 2 case constraints respected; plan matches the reference ranking for cost_per_outcome
- Model-judged (semantic): not judged.

### case_427: PASS · quality 100 · completeness 100

- Steps: get_request → get_brief → get_scopes → get_ab_tests → query_performance×4 → inspect_creative×3 → set_constraints → run_allocator → query_performance → plan submitted by model
- **Evidence: pass** (deterministic): brief for campaign_29 was retrieved; 9 evidence references; all cited ids exist in the data; all cited records belong to this case or its campaign's peer benchmarks; all dated citations are on or before 2026-10-09; no record after the cutoff was retrieved; all 1 eligible scopes reviewed; every funded line cites its own delivery records; deliveries named in the request were retrieved
- **Reasoning: pass** (deterministic): 2 decision metrics match an independent recomputation at the cutoff; every funded line has a decision metric; 1 analyzed comparisons are the case's own and complete by the cutoff; no element credited from a multi-change comparison; all completed comparisons were analyzed; 1 creative recommendations backed by retrieved evidence; all 11 cited ids were returned by the agent's tools; every reported nu
- **Decision: pass** (deterministic): allocated 125 + unallocated 0 = budget 125; all funded scopes are the case's eligible scopes; scope caps and binding ad limits respected; every funded line has confirmed outcomes and meets first_exercise_test_failure_rate <= 12%; plan matches the reference ranking for cost_per_outcome
- Model-judged (semantic): not judged.

### case_429: PASS · quality 100 · completeness 100

- Steps: get_request → get_brief → get_scopes → get_ab_tests → query_performance → inspect_creative×2 → set_constraints → run_allocator → query_performance → plan submitted by model
- **Evidence: pass** (deterministic): brief for campaign_23 was retrieved; 6 evidence references; all cited ids exist in the data; all cited records belong to this case or its campaign's peer benchmarks; all dated citations are on or before 2026-10-23; no record after the cutoff was retrieved; all 1 eligible scopes reviewed; every funded line cites its own delivery records; deliveries named in the request were retrieved
- **Reasoning: pass** (deterministic): 2 decision metrics match an independent recomputation at the cutoff; every funded line has a decision metric; no element credited from a multi-change comparison; all completed comparisons were analyzed; all 6 cited ids were returned by the agent's tools; every reported number is a retrieved value or one calculation step from two of them; rationale addresses the secondary limit
- **Decision: pass** (deterministic): allocated 0 + unallocated 140 = budget 140; all funded scopes are the case's eligible scopes; scope caps and binding ad limits respected; every funded line has confirmed outcomes and meets first_attempt_assigned_test_link_share >= 94%; all 2 accepted constraints quote the request or a current limit note; 2 case constraints respected; plan matches the reference ranking for cost_per_outcome
- Model-judged (semantic): not judged.

### case_430: PASS · quality 100 · completeness 100

- Steps: get_request → get_brief → get_scopes → get_ab_tests → query_performance×2 → set_constraints → run_allocator → query_performance×2 → inspect_creative×2 → query_performance×2 → plan submitted by model after one verifier retry
- **Evidence: pass** (deterministic): brief for campaign_15 was retrieved; 8 evidence references; all cited ids exist in the data; all cited records belong to this case or its campaign's peer benchmarks; all dated citations are on or before 2026-12-17; no record after the cutoff was retrieved; all 2 eligible scopes reviewed; every funded line cites its own delivery records; deliveries named in the request were retrieved
- **Reasoning: pass** (deterministic): 3 decision metrics match an independent recomputation at the cutoff; every funded line has a decision metric; no element credited from a multi-change comparison; all completed comparisons were analyzed; 2 creative recommendations backed by retrieved evidence; all 10 cited ids were returned by the agent's tools; every reported number is a retrieved value or one calculation step from two of them; ra
- **Decision: pass** (deterministic): allocated 107 + unallocated 38 = budget 145; all funded scopes are the case's eligible scopes; scope caps and binding ad limits respected; every funded line has confirmed outcomes and meets stock_related_cancellation_rate <= 8%; plan matches the reference ranking for cost_per_outcome
- Model-judged (semantic): not judged.

### case_431: PASS · quality 100 · completeness 100

- Steps: get_request → get_brief → get_scopes → get_ab_tests → query_performance → inspect_creative×2 → set_constraints → run_allocator → query_performance → plan submitted by model
- **Evidence: pass** (deterministic): brief for campaign_05 was retrieved; 9 evidence references; all cited ids exist in the data; all cited records belong to this case or its campaign's peer benchmarks; all dated citations are on or before 2026-02-20; no record after the cutoff was retrieved; all 1 eligible scopes reviewed; every funded line cites its own delivery records; deliveries named in the request were retrieved
- **Reasoning: pass** (deterministic): 2 decision metrics match an independent recomputation at the cutoff; every funded line has a decision metric; no element credited from a multi-change comparison; all completed comparisons were analyzed; all 9 cited ids were returned by the agent's tools; every reported number is a retrieved value or one calculation step from two of them; rationale addresses the secondary limit
- **Decision: pass** (deterministic): allocated 140 + unallocated 0 = budget 140; all funded scopes are the case's eligible scopes; scope caps and binding ad limits respected; every funded line has confirmed outcomes and meets intended_audience_share_of_delivered_guides >= 84%; plan matches the reference ranking for cost_per_outcome
- Model-judged (semantic): not judged.

### case_432: PASS · quality 100 · completeness 100

- Steps: get_request → get_brief → get_scopes → get_ab_tests → query_performance×2 → set_constraints → run_allocator → query_performance → inspect_creative → query_performance → plan submitted by model after one verifier retry
- **Evidence: pass** (deterministic): brief for campaign_04 was retrieved; 8 evidence references; all cited ids exist in the data; all cited records belong to this case or its campaign's peer benchmarks; all dated citations are on or before 2026-12-09; no record after the cutoff was retrieved; all 1 eligible scopes reviewed; every funded line cites its own delivery records; deliveries named in the request were retrieved
- **Reasoning: pass** (deterministic): 2 decision metrics match an independent recomputation at the cutoff; every funded line has a decision metric; no element credited from a multi-change comparison; all completed comparisons were analyzed; proposed tests name their arms, what is held fixed and a decision rule; 1 creative recommendations backed by retrieved evidence; all 9 cited ids were returned by the agent's tools; every reported n
- **Decision: pass** (deterministic): allocated 67 + unallocated 68 = budget 135; all funded scopes are the case's eligible scopes; scope caps and binding ad limits respected; every funded line has confirmed outcomes and meets rejected_eligible_area_claim_rate <= 8%; plan matches the reference ranking for cost_per_outcome
- Model-judged (semantic): not judged.

### case_433: PASS · quality 100 · completeness 100

- Steps: get_request → get_brief → get_scopes → get_ab_tests → query_performance → inspect_creative → set_constraints → run_allocator → query_performance → plan submitted by model
- **Evidence: pass** (deterministic): brief for campaign_05 was retrieved; 9 evidence references; all cited ids exist in the data; all cited records belong to this case or its campaign's peer benchmarks; all dated citations are on or before 2026-02-22; no record after the cutoff was retrieved; all 1 eligible scopes reviewed; every funded line cites its own delivery records; deliveries named in the request were retrieved
- **Reasoning: pass** (deterministic): 1 decision metrics match an independent recomputation at the cutoff; every funded line has a decision metric; no element credited from a multi-change comparison; all completed comparisons were analyzed; proposed tests name their arms, what is held fixed and a decision rule; 1 creative recommendations backed by retrieved evidence; all 10 cited ids were returned by the agent's tools; every reported 
- **Decision: pass** (deterministic): allocated 110 + unallocated 30 = budget 140; all funded scopes are the case's eligible scopes; scope caps and binding ad limits respected; every funded line has confirmed outcomes and meets failed_guide_delivery_rate <= 8%; plan matches the reference ranking for cost_per_outcome
- Model-judged (semantic): not judged.

### case_434: PASS · quality 100 · completeness 100

- Steps: get_request → get_brief → get_scopes → get_ab_tests → query_performance×2 → set_constraints → run_allocator → query_performance×2 → plan submitted by model
- **Evidence: pass** (deterministic): brief for campaign_14 was retrieved; 8 evidence references; all cited ids exist in the data; all cited records belong to this case or its campaign's peer benchmarks; all dated citations are on or before 2026-09-18; no record after the cutoff was retrieved; all 2 eligible scopes reviewed; every funded line cites its own delivery records; deliveries named in the request were retrieved
- **Reasoning: pass** (deterministic): 2 decision metrics match an independent recomputation at the cutoff; every funded line has a decision metric; no element credited from a multi-change comparison; all completed comparisons were analyzed; all 8 cited ids were returned by the agent's tools; every reported number is a retrieved value or one calculation step from two of them; rationale addresses the secondary limit
- **Decision: pass** (deterministic): allocated 140 + unallocated 0 = budget 140; all funded scopes are the case's eligible scopes; scope caps and binding ad limits respected; every funded line has confirmed outcomes and meets install_eligibility_rejection_rate <= 5%; plan matches the reference ranking for cost_per_outcome
- Model-judged (semantic): not judged.

### case_435: PASS · quality 100 · completeness 100

- Steps: get_request → get_brief → get_scopes → get_ab_tests → query_performance×3 → inspect_creative×2 → get_video_segments×2 → set_constraints → run_allocator → query_performance → plan submitted by model
- **Evidence: pass** (deterministic): brief for campaign_18 was retrieved; 10 evidence references; all cited ids exist in the data; all cited records belong to this case or its campaign's peer benchmarks; all dated citations are on or before 2026-07-03; no record after the cutoff was retrieved; all 1 eligible scopes reviewed; every funded line cites its own delivery records; deliveries named in the request were retrieved
- **Reasoning: pass** (deterministic): 2 decision metrics match an independent recomputation at the cutoff; every funded line has a decision metric; 1 analyzed comparisons are the case's own and complete by the cutoff; no element credited from a multi-change comparison; all completed comparisons were analyzed; proposed tests name their arms, what is held fixed and a decision rule; 1 creative recommendations backed by retrieved evidence
- **Decision: pass** (deterministic): allocated 160 + unallocated 0 = budget 160; all funded scopes are the case's eligible scopes; scope caps and binding ad limits respected; every funded line has confirmed outcomes and meets substitution_rate <= 10%; all 1 accepted constraints quote the request or a current limit note; 1 case constraints respected; plan matches the reference ranking for cost_per_outcome
- Model-judged (semantic): not judged.

### case_436: PASS · quality 100 · completeness 100

- Steps: get_request → get_brief → get_scopes → get_ab_tests → query_performance×2 → set_constraints → run_allocator → query_performance×2 → plan submitted by model
- **Evidence: pass** (deterministic): brief for campaign_15 was retrieved; 6 evidence references; all cited ids exist in the data; all cited records belong to this case or its campaign's peer benchmarks; all dated citations are on or before 2026-12-17; no record after the cutoff was retrieved; all 2 eligible scopes reviewed; every funded line cites its own delivery records; deliveries named in the request were retrieved
- **Reasoning: pass** (deterministic): 2 decision metrics match an independent recomputation at the cutoff; every funded line has a decision metric; no element credited from a multi-change comparison; all completed comparisons were analyzed; all 6 cited ids were returned by the agent's tools; every reported number is a retrieved value or one calculation step from two of them; rationale addresses the secondary limit
- **Decision: pass** (deterministic): allocated 72 + unallocated 73 = budget 145; all funded scopes are the case's eligible scopes; scope caps and binding ad limits respected; every funded line has confirmed outcomes and meets stock_related_cancellation_rate <= 8%; all 2 accepted constraints quote the request or a current limit note; 2 case constraints respected; plan matches the reference ranking for cost_per_outcome
- Model-judged (semantic): not judged.

### case_437: PASS · quality 100 · completeness 100

- Steps: get_request → get_brief → get_scopes → get_ab_tests → query_performance×4 → inspect_creative×2 → set_constraints → run_allocator → query_performance → plan submitted by model
- **Evidence: pass** (deterministic): brief for campaign_27 was retrieved; 8 evidence references; all cited ids exist in the data; all cited records belong to this case or its campaign's peer benchmarks; all dated citations are on or before 2026-05-08; no record after the cutoff was retrieved; all 1 eligible scopes reviewed; every funded line cites its own delivery records; deliveries named in the request were retrieved
- **Reasoning: pass** (deterministic): 2 decision metrics match an independent recomputation at the cutoff; every funded line has a decision metric; 1 analyzed comparisons are the case's own and complete by the cutoff; no element credited from a multi-change comparison; all completed comparisons were analyzed; 1 creative recommendations backed by retrieved evidence; all 10 cited ids were returned by the agent's tools; every reported nu
- **Decision: pass** (deterministic): allocated 160 + unallocated 0 = budget 160; all funded scopes are the case's eligible scopes; scope caps and binding ad limits respected; every funded line has confirmed outcomes and meets featured_bar_substitution_rate <= 10%; plan matches the reference ranking for cost_per_outcome
- Model-judged (semantic): not judged.

### case_438: PASS · quality 100 · completeness 100

- Steps: get_request → get_brief → get_scopes → get_ab_tests → query_performance×4 → inspect_creative×2 → set_constraints → run_allocator → query_performance → plan submitted by model
- **Evidence: pass** (deterministic): brief for campaign_13 was retrieved; 11 evidence references; all cited ids exist in the data; all cited records belong to this case or its campaign's peer benchmarks; all dated citations are on or before 2026-04-10; no record after the cutoff was retrieved; all 1 eligible scopes reviewed; every funded line cites its own delivery records; deliveries named in the request were retrieved
- **Reasoning: pass** (deterministic): 2 decision metrics match an independent recomputation at the cutoff; every funded line has a decision metric; 1 analyzed comparisons are the case's own and complete by the cutoff; no element credited from a multi-change comparison; all completed comparisons were analyzed; 1 creative recommendations backed by retrieved evidence; all 13 cited ids were returned by the agent's tools; every reported nu
- **Decision: pass** (deterministic): allocated 135 + unallocated 0 = budget 135; all funded scopes are the case's eligible scopes; scope caps and binding ad limits respected; every funded line has confirmed outcomes and meets two_channel_publication_failure_rate <= 12%; plan matches the reference ranking for cost_per_outcome
- Model-judged (semantic): not judged.

### case_440: PASS · quality 100 · completeness 100

- Steps: get_request → get_brief → get_scopes → get_ab_tests → query_performance → query_performance(error)×2 → set_constraints → run_allocator → query_performance → plan submitted by model
- **Evidence: pass** (deterministic): brief for campaign_06 was retrieved; 7 evidence references; all cited ids exist in the data; all cited records belong to this case or its campaign's peer benchmarks; all dated citations are on or before 2026-03-13; no record after the cutoff was retrieved; all 1 eligible scopes reviewed; every funded line cites its own delivery records; deliveries named in the request were retrieved
- **Reasoning: pass** (deterministic): 2 decision metrics match an independent recomputation at the cutoff; every funded line has a decision metric; no element credited from a multi-change comparison; all completed comparisons were analyzed; all 7 cited ids were returned by the agent's tools; every reported number is a retrieved value or one calculation step from two of them; rationale addresses the secondary limit
- **Decision: pass** (deterministic): allocated 138 + unallocated 7 = budget 145; all funded scopes are the case's eligible scopes; scope caps and binding ad limits respected; every funded line has confirmed outcomes and meets number_transfer_failure_rate <= 10%; 1 request-text constraints respected: at_most_one; all 3 accepted constraints quote the request or a current limit note; 3 case constraints respected; plan matches the refere
- Model-judged (semantic): not judged.

### case_441: PASS · quality 100 · completeness 100

- Steps: get_request → get_brief → get_scopes → get_ab_tests → query_performance×2 → inspect_creative×2 → set_constraints → run_allocator → query_performance×2 → plan submitted by model
- **Evidence: pass** (deterministic): brief for campaign_10 was retrieved; 9 evidence references; all cited ids exist in the data; all cited records belong to this case or its campaign's peer benchmarks; all dated citations are on or before 2026-08-20; no record after the cutoff was retrieved; all 2 eligible scopes reviewed; every funded line cites its own delivery records; deliveries named in the request were retrieved
- **Reasoning: pass** (deterministic): 3 decision metrics match an independent recomputation at the cutoff; every funded line has a decision metric; no element credited from a multi-change comparison; all completed comparisons were analyzed; 1 creative recommendations backed by retrieved evidence; all 10 cited ids were returned by the agent's tools; every reported number is a retrieved value or one calculation step from two of them; ra
- **Decision: pass** (deterministic): allocated 95 + unallocated 25 = budget 120; all funded scopes are the case's eligible scopes; scope caps and binding ad limits respected; every funded line has confirmed outcomes and meets failed_guide_delivery_rate <= 8%; plan matches the reference ranking for cost_per_outcome
- Model-judged (semantic): not judged.

### case_442: PASS · quality 100 · completeness 100

- Steps: get_request → get_brief → get_scopes → get_ab_tests → query_performance×2 → set_constraints → run_allocator → query_performance×2 → plan submitted by model
- **Evidence: pass** (deterministic): brief for campaign_03 was retrieved; 7 evidence references; all cited ids exist in the data; all cited records belong to this case or its campaign's peer benchmarks; all dated citations are on or before 2026-06-02; no record after the cutoff was retrieved; all 2 eligible scopes reviewed; every funded line cites its own delivery records; deliveries named in the request were retrieved
- **Reasoning: pass** (deterministic): 3 decision metrics match an independent recomputation at the cutoff; every funded line has a decision metric; no element credited from a multi-change comparison; all completed comparisons were analyzed; all 7 cited ids were returned by the agent's tools; every reported number is a retrieved value or one calculation step from two of them; rationale addresses the secondary limit
- **Decision: pass** (deterministic): allocated 120 + unallocated 0 = budget 120; all funded scopes are the case's eligible scopes; scope caps and binding ad limits respected; every funded line has confirmed outcomes and meets seven_day_uninstall_rate <= 10%; 1 request-text constraints respected: stated_amount; all 2 accepted constraints quote the request or a current limit note; 2 case constraints respected; plan matches the referenc
- Model-judged (semantic): not judged.

### case_443: PASS · quality 100 · completeness 100

- Steps: get_request → get_brief → get_scopes → get_ab_tests → query_performance×2 → set_constraints → run_allocator → query_performance×2 → plan submitted by model
- **Evidence: pass** (deterministic): brief for campaign_14 was retrieved; 9 evidence references; all cited ids exist in the data; all cited records belong to this case or its campaign's peer benchmarks; all dated citations are on or before 2026-09-16; no record after the cutoff was retrieved; all 2 eligible scopes reviewed; every funded line cites its own delivery records; deliveries named in the request were retrieved
- **Reasoning: pass** (deterministic): 2 decision metrics match an independent recomputation at the cutoff; every funded line has a decision metric; no element credited from a multi-change comparison; all completed comparisons were analyzed; all 9 cited ids were returned by the agent's tools; every reported number is a retrieved value or one calculation step from two of them; rationale addresses the secondary limit
- **Decision: pass** (deterministic): allocated 140 + unallocated 0 = budget 140; all funded scopes are the case's eligible scopes; scope caps and binding ad limits respected; every funded line has confirmed outcomes and meets install_eligibility_rejection_rate <= 5%; plan matches the reference ranking for cost_per_outcome
- Model-judged (semantic): not judged.

### case_444: PASS · quality 100 · completeness 100

- Steps: get_request → get_brief → get_scopes → get_ab_tests → query_performance×2 → set_constraints → run_allocator → query_performance×2 → inspect_creative×2 → query_performance×2 → plan submitted by model after one verifier retry
- **Evidence: pass** (deterministic): brief for campaign_19 was retrieved; 10 evidence references; all cited ids exist in the data; all cited records belong to this case or its campaign's peer benchmarks; all dated citations are on or before 2026-11-18; no record after the cutoff was retrieved; all 2 eligible scopes reviewed; every funded line cites its own delivery records; deliveries named in the request were retrieved
- **Reasoning: pass** (deterministic): 3 decision metrics match an independent recomputation at the cutoff; every funded line has a decision metric; no element credited from a multi-change comparison; all completed comparisons were analyzed; 2 creative recommendations backed by retrieved evidence; all 12 cited ids were returned by the agent's tools; every reported number is a retrieved value or one calculation step from two of them; ra
- **Decision: pass** (deterministic): allocated 95 + unallocated 25 = budget 120; all funded scopes are the case's eligible scopes; scope caps and binding ad limits respected; every funded line has confirmed outcomes and meets first_order_delivery_failure_rate <= 10%; plan matches the reference ranking for cost_per_outcome
- Model-judged (semantic): not judged.

### case_446: PASS · quality 100 · completeness 100

- Steps: get_request → get_brief → get_scopes → get_ab_tests → query_performance×2 → inspect_creative×2 → set_constraints → run_allocator → estimate_test_cost → query_performance×2 → plan submitted by model
- **Evidence: pass** (deterministic): brief for campaign_22 was retrieved; 11 evidence references; all cited ids exist in the data; all cited records belong to this case or its campaign's peer benchmarks; all dated citations are on or before 2026-07-22; no record after the cutoff was retrieved; all 2 eligible scopes reviewed; every funded line cites its own delivery records; deliveries named in the request were retrieved
- **Reasoning: pass** (deterministic): 3 decision metrics match an independent recomputation at the cutoff; every funded line has a decision metric; no element credited from a multi-change comparison; all completed comparisons were analyzed; proposed test cost and timing check out against the request; proposed tests name their arms, what is held fixed and a decision rule; 1 creative recommendations backed by retrieved evidence; all 12 
- **Decision: pass** (deterministic): allocated 122 + unallocated 54 = budget 176; all funded scopes are the case's eligible scopes; scope caps and binding ad limits respected; every funded line has confirmed outcomes and meets paid_pickup_cancellation_rate <= 8%; all 1 accepted constraints quote the request or a current limit note; 1 case constraints respected; plan matches the reference ranking for cost_per_outcome
- Model-judged (semantic): not judged.

### case_447: PASS · quality 100 · completeness 100

- Steps: get_request → get_brief → get_scopes → get_ab_tests → query_performance×3 → run_allocator → query_performance → plan submitted by model
- **Evidence: pass** (deterministic): brief for campaign_01 was retrieved; 11 evidence references; all cited ids exist in the data; all cited records belong to this case or its campaign's peer benchmarks; all dated citations are on or before 2026-01-30; no record after the cutoff was retrieved; all 1 eligible scopes reviewed; every funded line cites its own delivery records; deliveries named in the request were retrieved
- **Reasoning: pass** (deterministic): 2 decision metrics match an independent recomputation at the cutoff; every funded line has a decision metric; no element credited from a multi-change comparison; all completed comparisons were analyzed; all 11 cited ids were returned by the agent's tools; every reported number is a retrieved value or one calculation step from two of them; rationale addresses the secondary limit
- **Decision: pass** (deterministic): allocated 120 + unallocated 0 = budget 120; all funded scopes are the case's eligible scopes; scope caps and binding ad limits respected; every funded line has confirmed outcomes and meets kit_eligibility_rejection_rate <= 12%; plan matches the reference ranking for cost_per_outcome
- Model-judged (semantic): not judged.

### case_448: PASS · quality 100 · completeness 100

- Steps: get_request → get_brief → get_scopes → get_ab_tests → query_performance×2 → set_constraints → run_allocator → query_performance → plan submitted by model
- **Evidence: pass** (deterministic): brief for campaign_21 was retrieved; 7 evidence references; all cited ids exist in the data; all cited records belong to this case or its campaign's peer benchmarks; all dated citations are on or before 2026-10-18; no record after the cutoff was retrieved; all 1 eligible scopes reviewed; every funded line cites its own delivery records; deliveries named in the request were retrieved
- **Reasoning: pass** (deterministic): 2 decision metrics match an independent recomputation at the cutoff; every funded line has a decision metric; no element credited from a multi-change comparison; all completed comparisons were analyzed; all 7 cited ids were returned by the agent's tools; every reported number is a retrieved value or one calculation step from two of them; rationale addresses the secondary limit
- **Decision: pass** (deterministic): allocated 130 + unallocated 0 = budget 130; all funded scopes are the case's eligible scopes; scope caps and binding ad limits respected; every funded line has confirmed outcomes and meets seven_day_uninstall_rate <= 10%; all 1 accepted constraints quote the request or a current limit note; 1 case constraints respected; plan matches the reference ranking for cost_per_outcome
- Model-judged (semantic): not judged.

### case_449: PASS · quality 80 · completeness 80

- Steps: get_request → get_brief → get_scopes → get_ab_tests → query_performance×5 → set_constraints → run_allocator → query_performance → inspect_creative → query_performance → plan submitted by model after one verifier retry
- **Evidence: pass** (deterministic): brief for campaign_20 was retrieved; 9 evidence references; all cited ids exist in the data; all cited records belong to this case or its campaign's peer benchmarks; all dated citations are on or before 2026-09-26; no record after the cutoff was retrieved; all 1 eligible scopes reviewed; every funded line cites its own delivery records; deliveries named in the request were retrieved
- **Reasoning: pass** (deterministic): 2 decision metrics match an independent recomputation at the cutoff; every funded line has a decision metric; 1 analyzed comparisons are the case's own and complete by the cutoff; no element credited from a multi-change comparison; all completed comparisons were analyzed; 2 creative recommendations backed by retrieved evidence; all 12 cited ids were returned by the agent's tools; every reported nu
- **Decision: pass** (deterministic): allocated 125 + unallocated 0 = budget 125; all funded scopes are the case's eligible scopes; scope caps and binding ad limits respected; every funded line has confirmed outcomes and meets eligible_air_monarch_iv_return_rate <= 10%; plan matches the reference ranking for cost_per_outcome
- Quality deductions: -20 missing proposed test: request asks for a test ("propose one way to reduce the return risk in a follow-up")
- Model-judged (semantic): not judged.

### case_450: PASS · quality 100 · completeness 100

- Steps: get_request → get_brief → get_scopes → get_ab_tests → query_performance×3 → run_allocator → query_performance×2 → plan submitted by model
- **Evidence: pass** (deterministic): brief for campaign_27 was retrieved; 6 evidence references; all cited ids exist in the data; all cited records belong to this case or its campaign's peer benchmarks; all dated citations are on or before 2026-05-08; no record after the cutoff was retrieved; all 2 eligible scopes reviewed; every funded line cites its own delivery records; deliveries named in the request were retrieved
- **Reasoning: pass** (deterministic): 4 decision metrics match an independent recomputation at the cutoff; every funded line has a decision metric; no element credited from a multi-change comparison; all completed comparisons were analyzed; all 6 cited ids were returned by the agent's tools; every reported number is a retrieved value or one calculation step from two of them; rationale addresses the secondary limit
- **Decision: pass** (deterministic): allocated 160 + unallocated 0 = budget 160; all funded scopes are the case's eligible scopes; scope caps and binding ad limits respected; every funded line has confirmed outcomes and meets featured_bar_substitution_rate <= 10%; plan matches the reference ranking for cost_per_outcome
- Model-judged (semantic): not judged.

### case_451: PASS · quality 100 · completeness 100

- Steps: get_request → get_brief → get_scopes → get_ab_tests → query_performance×2 → inspect_creative×3 → get_video_segments×3 → set_constraints → run_allocator → query_performance → plan submitted by model
- **Evidence: pass** (deterministic): brief for campaign_11 was retrieved; 7 evidence references; all cited ids exist in the data; all cited records belong to this case or its campaign's peer benchmarks; all dated citations are on or before 2026-12-18; no record after the cutoff was retrieved; all 1 eligible scopes reviewed; every funded line cites its own delivery records; deliveries named in the request were retrieved
- **Reasoning: pass** (deterministic): 2 decision metrics match an independent recomputation at the cutoff; every funded line has a decision metric; no element credited from a multi-change comparison; all completed comparisons were analyzed; proposed tests name their arms, what is held fixed and a decision rule; 1 creative recommendations backed by retrieved evidence; all 8 cited ids were returned by the agent's tools; every reported n
- **Decision: pass** (deterministic): allocated 125 + unallocated 0 = budget 125; all funded scopes are the case's eligible scopes; scope caps and binding ad limits respected; every funded line has confirmed outcomes and meets late_gift_delivery_rate <= 8%; all 1 accepted constraints quote the request or a current limit note; 1 case constraints respected; plan matches the reference ranking for net_value
- Model-judged (semantic): not judged.

### case_452: PASS · quality 100 · completeness 100

- Steps: get_request → get_brief → get_scopes → get_ab_tests → query_performance×2 → inspect_creative×3 → set_constraints → run_allocator×2 → query_performance×2 → plan submitted by model
- **Evidence: pass** (deterministic): brief for campaign_16 was retrieved; 6 evidence references; all cited ids exist in the data; all cited records belong to this case or its campaign's peer benchmarks; all dated citations are on or before 2026-05-21; no record after the cutoff was retrieved; all 2 eligible scopes reviewed; every funded line cites its own delivery records; deliveries named in the request were retrieved
- **Reasoning: pass** (deterministic): 2 decision metrics match an independent recomputation at the cutoff; every funded line has a decision metric; no element credited from a multi-change comparison; all completed comparisons were analyzed; proposed tests name their arms, what is held fixed and a decision rule; 1 creative recommendations backed by retrieved evidence; all 7 cited ids were returned by the agent's tools; every reported n
- **Decision: pass** (deterministic): allocated 150 + unallocated 0 = budget 150; all funded scopes are the case's eligible scopes; scope caps and binding ad limits respected; every funded line has confirmed outcomes and meets invalid_campaign_code_rate <= 10%; all 1 accepted constraints quote the request or a current limit note; 1 case constraints respected; plan departs from the unconstrained reference because of c1:require_creative
- Model-judged (semantic): not judged.

### case_453: PASS · quality 100 · completeness 100

- Steps: get_request → get_brief → get_scopes → get_ab_tests → query_performance → inspect_creative×2 → set_constraints → run_allocator → query_performance → plan submitted by model
- **Evidence: pass** (deterministic): brief for campaign_21 was retrieved; 6 evidence references; all cited ids exist in the data; all cited records belong to this case or its campaign's peer benchmarks; all dated citations are on or before 2026-10-18; no record after the cutoff was retrieved; all 1 eligible scopes reviewed; every funded line cites its own delivery records; deliveries named in the request were retrieved
- **Reasoning: pass** (deterministic): 2 decision metrics match an independent recomputation at the cutoff; every funded line has a decision metric; no element credited from a multi-change comparison; all completed comparisons were analyzed; all 6 cited ids were returned by the agent's tools; every reported number is a retrieved value or one calculation step from two of them; rationale addresses the secondary limit
- **Decision: pass** (deterministic): allocated 130 + unallocated 0 = budget 130; all funded scopes are the case's eligible scopes; scope caps and binding ad limits respected; every funded line has confirmed outcomes and meets seven_day_uninstall_rate <= 10%; 1 request-text constraints respected: stated_amount; plan matches the reference ranking for cost_per_outcome
- Model-judged (semantic): not judged.

### case_454: PASS · quality 100 · completeness 100

- Steps: get_request → get_brief → get_scopes → get_ab_tests → query_performance → inspect_creative×2 → query_performance×2 → set_constraints → run_allocator → query_performance → plan submitted by model
- **Evidence: pass** (deterministic): brief for campaign_08 was retrieved; 11 evidence references; all cited ids exist in the data; all cited records belong to this case or its campaign's peer benchmarks; all dated citations are on or before 2026-11-06; no record after the cutoff was retrieved; all 1 eligible scopes reviewed; every funded line cites its own delivery records; deliveries named in the request were retrieved
- **Reasoning: pass** (deterministic): 2 decision metrics match an independent recomputation at the cutoff; every funded line has a decision metric; 1 analyzed comparisons are the case's own and complete by the cutoff; no element credited from a multi-change comparison; all completed comparisons were analyzed; proposed tests name their arms, what is held fixed and a decision rule; 2 creative recommendations backed by retrieved evidence
- **Decision: pass** (deterministic): allocated 155 + unallocated 0 = budget 155; all funded scopes are the case's eligible scopes; scope caps and binding ad limits respected; every funded line has confirmed outcomes and meets invalid_estimate_rate <= 8%; all 1 accepted constraints quote the request or a current limit note; 1 case constraints respected; plan matches the reference ranking for cost_per_outcome
- Model-judged (semantic): not judged.

### case_455: PASS · quality 100 · completeness 100

- Steps: get_request → get_brief → get_scopes → get_ab_tests → query_performance×3 → inspect_creative×2 → set_constraints → run_allocator → query_performance → plan submitted by model
- **Evidence: pass** (deterministic): brief for campaign_19 was retrieved; 10 evidence references; all cited ids exist in the data; all cited records belong to this case or its campaign's peer benchmarks; all dated citations are on or before 2026-11-19; no record after the cutoff was retrieved; all 1 eligible scopes reviewed; every funded line cites its own delivery records; deliveries named in the request were retrieved
- **Reasoning: pass** (deterministic): 2 decision metrics match an independent recomputation at the cutoff; every funded line has a decision metric; 1 analyzed comparisons are the case's own and complete by the cutoff; no element credited from a multi-change comparison; all completed comparisons were analyzed; proposed tests name their arms, what is held fixed and a decision rule; 1 creative recommendations backed by retrieved evidence
- **Decision: pass** (deterministic): allocated 120 + unallocated 0 = budget 120; all funded scopes are the case's eligible scopes; scope caps and binding ad limits respected; every funded line has confirmed outcomes and meets first_order_delivery_failure_rate <= 10%; all 3 accepted constraints quote the request or a current limit note; 3 case constraints respected; plan departs from the unconstrained reference because of c1:require_c
- Model-judged (semantic): not judged.

### case_456: PASS · quality 100 · completeness 100

- Steps: get_request → get_brief → get_scopes → get_ab_tests → query_performance → inspect_creative×2 → get_video_segments×2 → query_performance×2 → set_constraints×2 → run_allocator → query_performance → plan submitted by model
- **Evidence: pass** (deterministic): brief for campaign_09 was retrieved; 17 evidence references; all cited ids exist in the data; all cited records belong to this case or its campaign's peer benchmarks; all dated citations are on or before 2026-03-26; no record after the cutoff was retrieved; all 1 eligible scopes reviewed; every funded line cites its own delivery records; deliveries named in the request were retrieved
- **Reasoning: pass** (deterministic): 2 decision metrics match an independent recomputation at the cutoff; every funded line has a decision metric; 1 analyzed comparisons are the case's own and complete by the cutoff; no element credited from a multi-change comparison; all completed comparisons were analyzed; proposed tests name their arms, what is held fixed and a decision rule; 2 creative recommendations backed by retrieved evidence
- **Decision: pass** (deterministic): allocated 160 + unallocated 0 = budget 160; all funded scopes are the case's eligible scopes; scope caps and binding ad limits respected; every funded line has confirmed outcomes and meets eligible_fold8_return_rate <= 10%; plan departs from the unconstrained reference because of excluded ['ad_195']
- Model-judged (semantic): not judged.

### case_457: PASS · quality 100 · completeness 100

- Steps: get_request → get_brief → get_scopes → get_ab_tests → query_performance×4 → inspect_creative×2 → set_constraints → run_allocator → query_performance → plan submitted by model
- **Evidence: pass** (deterministic): brief for campaign_16 was retrieved; 12 evidence references; all cited ids exist in the data; all cited records belong to this case or its campaign's peer benchmarks; all dated citations are on or before 2026-05-22; no record after the cutoff was retrieved; all 1 eligible scopes reviewed; every funded line cites its own delivery records; deliveries named in the request were retrieved
- **Reasoning: pass** (deterministic): 2 decision metrics match an independent recomputation at the cutoff; every funded line has a decision metric; 1 analyzed comparisons are the case's own and complete by the cutoff; no element credited from a multi-change comparison; all completed comparisons were analyzed; 1 creative recommendations backed by retrieved evidence; all 14 cited ids were returned by the agent's tools; every reported nu
- **Decision: pass** (deterministic): allocated 150 + unallocated 0 = budget 150; all funded scopes are the case's eligible scopes; scope caps and binding ad limits respected; every funded line has confirmed outcomes and meets invalid_campaign_code_rate <= 10%; all 2 accepted constraints quote the request or a current limit note; 2 case constraints respected; plan matches the reference ranking for cost_per_outcome
- Model-judged (semantic): not judged.

### case_458: PASS · quality 100 · completeness 100

- Steps: get_request → get_brief → get_scopes → get_ab_tests → query_performance×2 → set_constraints → run_allocator → query_performance → plan submitted by model
- **Evidence: pass** (deterministic): brief for campaign_11 was retrieved; 7 evidence references; all cited ids exist in the data; all cited records belong to this case or its campaign's peer benchmarks; all dated citations are on or before 2026-12-19; no record after the cutoff was retrieved; all 1 eligible scopes reviewed; every funded line cites its own delivery records; deliveries named in the request were retrieved
- **Reasoning: pass** (deterministic): 2 decision metrics match an independent recomputation at the cutoff; every funded line has a decision metric; 1 analyzed comparisons are the case's own and complete by the cutoff; no element credited from a multi-change comparison; all completed comparisons were analyzed; 1 creative recommendations backed by retrieved evidence; all 9 cited ids were returned by the agent's tools; every reported num
- **Decision: pass** (deterministic): allocated 125 + unallocated 0 = budget 125; all funded scopes are the case's eligible scopes; scope caps and binding ad limits respected; every funded line has confirmed outcomes and meets late_gift_delivery_rate <= 8%; plan matches the reference ranking for net_value
- Model-judged (semantic): not judged.

### case_459: PASS · quality 100 · completeness 100

- Steps: get_request → get_brief → get_scopes → get_ab_tests → query_performance → inspect_creative×2 → set_constraints → run_allocator → query_performance → plan submitted by model
- **Evidence: pass** (deterministic): brief for campaign_05 was retrieved; 6 evidence references; all cited ids exist in the data; all cited records belong to this case or its campaign's peer benchmarks; all dated citations are on or before 2026-02-22; no record after the cutoff was retrieved; all 1 eligible scopes reviewed; every funded line cites its own delivery records; deliveries named in the request were retrieved
- **Reasoning: pass** (deterministic): 2 decision metrics match an independent recomputation at the cutoff; every funded line has a decision metric; no element credited from a multi-change comparison; all completed comparisons were analyzed; proposed tests name their arms, what is held fixed and a decision rule; 1 creative recommendations backed by retrieved evidence; all 7 cited ids were returned by the agent's tools; every reported n
- **Decision: pass** (deterministic): allocated 110 + unallocated 30 = budget 140; all funded scopes are the case's eligible scopes; scope caps and binding ad limits respected; every funded line has confirmed outcomes and meets failed_guide_delivery_rate <= 8%; plan matches the reference ranking for cost_per_outcome
- Model-judged (semantic): not judged.

### case_460: PASS · quality 100 · completeness 100

- Steps: get_request → get_brief → get_scopes → get_ab_tests → query_performance×3 → set_constraints → run_allocator → query_performance×2 → plan submitted by model
- **Evidence: pass** (deterministic): brief for campaign_26 was retrieved; 6 evidence references; all cited ids exist in the data; all cited records belong to this case or its campaign's peer benchmarks; all dated citations are on or before 2026-06-20; no record after the cutoff was retrieved; all 2 eligible scopes reviewed; every funded line cites its own delivery records; deliveries named in the request were retrieved
- **Reasoning: pass** (deterministic): 4 decision metrics match an independent recomputation at the cutoff; every funded line has a decision metric; no element credited from a multi-change comparison; all completed comparisons were analyzed; all 6 cited ids were returned by the agent's tools; every reported number is a retrieved value or one calculation step from two of them; rationale addresses the secondary limit
- **Decision: pass** (deterministic): allocated 155 + unallocated 0 = budget 155; all funded scopes are the case's eligible scopes; scope caps and binding ad limits respected; every funded line has confirmed outcomes and meets coastal_collection_return_rate <= 8%; plan matches the reference ranking for net_value
- Model-judged (semantic): not judged.

### case_461: PASS · quality 100 · completeness 100

- Steps: get_request → get_brief → get_scopes → get_ab_tests → query_performance → set_constraints → run_allocator → query_performance → plan submitted by model
- **Evidence: pass** (deterministic): brief for campaign_21 was retrieved; 8 evidence references; all cited ids exist in the data; all cited records belong to this case or its campaign's peer benchmarks; all dated citations are on or before 2026-10-18; no record after the cutoff was retrieved; all 1 eligible scopes reviewed; every funded line cites its own delivery records; deliveries named in the request were retrieved
- **Reasoning: pass** (deterministic): 2 decision metrics match an independent recomputation at the cutoff; every funded line has a decision metric; no element credited from a multi-change comparison; all completed comparisons were analyzed; all 8 cited ids were returned by the agent's tools; every reported number is a retrieved value or one calculation step from two of them; rationale addresses the secondary limit
- **Decision: pass** (deterministic): allocated 130 + unallocated 0 = budget 130; all funded scopes are the case's eligible scopes; scope caps and binding ad limits respected; every funded line has confirmed outcomes and meets seven_day_uninstall_rate <= 10%; 1 request-text constraints respected: stated_amount; all 1 accepted constraints quote the request or a current limit note; 1 case constraints respected; plan matches the referenc
- Model-judged (semantic): not judged.

### case_462: PASS · quality 100 · completeness 100

- Steps: get_request → get_brief → get_scopes → get_ab_tests → query_performance×2 → set_constraints → run_allocator → query_performance×2 → plan submitted by model
- **Evidence: pass** (deterministic): brief for campaign_02 was retrieved; 5 evidence references; all cited ids exist in the data; all cited records belong to this case or its campaign's peer benchmarks; all dated citations are on or before 2026-12-17; no record after the cutoff was retrieved; all 2 eligible scopes reviewed; every funded line cites its own delivery records; deliveries named in the request were retrieved
- **Reasoning: pass** (deterministic): 2 decision metrics match an independent recomputation at the cutoff; every funded line has a decision metric; no element credited from a multi-change comparison; all completed comparisons were analyzed; all 5 cited ids were returned by the agent's tools; every reported number is a retrieved value or one calculation step from two of them; rationale addresses the secondary limit
- **Decision: pass** (deterministic): allocated 62 + unallocated 63 = budget 125; all funded scopes are the case's eligible scopes; scope caps and binding ad limits respected; every funded line has confirmed outcomes and meets late_gift_fulfillment_rate <= 6%; all 1 accepted constraints quote the request or a current limit note; 1 case constraints respected; plan matches the reference ranking for max_confirmed_outcomes
- Model-judged (semantic): not judged.

### case_463: PASS · quality 100 · completeness 100

- Steps: get_request → get_brief → get_scopes → get_ab_tests → query_performance×5 → set_constraints → run_allocator → query_performance×2 → inspect_creative×2 → query_performance×2 → plan submitted by model after one verifier retry
- **Evidence: pass** (deterministic): brief for campaign_20 was retrieved; 10 evidence references; all cited ids exist in the data; all cited records belong to this case or its campaign's peer benchmarks; all dated citations are on or before 2026-09-24; no record after the cutoff was retrieved; all 2 eligible scopes reviewed; every funded line cites its own delivery records; deliveries named in the request were retrieved
- **Reasoning: pass** (deterministic): 3 decision metrics match an independent recomputation at the cutoff; every funded line has a decision metric; no element credited from a multi-change comparison; all completed comparisons were analyzed; 2 creative recommendations backed by retrieved evidence; all 12 cited ids were returned by the agent's tools; every reported number is a retrieved value or one calculation step from two of them; ra
- **Decision: pass** (deterministic): allocated 97 + unallocated 28 = budget 125; all funded scopes are the case's eligible scopes; scope caps and binding ad limits respected; every funded line has confirmed outcomes and meets eligible_air_monarch_iv_return_rate <= 10%; plan matches the reference ranking for cost_per_outcome
- Model-judged (semantic): not judged.

### case_464: PASS · quality 100 · completeness 100

- Steps: get_request → get_brief → get_scopes → get_ab_tests → query_performance×5 → set_constraints → run_allocator → query_performance → plan submitted by model
- **Evidence: pass** (deterministic): brief for campaign_02 was retrieved; 7 evidence references; all cited ids exist in the data; all cited records belong to this case or its campaign's peer benchmarks; all dated citations are on or before 2026-12-19; no record after the cutoff was retrieved; all 1 eligible scopes reviewed; every funded line cites its own delivery records; deliveries named in the request were retrieved
- **Reasoning: pass** (deterministic): 2 decision metrics match an independent recomputation at the cutoff; every funded line has a decision metric; no element credited from a multi-change comparison; all completed comparisons were analyzed; all 7 cited ids were returned by the agent's tools; every reported number is a retrieved value or one calculation step from two of them; rationale addresses the secondary limit
- **Decision: pass** (deterministic): allocated 125 + unallocated 0 = budget 125; all funded scopes are the case's eligible scopes; scope caps and binding ad limits respected; every funded line has confirmed outcomes and meets late_gift_fulfillment_rate <= 6%; plan matches the reference ranking for max_confirmed_outcomes
- Model-judged (semantic): not judged.

### case_465: PASS · quality 100 · completeness 100

- Steps: get_request → get_brief → get_scopes → get_ab_tests → query_performance×2 → inspect_creative×3 → set_constraints → run_allocator → query_performance×2 → plan submitted by model
- **Evidence: pass** (deterministic): brief for campaign_08 was retrieved; 10 evidence references; all cited ids exist in the data; all cited records belong to this case or its campaign's peer benchmarks; all dated citations are on or before 2026-11-04; no record after the cutoff was retrieved; all 2 eligible scopes reviewed; every funded line cites its own delivery records; deliveries named in the request were retrieved
- **Reasoning: pass** (deterministic): 3 decision metrics match an independent recomputation at the cutoff; every funded line has a decision metric; no element credited from a multi-change comparison; all completed comparisons were analyzed; proposed tests name their arms, what is held fixed and a decision rule; 2 creative recommendations backed by retrieved evidence; all 12 cited ids were returned by the agent's tools; every reported 
- **Decision: pass** (deterministic): allocated 145 + unallocated 10 = budget 155; all funded scopes are the case's eligible scopes; scope caps and binding ad limits respected; every funded line has confirmed outcomes and meets invalid_estimate_rate <= 8%; 1 request-text constraints respected: stated_amount; all 2 accepted constraints quote the request or a current limit note; 2 case constraints respected; plan matches the reference r
- Model-judged (semantic): not judged.

### case_466: PASS · quality 100 · completeness 100

- Steps: get_request → get_brief → get_scopes → get_ab_tests → query_performance×2 → set_constraints → run_allocator → query_performance → plan submitted by model
- **Evidence: pass** (deterministic): brief for campaign_02 was retrieved; 6 evidence references; all cited ids exist in the data; all cited records belong to this case or its campaign's peer benchmarks; all dated citations are on or before 2026-12-20; no record after the cutoff was retrieved; all 1 eligible scopes reviewed; every funded line cites its own delivery records; deliveries named in the request were retrieved
- **Reasoning: pass** (deterministic): 2 decision metrics match an independent recomputation at the cutoff; every funded line has a decision metric; no element credited from a multi-change comparison; all completed comparisons were analyzed; all 6 cited ids were returned by the agent's tools; every reported number is a retrieved value or one calculation step from two of them; rationale addresses the secondary limit
- **Decision: pass** (deterministic): allocated 125 + unallocated 0 = budget 125; all funded scopes are the case's eligible scopes; scope caps and binding ad limits respected; every funded line has confirmed outcomes and meets late_gift_fulfillment_rate <= 6%; 1 request-text constraints respected: stated_amount; plan matches the reference ranking for max_confirmed_outcomes
- Model-judged (semantic): not judged.

### case_467: PASS · quality 100 · completeness 100

- Steps: get_request → get_brief → get_scopes → get_ab_tests → query_performance×2 → set_constraints → run_allocator → query_performance×2 → plan submitted by model
- **Evidence: pass** (deterministic): brief for campaign_03 was retrieved; 9 evidence references; all cited ids exist in the data; all cited records belong to this case or its campaign's peer benchmarks; all dated citations are on or before 2026-06-03; no record after the cutoff was retrieved; all 2 eligible scopes reviewed; every funded line cites its own delivery records; deliveries named in the request were retrieved
- **Reasoning: pass** (deterministic): 2 decision metrics match an independent recomputation at the cutoff; every funded line has a decision metric; no element credited from a multi-change comparison; all completed comparisons were analyzed; all 9 cited ids were returned by the agent's tools; every reported number is a retrieved value or one calculation step from two of them; rationale addresses the secondary limit
- **Decision: pass** (deterministic): allocated 130 + unallocated 0 = budget 130; all funded scopes are the case's eligible scopes; scope caps and binding ad limits respected; every funded line has confirmed outcomes and meets seven_day_uninstall_rate <= 10%; plan matches the reference ranking for cost_per_outcome
- Model-judged (semantic): not judged.

### case_468: PASS · quality 100 · completeness 100

- Steps: get_request → get_brief → get_scopes → get_ab_tests → query_performance×2 → set_constraints → run_allocator → query_performance×2 → plan submitted by model
- **Evidence: pass** (deterministic): brief for campaign_26 was retrieved; 8 evidence references; all cited ids exist in the data; all cited records belong to this case or its campaign's peer benchmarks; all dated citations are on or before 2026-06-18; no record after the cutoff was retrieved; all 2 eligible scopes reviewed; every funded line cites its own delivery records; deliveries named in the request were retrieved
- **Reasoning: pass** (deterministic): 2 decision metrics match an independent recomputation at the cutoff; every funded line has a decision metric; no element credited from a multi-change comparison; all completed comparisons were analyzed; all 8 cited ids were returned by the agent's tools; every reported number is a retrieved value or one calculation step from two of them; rationale addresses the secondary limit
- **Decision: pass** (deterministic): allocated 155 + unallocated 0 = budget 155; all funded scopes are the case's eligible scopes; scope caps and binding ad limits respected; every funded line has confirmed outcomes and meets coastal_collection_return_rate <= 8%; all 2 accepted constraints quote the request or a current limit note; 2 case constraints respected; plan matches the reference ranking for net_value
- Model-judged (semantic): not judged.

### case_469: PASS · quality 100 · completeness 100

- Steps: get_request → get_brief → get_scopes → get_ab_tests → query_performance×2 → set_constraints → run_allocator → query_performance×2 → plan submitted by model after one verifier retry
- **Evidence: pass** (deterministic): brief for campaign_08 was retrieved; 6 evidence references; all cited ids exist in the data; all cited records belong to this case or its campaign's peer benchmarks; all dated citations are on or before 2026-11-08; no record after the cutoff was retrieved; all 1 eligible scopes reviewed; every funded line cites its own delivery records; deliveries named in the request were retrieved
- **Reasoning: pass** (deterministic): 2 decision metrics match an independent recomputation at the cutoff; every funded line has a decision metric; no element credited from a multi-change comparison; all completed comparisons were analyzed; all 6 cited ids were returned by the agent's tools; every reported number is a retrieved value or one calculation step from two of them; rationale addresses the secondary limit
- **Decision: pass** (deterministic): allocated 155 + unallocated 0 = budget 155; all funded scopes are the case's eligible scopes; scope caps and binding ad limits respected; every funded line has confirmed outcomes and meets invalid_estimate_rate <= 8%; all 1 accepted constraints quote the request or a current limit note; 1 case constraints respected; plan matches the reference ranking for cost_per_outcome
- Model-judged (semantic): not judged.

### case_470: PASS · quality 100 · completeness 100

- Steps: get_request → get_brief → get_scopes → get_ab_tests → query_performance → inspect_creative×2 → set_constraints → run_allocator → query_performance → plan submitted by model
- **Evidence: pass** (deterministic): brief for campaign_22 was retrieved; 8 evidence references; all cited ids exist in the data; all cited records belong to this case or its campaign's peer benchmarks; all dated citations are on or before 2026-07-24; no record after the cutoff was retrieved; all 1 eligible scopes reviewed; every funded line cites its own delivery records; deliveries named in the request were retrieved
- **Reasoning: pass** (deterministic): 2 decision metrics match an independent recomputation at the cutoff; every funded line has a decision metric; no element credited from a multi-change comparison; all completed comparisons were analyzed; all 8 cited ids were returned by the agent's tools; every reported number is a retrieved value or one calculation step from two of them; rationale addresses the secondary limit
- **Decision: pass** (deterministic): allocated 0 + unallocated 135 = budget 135; all funded scopes are the case's eligible scopes; scope caps and binding ad limits respected; every funded line has confirmed outcomes and meets paid_pickup_cancellation_rate <= 8%; 1 request-text constraints respected: at_most_one; all 3 accepted constraints quote the request or a current limit note; 3 case constraints respected; plan matches the refere
- Model-judged (semantic): not judged.

### case_471: PASS · quality 100 · completeness 100

- Steps: get_request → get_brief → get_scopes → get_ab_tests → query_performance×3 → inspect_creative×2 → set_constraints → run_allocator → query_performance → plan submitted by model
- **Evidence: pass** (deterministic): brief for campaign_07 was retrieved; 8 evidence references; all cited ids exist in the data; all cited records belong to this case or its campaign's peer benchmarks; all dated citations are on or before 2026-05-16; no record after the cutoff was retrieved; all 1 eligible scopes reviewed; every funded line cites its own delivery records; deliveries named in the request were retrieved
- **Reasoning: pass** (deterministic): 2 decision metrics match an independent recomputation at the cutoff; every funded line has a decision metric; 1 analyzed comparisons are the case's own and complete by the cutoff; no element credited from a multi-change comparison; all completed comparisons were analyzed; 1 creative recommendations backed by retrieved evidence; all 10 cited ids were returned by the agent's tools; every reported nu
- **Decision: pass** (deterministic): allocated 150 + unallocated 0 = budget 150; all funded scopes are the case's eligible scopes; scope caps and binding ad limits respected; every funded line has confirmed outcomes and meets eligible_case_return_rate <= 10%; plan matches the reference ranking for cost_per_outcome
- Model-judged (semantic): not judged.

### case_472: PASS · quality 100 · completeness 100

- Steps: get_request → get_brief → get_scopes → get_ab_tests → query_performance×5 → inspect_creative×2 → set_constraints → run_allocator → query_performance×2 → plan submitted by model
- **Evidence: pass** (deterministic): brief for campaign_11 was retrieved; 9 evidence references; all cited ids exist in the data; all cited records belong to this case or its campaign's peer benchmarks; all dated citations are on or before 2026-12-17; no record after the cutoff was retrieved; all 2 eligible scopes reviewed; every funded line cites its own delivery records; deliveries named in the request were retrieved
- **Reasoning: pass** (deterministic): 3 decision metrics match an independent recomputation at the cutoff; every funded line has a decision metric; no element credited from a multi-change comparison; all completed comparisons were analyzed; all 9 cited ids were returned by the agent's tools; every reported number is a retrieved value or one calculation step from two of them; rationale addresses the secondary limit
- **Decision: pass** (deterministic): allocated 97 + unallocated 28 = budget 125; all funded scopes are the case's eligible scopes; scope caps and binding ad limits respected; every funded line has confirmed outcomes and meets late_gift_delivery_rate <= 8%; plan matches the reference ranking for net_value
- Model-judged (semantic): not judged.

### case_473: PASS · quality 100 · completeness 100

- Steps: get_request → get_brief → get_scopes → get_ab_tests → query_performance×2 → set_constraints → run_allocator → query_performance×2 → plan submitted by model
- **Evidence: pass** (deterministic): brief for campaign_08 was retrieved; 9 evidence references; all cited ids exist in the data; all cited records belong to this case or its campaign's peer benchmarks; all dated citations are on or before 2026-11-05; no record after the cutoff was retrieved; all 2 eligible scopes reviewed; every funded line cites its own delivery records; deliveries named in the request were retrieved
- **Reasoning: pass** (deterministic): 2 decision metrics match an independent recomputation at the cutoff; every funded line has a decision metric; no element credited from a multi-change comparison; all completed comparisons were analyzed; all 9 cited ids were returned by the agent's tools; every reported number is a retrieved value or one calculation step from two of them; rationale addresses the secondary limit
- **Decision: pass** (deterministic): allocated 77 + unallocated 78 = budget 155; all funded scopes are the case's eligible scopes; scope caps and binding ad limits respected; every funded line has confirmed outcomes and meets invalid_estimate_rate <= 8%; all 2 accepted constraints quote the request or a current limit note; 2 case constraints respected; plan matches the reference ranking for cost_per_outcome
- Model-judged (semantic): not judged.

### case_474: PASS · quality 100 · completeness 100

- Steps: get_request → get_brief → get_scopes → get_ab_tests → query_performance×3 → inspect_creative×2 → set_constraints → run_allocator → query_performance → plan submitted by model
- **Evidence: pass** (deterministic): brief for campaign_26 was retrieved; 10 evidence references; all cited ids exist in the data; all cited records belong to this case or its campaign's peer benchmarks; all dated citations are on or before 2026-06-20; no record after the cutoff was retrieved; all 1 eligible scopes reviewed; every funded line cites its own delivery records; deliveries named in the request were retrieved
- **Reasoning: pass** (deterministic): 2 decision metrics match an independent recomputation at the cutoff; every funded line has a decision metric; 1 analyzed comparisons are the case's own and complete by the cutoff; no element credited from a multi-change comparison; all completed comparisons were analyzed; 1 creative recommendations backed by retrieved evidence; all 12 cited ids were returned by the agent's tools; every reported nu
- **Decision: pass** (deterministic): allocated 155 + unallocated 0 = budget 155; all funded scopes are the case's eligible scopes; scope caps and binding ad limits respected; every funded line has confirmed outcomes and meets coastal_collection_return_rate <= 8%; plan matches the reference ranking for net_value
- Model-judged (semantic): not judged.

### case_477: PASS · quality 100 · completeness 100

- Steps: get_request → get_brief → get_scopes → get_ab_tests → query_performance → inspect_creative×2 → set_constraints → run_allocator → query_performance → plan submitted by model
- **Evidence: pass** (deterministic): brief for campaign_03 was retrieved; 10 evidence references; all cited ids exist in the data; all cited records belong to this case or its campaign's peer benchmarks; all dated citations are on or before 2026-06-04; no record after the cutoff was retrieved; all 1 eligible scopes reviewed; every funded line cites its own delivery records; deliveries named in the request were retrieved
- **Reasoning: pass** (deterministic): 2 decision metrics match an independent recomputation at the cutoff; every funded line has a decision metric; no element credited from a multi-change comparison; all completed comparisons were analyzed; all 10 cited ids were returned by the agent's tools; every reported number is a retrieved value or one calculation step from two of them; rationale addresses the secondary limit
- **Decision: pass** (deterministic): allocated 116 + unallocated 14 = budget 130; all funded scopes are the case's eligible scopes; scope caps and binding ad limits respected; every funded line has confirmed outcomes and meets seven_day_uninstall_rate <= 10%; 1 request-text constraints respected: at_most_one; all 4 accepted constraints quote the request or a current limit note; 4 case constraints respected; plan matches the reference
- Model-judged (semantic): not judged.

### case_479: PASS · quality 100 · completeness 100

- Steps: get_request → get_brief → get_scopes → get_ab_tests → query_performance → inspect_creative×2 → set_constraints → run_allocator → query_performance → plan submitted by model
- **Evidence: pass** (deterministic): brief for campaign_25 was retrieved; 7 evidence references; all cited ids exist in the data; all cited records belong to this case or its campaign's peer benchmarks; all dated citations are on or before 2026-07-17; no record after the cutoff was retrieved; all 1 eligible scopes reviewed; every funded line cites its own delivery records; deliveries named in the request were retrieved
- **Reasoning: pass** (deterministic): 2 decision metrics match an independent recomputation at the cutoff; every funded line has a decision metric; 1 analyzed comparisons are the case's own and complete by the cutoff; no element credited from a multi-change comparison; all completed comparisons were analyzed; 1 creative recommendations backed by retrieved evidence; all 9 cited ids were returned by the agent's tools; every reported num
- **Decision: pass** (deterministic): allocated 150 + unallocated 0 = budget 150; all funded scopes are the case's eligible scopes; scope caps and binding ad limits respected; every funded line has confirmed outcomes and meets eligible_soundgear_clips_return_rate <= 10%; plan matches the reference ranking for cost_per_outcome
- Model-judged (semantic): not judged.

### case_480: PASS · quality 100 · completeness 100

- Steps: get_request → get_brief → get_scopes → get_ab_tests → query_performance×2 → set_constraints → run_allocator → query_performance×2 → plan submitted by model
- **Evidence: pass** (deterministic): brief for campaign_13 was retrieved; 8 evidence references; all cited ids exist in the data; all cited records belong to this case or its campaign's peer benchmarks; all dated citations are on or before 2026-04-08; no record after the cutoff was retrieved; all 2 eligible scopes reviewed; every funded line cites its own delivery records; deliveries named in the request were retrieved
- **Reasoning: pass** (deterministic): 2 decision metrics match an independent recomputation at the cutoff; every funded line has a decision metric; no element credited from a multi-change comparison; all completed comparisons were analyzed; all 8 cited ids were returned by the agent's tools; every reported number is a retrieved value or one calculation step from two of them; rationale addresses the secondary limit
- **Decision: pass** (deterministic): allocated 135 + unallocated 0 = budget 135; all funded scopes are the case's eligible scopes; scope caps and binding ad limits respected; every funded line has confirmed outcomes and meets two_channel_publication_failure_rate <= 12%; plan matches the reference ranking for cost_per_outcome
- Model-judged (semantic): not judged.

### case_481: PASS · quality 100 · completeness 100

- Steps: get_request → get_brief → get_scopes → get_ab_tests → query_performance → inspect_creative×2 → set_constraints → run_allocator → query_performance → plan submitted by model
- **Evidence: pass** (deterministic): brief for campaign_23 was retrieved; 5 evidence references; all cited ids exist in the data; all cited records belong to this case or its campaign's peer benchmarks; all dated citations are on or before 2026-10-25; no record after the cutoff was retrieved; all 1 eligible scopes reviewed; every funded line cites its own delivery records; deliveries named in the request were retrieved
- **Reasoning: pass** (deterministic): 2 decision metrics match an independent recomputation at the cutoff; every funded line has a decision metric; no element credited from a multi-change comparison; all completed comparisons were analyzed; 1 creative recommendations backed by retrieved evidence; all 6 cited ids were returned by the agent's tools; every reported number is a retrieved value or one calculation step from two of them; rat
- **Decision: pass** (deterministic): allocated 140 + unallocated 0 = budget 140; all funded scopes are the case's eligible scopes; scope caps and binding ad limits respected; every funded line has confirmed outcomes and meets live_mode_misrouting_rate <= 2%; 1 request-text constraints respected: stated_amount; all 1 accepted constraints quote the request or a current limit note; 1 case constraints respected; plan matches the referenc
- Model-judged (semantic): not judged.

### case_482: PASS · quality 100 · completeness 100

- Steps: get_request → get_brief → get_scopes → get_ab_tests → query_performance×2 → inspect_creative → set_constraints → run_allocator → query_performance → plan submitted by model
- **Evidence: pass** (deterministic): brief for campaign_22 was retrieved; 8 evidence references; all cited ids exist in the data; all cited records belong to this case or its campaign's peer benchmarks; all dated citations are on or before 2026-07-22; no record after the cutoff was retrieved; all 1 eligible scopes reviewed; every funded line cites its own delivery records; deliveries named in the request were retrieved
- **Reasoning: pass** (deterministic): 2 decision metrics match an independent recomputation at the cutoff; every funded line has a decision metric; no element credited from a multi-change comparison; all completed comparisons were analyzed; proposed tests name their arms, what is held fixed and a decision rule; 1 creative recommendations backed by retrieved evidence; all 9 cited ids were returned by the agent's tools; every reported n
- **Decision: pass** (deterministic): allocated 67 + unallocated 68 = budget 135; all funded scopes are the case's eligible scopes; scope caps and binding ad limits respected; every funded line has confirmed outcomes and meets paid_pickup_cancellation_rate <= 8%; plan matches the reference ranking for cost_per_outcome
- Model-judged (semantic): not judged.

### case_483: PASS · quality 100 · completeness 100

- Steps: get_request → get_brief → get_scopes → get_ab_tests → query_performance×2 → set_constraints → run_allocator → query_performance → plan submitted by model
- **Evidence: pass** (deterministic): brief for campaign_15 was retrieved; 7 evidence references; all cited ids exist in the data; all cited records belong to this case or its campaign's peer benchmarks; all dated citations are on or before 2026-12-20; no record after the cutoff was retrieved; all 1 eligible scopes reviewed; every funded line cites its own delivery records; deliveries named in the request were retrieved
- **Reasoning: pass** (deterministic): 2 decision metrics match an independent recomputation at the cutoff; every funded line has a decision metric; no element credited from a multi-change comparison; all completed comparisons were analyzed; all 7 cited ids were returned by the agent's tools; every reported number is a retrieved value or one calculation step from two of them; rationale addresses the secondary limit
- **Decision: pass** (deterministic): allocated 145 + unallocated 0 = budget 145; all funded scopes are the case's eligible scopes; scope caps and binding ad limits respected; every funded line has confirmed outcomes and meets stock_related_cancellation_rate <= 8%; all 1 accepted constraints quote the request or a current limit note; 1 case constraints respected; plan matches the reference ranking for cost_per_outcome
- Model-judged (semantic): not judged.

### case_484: PASS · quality 100 · completeness 100

- Steps: get_request → get_brief → get_scopes → get_ab_tests → query_performance×2 → set_constraints → run_allocator → query_performance×2 → plan submitted by model
- **Evidence: pass** (deterministic): brief for campaign_14 was retrieved; 10 evidence references; all cited ids exist in the data; all cited records belong to this case or its campaign's peer benchmarks; all dated citations are on or before 2026-09-18; no record after the cutoff was retrieved; all 2 eligible scopes reviewed; every funded line cites its own delivery records; deliveries named in the request were retrieved
- **Reasoning: pass** (deterministic): 2 decision metrics match an independent recomputation at the cutoff; every funded line has a decision metric; no element credited from a multi-change comparison; all completed comparisons were analyzed; all 10 cited ids were returned by the agent's tools; every reported number is a retrieved value or one calculation step from two of them; rationale addresses the secondary limit
- **Decision: pass** (deterministic): allocated 140 + unallocated 0 = budget 140; all funded scopes are the case's eligible scopes; scope caps and binding ad limits respected; every funded line has confirmed outcomes and meets install_eligibility_rejection_rate <= 5%; plan matches the reference ranking for cost_per_outcome
- Model-judged (semantic): not judged.

### case_485: PASS · quality 100 · completeness 100

- Steps: get_request → get_brief → get_scopes → get_ab_tests → query_performance×2 → set_constraints → run_allocator → query_performance → plan submitted by model
- **Evidence: pass** (deterministic): brief for campaign_10 was retrieved; 10 evidence references; all cited ids exist in the data; all cited records belong to this case or its campaign's peer benchmarks; all dated citations are on or before 2026-08-23; no record after the cutoff was retrieved; all 1 eligible scopes reviewed; every funded line cites its own delivery records; deliveries named in the request were retrieved
- **Reasoning: pass** (deterministic): 2 decision metrics match an independent recomputation at the cutoff; every funded line has a decision metric; no element credited from a multi-change comparison; all completed comparisons were analyzed; all 10 cited ids were returned by the agent's tools; every reported number is a retrieved value or one calculation step from two of them; rationale addresses the secondary limit
- **Decision: pass** (deterministic): allocated 120 + unallocated 0 = budget 120; all funded scopes are the case's eligible scopes; scope caps and binding ad limits respected; every funded line has confirmed outcomes and meets failed_guide_delivery_rate <= 8%; all 1 accepted constraints quote the request or a current limit note; 1 case constraints respected; plan matches the reference ranking for cost_per_outcome
- Model-judged (semantic): not judged.

### case_486: PASS · quality 100 · completeness 100

- Steps: get_request → get_brief → get_scopes → get_ab_tests → query_performance×4 → inspect_creative×2 → set_constraints → run_allocator → query_performance → plan submitted by model
- **Evidence: pass** (deterministic): brief for campaign_14 was retrieved; 9 evidence references; all cited ids exist in the data; all cited records belong to this case or its campaign's peer benchmarks; all dated citations are on or before 2026-09-18; no record after the cutoff was retrieved; all 1 eligible scopes reviewed; every funded line cites its own delivery records; deliveries named in the request were retrieved
- **Reasoning: pass** (deterministic): 2 decision metrics match an independent recomputation at the cutoff; every funded line has a decision metric; 1 analyzed comparisons are the case's own and complete by the cutoff; no element credited from a multi-change comparison; all completed comparisons were analyzed; 1 creative recommendations backed by retrieved evidence; all 11 cited ids were returned by the agent's tools; every reported nu
- **Decision: pass** (deterministic): allocated 140 + unallocated 0 = budget 140; all funded scopes are the case's eligible scopes; scope caps and binding ad limits respected; every funded line has confirmed outcomes and meets install_eligibility_rejection_rate <= 5%; plan matches the reference ranking for cost_per_outcome
- Model-judged (semantic): not judged.

### case_487: PASS · quality 100 · completeness 100

- Steps: get_request → get_brief → get_scopes → get_ab_tests → query_performance → set_constraints → run_allocator → query_performance×2 → plan submitted by model after one verifier retry
- **Evidence: pass** (deterministic): brief for campaign_01 was retrieved; 8 evidence references; all cited ids exist in the data; all cited records belong to this case or its campaign's peer benchmarks; all dated citations are on or before 2026-01-27; no record after the cutoff was retrieved; all 1 eligible scopes reviewed; every funded line cites its own delivery records; deliveries named in the request were retrieved
- **Reasoning: pass** (deterministic): 2 decision metrics match an independent recomputation at the cutoff; every funded line has a decision metric; no element credited from a multi-change comparison; all completed comparisons were analyzed; all 8 cited ids were returned by the agent's tools; every reported number is a retrieved value or one calculation step from two of them; rationale addresses the secondary limit
- **Decision: pass** (deterministic): allocated 60 + unallocated 60 = budget 120; all funded scopes are the case's eligible scopes; scope caps and binding ad limits respected; every funded line has confirmed outcomes and meets kit_eligibility_rejection_rate <= 12%; 1 request-text constraints respected: stated_amount; all 1 accepted constraints quote the request or a current limit note; 1 case constraints respected; plan matches the re
- Model-judged (semantic): not judged.

### case_488: PASS · quality 100 · completeness 100

- Steps: get_request → get_brief → get_scopes → get_ab_tests → query_performance×2 → set_constraints → run_allocator → query_performance×2 → plan submitted by model
- **Evidence: pass** (deterministic): brief for campaign_17 was retrieved; 10 evidence references; all cited ids exist in the data; all cited records belong to this case or its campaign's peer benchmarks; all dated citations are on or before 2026-04-23; no record after the cutoff was retrieved; all 2 eligible scopes reviewed; every funded line cites its own delivery records; deliveries named in the request were retrieved
- **Reasoning: pass** (deterministic): 2 decision metrics match an independent recomputation at the cutoff; every funded line has a decision metric; no element credited from a multi-change comparison; all completed comparisons were analyzed; all 10 cited ids were returned by the agent's tools; every reported number is a retrieved value or one calculation step from two of them; rationale addresses the secondary limit
- **Decision: pass** (deterministic): allocated 155 + unallocated 0 = budget 155; all funded scopes are the case's eligible scopes; scope caps and binding ad limits respected; every funded line has confirmed outcomes and meets dealer_no_show_rate <= 18%; plan matches the reference ranking for cost_per_outcome
- Model-judged (semantic): not judged.

### case_490: PASS · quality 100 · completeness 100

- Steps: get_request → get_brief → get_scopes → get_ab_tests → query_performance×2 → inspect_creative×2 → set_constraints → run_allocator → estimate_test_cost → query_performance×2 → plan submitted by model
- **Evidence: pass** (deterministic): brief for campaign_17 was retrieved; 9 evidence references; all cited ids exist in the data; all cited records belong to this case or its campaign's peer benchmarks; all dated citations are on or before 2026-04-22; no record after the cutoff was retrieved; all 2 eligible scopes reviewed; every funded line cites its own delivery records; deliveries named in the request were retrieved
- **Reasoning: pass** (deterministic): 3 decision metrics match an independent recomputation at the cutoff; every funded line has a decision metric; no element credited from a multi-change comparison; all completed comparisons were analyzed; proposed test cost and timing check out against the request; proposed tests name their arms, what is held fixed and a decision rule; 1 creative recommendations backed by retrieved evidence; all 10 
- **Decision: pass** (deterministic): allocated 163 + unallocated 41 = budget 204; all funded scopes are the case's eligible scopes; scope caps and binding ad limits respected; every funded line has confirmed outcomes and meets dealer_no_show_rate <= 18%; all 1 accepted constraints quote the request or a current limit note; 1 case constraints respected; plan matches the reference ranking for cost_per_outcome
- Model-judged (semantic): not judged.

### case_491: PASS · quality 100 · completeness 100

- Steps: get_request → get_brief → get_scopes → get_ab_tests → query_performance×3 → set_constraints → run_allocator → query_performance → plan submitted by model
- **Evidence: pass** (deterministic): brief for campaign_28 was retrieved; 6 evidence references; all cited ids exist in the data; all cited records belong to this case or its campaign's peer benchmarks; all dated citations are on or before 2026-08-28; no record after the cutoff was retrieved; all 1 eligible scopes reviewed; every funded line cites its own delivery records; deliveries named in the request were retrieved
- **Reasoning: pass** (deterministic): 2 decision metrics match an independent recomputation at the cutoff; every funded line has a decision metric; no element credited from a multi-change comparison; all completed comparisons were analyzed; all 6 cited ids were returned by the agent's tools; every reported number is a retrieved value or one calculation step from two of them; rationale addresses the secondary limit
- **Decision: pass** (deterministic): allocated 120 + unallocated 0 = budget 120; all funded scopes are the case's eligible scopes; scope caps and binding ad limits respected; every funded line has confirmed outcomes and meets first_sandbox_publish_failure_rate <= 10%; plan matches the reference ranking for cost_per_outcome
- Model-judged (semantic): not judged.

### case_492: PASS · quality 100 · completeness 100

- Steps: get_request → get_brief → get_scopes → get_ab_tests → query_performance×2 → set_constraints → run_allocator → query_performance×2 → plan submitted by model
- **Evidence: pass** (deterministic): brief for campaign_26 was retrieved; 7 evidence references; all cited ids exist in the data; all cited records belong to this case or its campaign's peer benchmarks; all dated citations are on or before 2026-06-18; no record after the cutoff was retrieved; all 2 eligible scopes reviewed; every funded line cites its own delivery records; deliveries named in the request were retrieved
- **Reasoning: pass** (deterministic): 2 decision metrics match an independent recomputation at the cutoff; every funded line has a decision metric; no element credited from a multi-change comparison; all completed comparisons were analyzed; all 7 cited ids were returned by the agent's tools; every reported number is a retrieved value or one calculation step from two of them; rationale addresses the secondary limit
- **Decision: pass** (deterministic): allocated 77 + unallocated 78 = budget 155; all funded scopes are the case's eligible scopes; scope caps and binding ad limits respected; every funded line has confirmed outcomes and meets coastal_collection_return_rate <= 8%; plan matches the reference ranking for net_value
- Model-judged (semantic): not judged.

### case_494: PASS · quality 100 · completeness 100

- Steps: get_request → get_brief → get_scopes → get_ab_tests → query_performance×3 → inspect_creative → get_video_segments → inspect_creative×2 → set_constraints → run_allocator → query_performance → plan submitted by model
- **Evidence: pass** (deterministic): brief for campaign_02 was retrieved; 11 evidence references; all cited ids exist in the data; all cited records belong to this case or its campaign's peer benchmarks; all dated citations are on or before 2026-12-20; no record after the cutoff was retrieved; all 1 eligible scopes reviewed; every funded line cites its own delivery records; deliveries named in the request were retrieved
- **Reasoning: pass** (deterministic): 2 decision metrics match an independent recomputation at the cutoff; every funded line has a decision metric; no element credited from a multi-change comparison; all completed comparisons were analyzed; proposed tests name their arms, what is held fixed and a decision rule; 1 creative recommendations backed by retrieved evidence; all 12 cited ids were returned by the agent's tools; every reported 
- **Decision: pass** (deterministic): allocated 125 + unallocated 0 = budget 125; all funded scopes are the case's eligible scopes; scope caps and binding ad limits respected; every funded line has confirmed outcomes and meets late_gift_fulfillment_rate <= 6%; all 1 accepted constraints quote the request or a current limit note; 1 case constraints respected; plan matches the reference ranking for max_confirmed_outcomes
- Model-judged (semantic): not judged.

### case_495: PASS · quality 100 · completeness 100

- Steps: get_request → get_brief → get_scopes → get_ab_tests → query_performance×2 → inspect_creative×2 → set_constraints → run_allocator → query_performance×2 → plan submitted by model
- **Evidence: pass** (deterministic): brief for campaign_28 was retrieved; 10 evidence references; all cited ids exist in the data; all cited records belong to this case or its campaign's peer benchmarks; all dated citations are on or before 2026-08-25; no record after the cutoff was retrieved; all 2 eligible scopes reviewed; every funded line cites its own delivery records; deliveries named in the request were retrieved
- **Reasoning: pass** (deterministic): 2 decision metrics match an independent recomputation at the cutoff; every funded line has a decision metric; no element credited from a multi-change comparison; all completed comparisons were analyzed; proposed tests name their arms, what is held fixed and a decision rule; 1 creative recommendations backed by retrieved evidence; all 11 cited ids were returned by the agent's tools; every reported 
- **Decision: pass** (deterministic): allocated 120 + unallocated 0 = budget 120; all funded scopes are the case's eligible scopes; scope caps and binding ad limits respected; every funded line has confirmed outcomes and meets first_sandbox_publish_failure_rate <= 10%; 2 request-text constraints respected: shared_cap, stated_amount; all 2 accepted constraints quote the request or a current limit note; 2 case constraints respected; pla
- Model-judged (semantic): not judged.

### case_497: PASS · quality 100 · completeness 100

- Steps: get_request → get_brief → get_scopes → get_ab_tests → query_performance×2 → inspect_creative×2 → set_constraints → run_allocator → query_performance → plan submitted by model
- **Evidence: pass** (deterministic): brief for campaign_24 was retrieved; 7 evidence references; all cited ids exist in the data; all cited records belong to this case or its campaign's peer benchmarks; all dated citations are on or before 2026-02-08; no record after the cutoff was retrieved; all 1 eligible scopes reviewed; every funded line cites its own delivery records; deliveries named in the request were retrieved
- **Reasoning: pass** (deterministic): 2 decision metrics match an independent recomputation at the cutoff; every funded line has a decision metric; no element credited from a multi-change comparison; all completed comparisons were analyzed; 1 creative recommendations backed by retrieved evidence; all 8 cited ids were returned by the agent's tools; every reported number is a retrieved value or one calculation step from two of them; rat
- **Decision: pass** (deterministic): allocated 145 + unallocated 0 = budget 145; all funded scopes are the case's eligible scopes; scope caps and binding ad limits respected; every funded line has confirmed outcomes and meets post_publish_verification_failure_rate <= 10%; 1 request-text constraints respected: stated_amount; all 1 accepted constraints quote the request or a current limit note; 1 case constraints respected; plan matche
- Model-judged (semantic): not judged.

### case_498: PASS · quality 100 · completeness 100

- Steps: get_request → get_brief → get_scopes → get_ab_tests → query_performance → inspect_creative×2 → query_performance×2 → set_constraints → run_allocator → query_performance → plan submitted by model
- **Evidence: pass** (deterministic): brief for campaign_15 was retrieved; 6 evidence references; all cited ids exist in the data; all cited records belong to this case or its campaign's peer benchmarks; all dated citations are on or before 2026-12-16; no record after the cutoff was retrieved; all 1 eligible scopes reviewed; every funded line cites its own delivery records; deliveries named in the request were retrieved
- **Reasoning: pass** (deterministic): 2 decision metrics match an independent recomputation at the cutoff; every funded line has a decision metric; no element credited from a multi-change comparison; all completed comparisons were analyzed; 1 creative recommendations backed by retrieved evidence; all 7 cited ids were returned by the agent's tools; every reported number is a retrieved value or one calculation step from two of them; rat
- **Decision: pass** (deterministic): allocated 72 + unallocated 73 = budget 145; all funded scopes are the case's eligible scopes; scope caps and binding ad limits respected; every funded line has confirmed outcomes and meets stock_related_cancellation_rate <= 8%; 1 request-text constraints respected: stated_amount; all 1 accepted constraints quote the request or a current limit note; 1 case constraints respected; plan matches the re
- Model-judged (semantic): not judged.

### case_499: PASS · quality 100 · completeness 100

- Steps: get_request → get_brief → get_scopes → get_ab_tests → query_performance×2 → set_constraints → run_allocator → query_performance×2 → plan submitted by model
- **Evidence: pass** (deterministic): brief for campaign_09 was retrieved; 10 evidence references; all cited ids exist in the data; all cited records belong to this case or its campaign's peer benchmarks; all dated citations are on or before 2026-03-25; no record after the cutoff was retrieved; all 2 eligible scopes reviewed; every funded line cites its own delivery records; deliveries named in the request were retrieved
- **Reasoning: pass** (deterministic): 2 decision metrics match an independent recomputation at the cutoff; every funded line has a decision metric; no element credited from a multi-change comparison; all completed comparisons were analyzed; all 10 cited ids were returned by the agent's tools; every reported number is a retrieved value or one calculation step from two of them; rationale addresses the secondary limit
- **Decision: pass** (deterministic): allocated 160 + unallocated 0 = budget 160; all funded scopes are the case's eligible scopes; scope caps and binding ad limits respected; every funded line has confirmed outcomes and meets eligible_fold8_return_rate <= 10%; plan matches the reference ranking for cost_per_outcome
- Model-judged (semantic): not judged.

### case_500: PASS · quality 100 · completeness 100

- Steps: get_request → get_brief → get_scopes → get_ab_tests → query_performance×2 → inspect_creative×2 → set_constraints → run_allocator → query_performance×2 → plan submitted by model
- **Evidence: pass** (deterministic): brief for campaign_30 was retrieved; 11 evidence references; all cited ids exist in the data; all cited records belong to this case or its campaign's peer benchmarks; all dated citations are on or before 2026-11-11; no record after the cutoff was retrieved; all 2 eligible scopes reviewed; every funded line cites its own delivery records; deliveries named in the request were retrieved
- **Reasoning: pass** (deterministic): 2 decision metrics match an independent recomputation at the cutoff; every funded line has a decision metric; no element credited from a multi-change comparison; all completed comparisons were analyzed; proposed tests name their arms, what is held fixed and a decision rule; 1 creative recommendations backed by retrieved evidence; all 12 cited ids were returned by the agent's tools; every reported 
- **Decision: pass** (deterministic): allocated 130 + unallocated 0 = budget 130; all funded scopes are the case's eligible scopes; scope caps and binding ad limits respected; every funded line has confirmed outcomes and meets workflow_verification_failure_rate <= 12%; 2 request-text constraints respected: shared_cap, stated_amount; all 2 accepted constraints quote the request or a current limit note; 2 case constraints respected; pla
- Model-judged (semantic): not judged.

### case_501: PASS · quality 100 · completeness 100

- Steps: get_request → get_brief → get_scopes → get_ab_tests → query_performance → inspect_creative×2 → query_performance×2 → set_constraints → run_allocator → query_performance → plan submitted by model
- **Evidence: pass** (deterministic): brief for campaign_14 was retrieved; 9 evidence references; all cited ids exist in the data; all cited records belong to this case or its campaign's peer benchmarks; all dated citations are on or before 2026-09-18; no record after the cutoff was retrieved; all 1 eligible scopes reviewed; every funded line cites its own delivery records; deliveries named in the request were retrieved
- **Reasoning: pass** (deterministic): 2 decision metrics match an independent recomputation at the cutoff; every funded line has a decision metric; 1 analyzed comparisons are the case's own and complete by the cutoff; no element credited from a multi-change comparison; all completed comparisons were analyzed; 1 creative recommendations backed by retrieved evidence; all 11 cited ids were returned by the agent's tools; every reported nu
- **Decision: pass** (deterministic): allocated 140 + unallocated 0 = budget 140; all funded scopes are the case's eligible scopes; scope caps and binding ad limits respected; every funded line has confirmed outcomes and meets install_eligibility_rejection_rate <= 5%; plan matches the reference ranking for cost_per_outcome
- Model-judged (semantic): not judged.

### case_502: PASS · quality 100 · completeness 100

- Steps: get_request → get_brief → get_scopes → get_ab_tests → query_performance×2 → set_constraints → run_allocator → query_performance×2 → plan submitted by model after one verifier retry
- **Evidence: pass** (deterministic): brief for campaign_01 was retrieved; 8 evidence references; all cited ids exist in the data; all cited records belong to this case or its campaign's peer benchmarks; all dated citations are on or before 2026-01-31; no record after the cutoff was retrieved; all 1 eligible scopes reviewed; every funded line cites its own delivery records; deliveries named in the request were retrieved
- **Reasoning: pass** (deterministic): 2 decision metrics match an independent recomputation at the cutoff; every funded line has a decision metric; no element credited from a multi-change comparison; all completed comparisons were analyzed; all 8 cited ids were returned by the agent's tools; every reported number is a retrieved value or one calculation step from two of them; rationale addresses the secondary limit
- **Decision: pass** (deterministic): allocated 120 + unallocated 0 = budget 120; all funded scopes are the case's eligible scopes; scope caps and binding ad limits respected; every funded line has confirmed outcomes and meets kit_eligibility_rejection_rate <= 12%; all 1 accepted constraints quote the request or a current limit note; 1 case constraints respected; plan matches the reference ranking for cost_per_outcome
- Model-judged (semantic): not judged.

### case_503: PASS · quality 100 · completeness 100

- Steps: get_request → get_brief → get_scopes → get_ab_tests → query_performance×4 → inspect_creative×2 → set_constraints → run_allocator → query_performance → plan submitted by model
- **Evidence: pass** (deterministic): brief for campaign_29 was retrieved; 9 evidence references; all cited ids exist in the data; all cited records belong to this case or its campaign's peer benchmarks; all dated citations are on or before 2026-10-09; no record after the cutoff was retrieved; all 1 eligible scopes reviewed; every funded line cites its own delivery records; deliveries named in the request were retrieved
- **Reasoning: pass** (deterministic): 2 decision metrics match an independent recomputation at the cutoff; every funded line has a decision metric; 1 analyzed comparisons are the case's own and complete by the cutoff; no element credited from a multi-change comparison; all completed comparisons were analyzed; 1 creative recommendations backed by retrieved evidence; all 11 cited ids were returned by the agent's tools; every reported nu
- **Decision: pass** (deterministic): allocated 125 + unallocated 0 = budget 125; all funded scopes are the case's eligible scopes; scope caps and binding ad limits respected; every funded line has confirmed outcomes and meets first_exercise_test_failure_rate <= 12%; plan matches the reference ranking for cost_per_outcome
- Model-judged (semantic): not judged.

### case_505: PASS · quality 100 · completeness 100

- Steps: get_request → get_brief → get_scopes → get_ab_tests → query_performance×2 → inspect_creative×2 → set_constraints → query_performance → run_allocator → query_performance×2 → plan submitted by model
- **Evidence: pass** (deterministic): brief for campaign_25 was retrieved; 9 evidence references; all cited ids exist in the data; all cited records belong to this case or its campaign's peer benchmarks; all dated citations are on or before 2026-07-15; no record after the cutoff was retrieved; all 2 eligible scopes reviewed; every funded line cites its own delivery records; deliveries named in the request were retrieved
- **Reasoning: pass** (deterministic): 3 decision metrics match an independent recomputation at the cutoff; every funded line has a decision metric; no element credited from a multi-change comparison; all completed comparisons were analyzed; 2 creative recommendations backed by retrieved evidence; all 11 cited ids were returned by the agent's tools; every reported number is a retrieved value or one calculation step from two of them; ra
- **Decision: pass** (deterministic): allocated 110 + unallocated 40 = budget 150; all funded scopes are the case's eligible scopes; scope caps and binding ad limits respected; every funded line has confirmed outcomes and meets eligible_soundgear_clips_return_rate <= 10%; all 1 accepted constraints quote the request or a current limit note; 1 case constraints respected; plan matches the reference ranking for cost_per_outcome
- Model-judged (semantic): not judged.

### case_507: PASS · quality 100 · completeness 100

- Steps: get_request → get_brief → get_scopes → get_ab_tests → query_performance → inspect_creative×2 → set_constraints → run_allocator → query_performance → plan submitted by model
- **Evidence: pass** (deterministic): brief for campaign_08 was retrieved; 7 evidence references; all cited ids exist in the data; all cited records belong to this case or its campaign's peer benchmarks; all dated citations are on or before 2026-11-08; no record after the cutoff was retrieved; all 1 eligible scopes reviewed; every funded line cites its own delivery records; deliveries named in the request were retrieved
- **Reasoning: pass** (deterministic): 2 decision metrics match an independent recomputation at the cutoff; every funded line has a decision metric; no element credited from a multi-change comparison; all completed comparisons were analyzed; 1 creative recommendations backed by retrieved evidence; all 8 cited ids were returned by the agent's tools; every reported number is a retrieved value or one calculation step from two of them; rat
- **Decision: pass** (deterministic): allocated 155 + unallocated 0 = budget 155; all funded scopes are the case's eligible scopes; scope caps and binding ad limits respected; every funded line has confirmed outcomes and meets invalid_estimate_rate <= 8%; 1 request-text constraints respected: stated_amount; all 1 accepted constraints quote the request or a current limit note; 1 case constraints respected; plan matches the reference ra
- Model-judged (semantic): not judged.

### case_510: PASS · quality 100 · completeness 100

- Steps: get_request → get_brief → get_scopes → get_ab_tests → set_constraints → query_performance → run_allocator → query_performance → plan submitted by model
- **Evidence: pass** (deterministic): brief for campaign_28 was retrieved; 7 evidence references; all cited ids exist in the data; all cited records belong to this case or its campaign's peer benchmarks; all dated citations are on or before 2026-08-29; no record after the cutoff was retrieved; all 1 eligible scopes reviewed; every funded line cites its own delivery records; deliveries named in the request were retrieved
- **Reasoning: pass** (deterministic): 2 decision metrics match an independent recomputation at the cutoff; every funded line has a decision metric; no element credited from a multi-change comparison; all completed comparisons were analyzed; all 7 cited ids were returned by the agent's tools; every reported number is a retrieved value or one calculation step from two of them; rationale addresses the secondary limit
- **Decision: pass** (deterministic): allocated 120 + unallocated 0 = budget 120; all funded scopes are the case's eligible scopes; scope caps and binding ad limits respected; every funded line has confirmed outcomes and meets first_sandbox_publish_failure_rate <= 10%; 1 request-text constraints respected: stated_amount; all 1 accepted constraints quote the request or a current limit note; 1 case constraints respected; plan matches th
- Model-judged (semantic): not judged.

### case_512: PASS · quality 100 · completeness 100

- Steps: get_request → get_brief → get_scopes → get_ab_tests → query_performance×4 → set_constraints → run_allocator → query_performance×2 → plan submitted by model
- **Evidence: pass** (deterministic): brief for campaign_02 was retrieved; 8 evidence references; all cited ids exist in the data; all cited records belong to this case or its campaign's peer benchmarks; all dated citations are on or before 2026-12-17; no record after the cutoff was retrieved; all 2 eligible scopes reviewed; every funded line cites its own delivery records; deliveries named in the request were retrieved
- **Reasoning: pass** (deterministic): 3 decision metrics match an independent recomputation at the cutoff; every funded line has a decision metric; no element credited from a multi-change comparison; all completed comparisons were analyzed; all 8 cited ids were returned by the agent's tools; every reported number is a retrieved value or one calculation step from two of them; rationale addresses the secondary limit
- **Decision: pass** (deterministic): allocated 97 + unallocated 28 = budget 125; all funded scopes are the case's eligible scopes; scope caps and binding ad limits respected; every funded line has confirmed outcomes and meets late_gift_fulfillment_rate <= 6%; plan matches the reference ranking for max_confirmed_outcomes
- Model-judged (semantic): not judged.

### case_513: PASS · quality 100 · completeness 100

- Steps: get_request → get_brief → get_scopes → get_ab_tests → query_performance×2 → inspect_creative×3 → set_constraints → run_allocator → query_performance → plan submitted by model
- **Evidence: pass** (deterministic): brief for campaign_22 was retrieved; 6 evidence references; all cited ids exist in the data; all cited records belong to this case or its campaign's peer benchmarks; all dated citations are on or before 2026-07-24; no record after the cutoff was retrieved; all 1 eligible scopes reviewed; every funded line cites its own delivery records; deliveries named in the request were retrieved
- **Reasoning: pass** (deterministic): 2 decision metrics match an independent recomputation at the cutoff; every funded line has a decision metric; no element credited from a multi-change comparison; all completed comparisons were analyzed; 1 creative recommendations backed by retrieved evidence; all 7 cited ids were returned by the agent's tools; every reported number is a retrieved value or one calculation step from two of them; rat
- **Decision: pass** (deterministic): allocated 0 + unallocated 135 = budget 135; all funded scopes are the case's eligible scopes; scope caps and binding ad limits respected; every funded line has confirmed outcomes and meets paid_pickup_cancellation_rate <= 8%; all 2 accepted constraints quote the request or a current limit note; 2 case constraints respected; plan departs from the unconstrained reference because of c1:require_creati
- Model-judged (semantic): not judged.

### case_514: PASS · quality 100 · completeness 100

- Steps: get_request → get_brief → get_scopes → get_ab_tests → query_performance×2 → set_constraints → run_allocator → query_performance×2 → plan submitted by model
- **Evidence: pass** (deterministic): brief for campaign_20 was retrieved; 8 evidence references; all cited ids exist in the data; all cited records belong to this case or its campaign's peer benchmarks; all dated citations are on or before 2026-09-24; no record after the cutoff was retrieved; all 2 eligible scopes reviewed; every funded line cites its own delivery records; deliveries named in the request were retrieved
- **Reasoning: pass** (deterministic): 2 decision metrics match an independent recomputation at the cutoff; every funded line has a decision metric; no element credited from a multi-change comparison; all completed comparisons were analyzed; all 8 cited ids were returned by the agent's tools; every reported number is a retrieved value or one calculation step from two of them; rationale addresses the secondary limit
- **Decision: pass** (deterministic): allocated 62 + unallocated 63 = budget 125; all funded scopes are the case's eligible scopes; scope caps and binding ad limits respected; every funded line has confirmed outcomes and meets eligible_air_monarch_iv_return_rate <= 10%; plan matches the reference ranking for cost_per_outcome
- Model-judged (semantic): not judged.

### case_515: PASS · quality 100 · completeness 100

- Steps: get_request → get_brief → get_scopes → get_ab_tests → query_performance×2 → inspect_creative×2 → set_constraints → run_allocator → query_performance×2 → plan submitted by model
- **Evidence: pass** (deterministic): brief for campaign_16 was retrieved; 12 evidence references; all cited ids exist in the data; all cited records belong to this case or its campaign's peer benchmarks; all dated citations are on or before 2026-05-19; no record after the cutoff was retrieved; all 2 eligible scopes reviewed; every funded line cites its own delivery records; deliveries named in the request were retrieved
- **Reasoning: pass** (deterministic): 2 decision metrics match an independent recomputation at the cutoff; every funded line has a decision metric; no element credited from a multi-change comparison; all completed comparisons were analyzed; proposed tests name their arms, what is held fixed and a decision rule; 2 creative recommendations backed by retrieved evidence; all 14 cited ids were returned by the agent's tools; every reported 
- **Decision: pass** (deterministic): allocated 150 + unallocated 0 = budget 150; all funded scopes are the case's eligible scopes; scope caps and binding ad limits respected; every funded line has confirmed outcomes and meets invalid_campaign_code_rate <= 10%; 2 request-text constraints respected: shared_cap, stated_amount; all 2 accepted constraints quote the request or a current limit note; 2 case constraints respected; plan matche
- Model-judged (semantic): not judged.

### case_516: PASS · quality 100 · completeness 100

- Steps: get_request → get_brief → get_scopes → get_ab_tests → query_performance → inspect_creative×3 → set_constraints → run_allocator → query_performance → plan submitted by model
- **Evidence: pass** (deterministic): brief for campaign_02 was retrieved; 10 evidence references; all cited ids exist in the data; all cited records belong to this case or its campaign's peer benchmarks; all dated citations are on or before 2026-12-18; no record after the cutoff was retrieved; all 1 eligible scopes reviewed; every funded line cites its own delivery records; deliveries named in the request were retrieved
- **Reasoning: pass** (deterministic): 2 decision metrics match an independent recomputation at the cutoff; every funded line has a decision metric; no element credited from a multi-change comparison; all completed comparisons were analyzed; 1 creative recommendations backed by retrieved evidence; all 11 cited ids were returned by the agent's tools; every reported number is a retrieved value or one calculation step from two of them; ra
- **Decision: pass** (deterministic): allocated 125 + unallocated 0 = budget 125; all funded scopes are the case's eligible scopes; scope caps and binding ad limits respected; every funded line has confirmed outcomes and meets late_gift_fulfillment_rate <= 6%; all 1 accepted constraints quote the request or a current limit note; 1 case constraints respected; plan departs from the unconstrained reference because of c1:require_creative
- Model-judged (semantic): not judged.

### case_517: PASS · quality 100 · completeness 100

- Steps: get_request → get_brief → get_scopes → get_ab_tests → query_performance×2 → set_constraints → run_allocator → query_performance → plan submitted by model
- **Evidence: pass** (deterministic): brief for campaign_07 was retrieved; 7 evidence references; all cited ids exist in the data; all cited records belong to this case or its campaign's peer benchmarks; all dated citations are on or before 2026-05-17; no record after the cutoff was retrieved; all 1 eligible scopes reviewed; every funded line cites its own delivery records; deliveries named in the request were retrieved
- **Reasoning: pass** (deterministic): 2 decision metrics match an independent recomputation at the cutoff; every funded line has a decision metric; no element credited from a multi-change comparison; all completed comparisons were analyzed; all 7 cited ids were returned by the agent's tools; every reported number is a retrieved value or one calculation step from two of them; rationale addresses the secondary limit
- **Decision: pass** (deterministic): allocated 150 + unallocated 0 = budget 150; all funded scopes are the case's eligible scopes; scope caps and binding ad limits respected; every funded line has confirmed outcomes and meets eligible_case_return_rate <= 10%; all 1 accepted constraints quote the request or a current limit note; 1 case constraints respected; plan matches the reference ranking for cost_per_outcome
- Model-judged (semantic): not judged.

### case_518: PASS · quality 100 · completeness 100

- Steps: get_request → get_brief → get_scopes → get_ab_tests → query_performance → inspect_creative×2 → set_constraints → run_allocator → query_performance → plan submitted by model
- **Evidence: pass** (deterministic): brief for campaign_27 was retrieved; 10 evidence references; all cited ids exist in the data; all cited records belong to this case or its campaign's peer benchmarks; all dated citations are on or before 2026-05-07; no record after the cutoff was retrieved; all 1 eligible scopes reviewed; every funded line cites its own delivery records; deliveries named in the request were retrieved
- **Reasoning: pass** (deterministic): 2 decision metrics match an independent recomputation at the cutoff; every funded line has a decision metric; no element credited from a multi-change comparison; all completed comparisons were analyzed; all 10 cited ids were returned by the agent's tools; every reported number is a retrieved value or one calculation step from two of them; rationale addresses the secondary limit
- **Decision: pass** (deterministic): allocated 160 + unallocated 0 = budget 160; all funded scopes are the case's eligible scopes; scope caps and binding ad limits respected; every funded line has confirmed outcomes and meets featured_bar_substitution_rate <= 10%; 1 request-text constraints respected: at_most_one; all 1 accepted constraints quote the request or a current limit note; 1 case constraints respected; plan matches the refe
- Model-judged (semantic): not judged.

### case_519: PASS · quality 100 · completeness 100

- Steps: get_request → get_brief → get_scopes → get_ab_tests → query_performance×4 → set_constraints → run_allocator → query_performance×3 → plan submitted by model
- **Evidence: pass** (deterministic): brief for campaign_05 was retrieved; 7 evidence references; all cited ids exist in the data; all cited records belong to this case or its campaign's peer benchmarks; all dated citations are on or before 2026-02-21; no record after the cutoff was retrieved; all 3 eligible scopes reviewed; every funded line cites its own delivery records; deliveries named in the request were retrieved
- **Reasoning: pass** (deterministic): 3 decision metrics match an independent recomputation at the cutoff; every funded line has a decision metric; no element credited from a multi-change comparison; all completed comparisons were analyzed; all 7 cited ids were returned by the agent's tools; every reported number is a retrieved value or one calculation step from two of them; rationale addresses the secondary limit
- **Decision: pass** (deterministic): allocated 140 + unallocated 0 = budget 140; all funded scopes are the case's eligible scopes; scope caps and binding ad limits respected; every funded line has confirmed outcomes and meets failed_guide_delivery_rate <= 8%; plan matches the reference ranking for cost_per_outcome
- Model-judged (semantic): not judged.

### case_520: PASS · quality 100 · completeness 100

- Steps: get_request → get_brief → get_scopes → get_ab_tests → query_performance → query_performance(error)×2 → set_constraints → query_performance×2 → run_allocator → query_performance → plan submitted by model
- **Evidence: pass** (deterministic): brief for campaign_03 was retrieved; 9 evidence references; all cited ids exist in the data; all cited records belong to this case or its campaign's peer benchmarks; all dated citations are on or before 2026-06-04; no record after the cutoff was retrieved; all 1 eligible scopes reviewed; every funded line cites its own delivery records; deliveries named in the request were retrieved
- **Reasoning: pass** (deterministic): 2 decision metrics match an independent recomputation at the cutoff; every funded line has a decision metric; no element credited from a multi-change comparison; all completed comparisons were analyzed; all 9 cited ids were returned by the agent's tools; every reported number is a retrieved value or one calculation step from two of them; rationale addresses the secondary limit
- **Decision: pass** (deterministic): allocated 123 + unallocated 7 = budget 130; all funded scopes are the case's eligible scopes; scope caps and binding ad limits respected; every funded line has confirmed outcomes and meets seven_day_uninstall_rate <= 10%; 1 request-text constraints respected: at_most_one; all 3 accepted constraints quote the request or a current limit note; 3 case constraints respected; plan matches the reference 
- Model-judged (semantic): not judged.

### case_521: PASS · quality 100 · completeness 100

- Steps: get_request → get_brief → get_scopes → get_ab_tests → query_performance×2 → inspect_creative×2 → set_constraints → run_allocator → query_performance → plan submitted by model
- **Evidence: pass** (deterministic): brief for campaign_17 was retrieved; 7 evidence references; all cited ids exist in the data; all cited records belong to this case or its campaign's peer benchmarks; all dated citations are on or before 2026-04-26; no record after the cutoff was retrieved; all 1 eligible scopes reviewed; every funded line cites its own delivery records; deliveries named in the request were retrieved
- **Reasoning: pass** (deterministic): 2 decision metrics match an independent recomputation at the cutoff; every funded line has a decision metric; no element credited from a multi-change comparison; all completed comparisons were analyzed; 1 creative recommendations backed by retrieved evidence; all 8 cited ids were returned by the agent's tools; every reported number is a retrieved value or one calculation step from two of them; rat
- **Decision: pass** (deterministic): allocated 155 + unallocated 0 = budget 155; all funded scopes are the case's eligible scopes; scope caps and binding ad limits respected; every funded line has confirmed outcomes and meets dealer_no_show_rate <= 18%; 1 request-text constraints respected: stated_amount; plan matches the reference ranking for cost_per_outcome
- Model-judged (semantic): not judged.

### case_522: PASS · quality 100 · completeness 100

- Steps: get_request → get_brief → get_scopes → get_ab_tests → query_performance → inspect_creative×2 → set_constraints → run_allocator → query_performance → plan submitted by model
- **Evidence: pass** (deterministic): brief for campaign_20 was retrieved; 9 evidence references; all cited ids exist in the data; all cited records belong to this case or its campaign's peer benchmarks; all dated citations are on or before 2026-09-23; no record after the cutoff was retrieved; all 1 eligible scopes reviewed; every funded line cites its own delivery records; deliveries named in the request were retrieved
- **Reasoning: pass** (deterministic): 2 decision metrics match an independent recomputation at the cutoff; every funded line has a decision metric; no element credited from a multi-change comparison; all completed comparisons were analyzed; all 9 cited ids were returned by the agent's tools; every reported number is a retrieved value or one calculation step from two of them; rationale addresses the secondary limit
- **Decision: pass** (deterministic): allocated 62 + unallocated 63 = budget 125; all funded scopes are the case's eligible scopes; scope caps and binding ad limits respected; every funded line has confirmed outcomes and meets eligible_air_monarch_iv_return_rate <= 10%; 1 request-text constraints respected: stated_amount; all 1 accepted constraints quote the request or a current limit note; 1 case constraints respected; plan matches t
- Model-judged (semantic): not judged.

### case_523: PASS · quality 100 · completeness 100

- Steps: get_request → get_brief → get_scopes → get_ab_tests → query_performance×2 → inspect_creative×2 → set_constraints → run_allocator → query_performance×2 → plan submitted by model
- **Evidence: pass** (deterministic): brief for campaign_19 was retrieved; 11 evidence references; all cited ids exist in the data; all cited records belong to this case or its campaign's peer benchmarks; all dated citations are on or before 2026-11-17; no record after the cutoff was retrieved; all 2 eligible scopes reviewed; every funded line cites its own delivery records; deliveries named in the request were retrieved
- **Reasoning: pass** (deterministic): 2 decision metrics match an independent recomputation at the cutoff; every funded line has a decision metric; no element credited from a multi-change comparison; all completed comparisons were analyzed; proposed tests name their arms, what is held fixed and a decision rule; 1 creative recommendations backed by retrieved evidence; all 12 cited ids were returned by the agent's tools; every reported 
- **Decision: pass** (deterministic): allocated 105 + unallocated 15 = budget 120; all funded scopes are the case's eligible scopes; scope caps and binding ad limits respected; every funded line has confirmed outcomes and meets first_order_delivery_failure_rate <= 10%; 2 request-text constraints respected: shared_cap, stated_amount; all 1 accepted constraints quote the request or a current limit note; 1 case constraints respected; pla
- Model-judged (semantic): not judged.

### case_525: PASS · quality 100 · completeness 100

- Steps: get_request → get_brief → get_scopes → get_ab_tests → query_performance×2 → set_constraints → run_allocator → query_performance → inspect_creative → query_performance → plan submitted by model after one verifier retry
- **Evidence: pass** (deterministic): brief for campaign_23 was retrieved; 13 evidence references; all cited ids exist in the data; all cited records belong to this case or its campaign's peer benchmarks; all dated citations are on or before 2026-10-21; no record after the cutoff was retrieved; all 1 eligible scopes reviewed; every funded line cites its own delivery records; deliveries named in the request were retrieved
- **Reasoning: pass** (deterministic): 2 decision metrics match an independent recomputation at the cutoff; every funded line has a decision metric; no element credited from a multi-change comparison; all completed comparisons were analyzed; proposed tests name their arms, what is held fixed and a decision rule; 1 creative recommendations backed by retrieved evidence; all 14 cited ids were returned by the agent's tools; every reported 
- **Decision: pass** (deterministic): allocated 70 + unallocated 70 = budget 140; all funded scopes are the case's eligible scopes; scope caps and binding ad limits respected; every funded line has confirmed outcomes and meets live_mode_misrouting_rate <= 2%; plan matches the reference ranking for cost_per_outcome
- Model-judged (semantic): not judged.

### case_526: PASS · quality 100 · completeness 100

- Steps: get_request → get_brief → get_scopes → get_ab_tests → query_performance×5 → set_constraints → run_allocator → query_performance×2 → inspect_creative×2 → query_performance×2 → plan submitted by model after one verifier retry
- **Evidence: pass** (deterministic): brief for campaign_21 was retrieved; 13 evidence references; all cited ids exist in the data; all cited records belong to this case or its campaign's peer benchmarks; all dated citations are on or before 2026-10-15; no record after the cutoff was retrieved; all 2 eligible scopes reviewed; every funded line cites its own delivery records; deliveries named in the request were retrieved
- **Reasoning: pass** (deterministic): 3 decision metrics match an independent recomputation at the cutoff; every funded line has a decision metric; no element credited from a multi-change comparison; all completed comparisons were analyzed; 2 creative recommendations backed by retrieved evidence; all 15 cited ids were returned by the agent's tools; every reported number is a retrieved value or one calculation step from two of them; ra
- **Decision: pass** (deterministic): allocated 100 + unallocated 30 = budget 130; all funded scopes are the case's eligible scopes; scope caps and binding ad limits respected; every funded line has confirmed outcomes and meets seven_day_uninstall_rate <= 10%; plan matches the reference ranking for cost_per_outcome
- Model-judged (semantic): not judged.

### case_528: PASS · quality 100 · completeness 100

- Steps: get_request → get_brief → get_scopes → get_ab_tests → query_performance×3 → inspect_creative×2 → set_constraints → run_allocator → query_performance → plan submitted by model
- **Evidence: pass** (deterministic): brief for campaign_21 was retrieved; 9 evidence references; all cited ids exist in the data; all cited records belong to this case or its campaign's peer benchmarks; all dated citations are on or before 2026-10-17; no record after the cutoff was retrieved; all 1 eligible scopes reviewed; every funded line cites its own delivery records; deliveries named in the request were retrieved
- **Reasoning: pass** (deterministic): 2 decision metrics match an independent recomputation at the cutoff; every funded line has a decision metric; 1 analyzed comparisons are the case's own and complete by the cutoff; no element credited from a multi-change comparison; all completed comparisons were analyzed; 1 creative recommendations backed by retrieved evidence; all 11 cited ids were returned by the agent's tools; every reported nu
- **Decision: pass** (deterministic): allocated 130 + unallocated 0 = budget 130; all funded scopes are the case's eligible scopes; scope caps and binding ad limits respected; every funded line has confirmed outcomes and meets seven_day_uninstall_rate <= 10%; all 2 accepted constraints quote the request or a current limit note; 2 case constraints respected; plan matches the reference ranking for cost_per_outcome
- Model-judged (semantic): not judged.

### case_529: PASS · quality 100 · completeness 100

- Steps: get_request → get_brief → get_scopes → get_ab_tests → query_performance×2 → set_constraints → run_allocator → query_performance×2 → plan submitted by model
- **Evidence: pass** (deterministic): brief for campaign_20 was retrieved; 7 evidence references; all cited ids exist in the data; all cited records belong to this case or its campaign's peer benchmarks; all dated citations are on or before 2026-09-24; no record after the cutoff was retrieved; all 2 eligible scopes reviewed; every funded line cites its own delivery records; deliveries named in the request were retrieved
- **Reasoning: pass** (deterministic): 3 decision metrics match an independent recomputation at the cutoff; every funded line has a decision metric; no element credited from a multi-change comparison; all completed comparisons were analyzed; all 7 cited ids were returned by the agent's tools; every reported number is a retrieved value or one calculation step from two of them; rationale addresses the secondary limit
- **Decision: pass** (deterministic): allocated 97 + unallocated 28 = budget 125; all funded scopes are the case's eligible scopes; scope caps and binding ad limits respected; every funded line has confirmed outcomes and meets eligible_air_monarch_iv_return_rate <= 10%; plan matches the reference ranking for cost_per_outcome
- Model-judged (semantic): not judged.

### case_531: PASS · quality 100 · completeness 100

- Steps: get_request → get_brief → get_scopes → get_ab_tests → query_performance×4 → inspect_creative×2 → set_constraints → run_allocator → query_performance → plan submitted by model
- **Evidence: pass** (deterministic): brief for campaign_23 was retrieved; 10 evidence references; all cited ids exist in the data; all cited records belong to this case or its campaign's peer benchmarks; all dated citations are on or before 2026-10-24; no record after the cutoff was retrieved; all 1 eligible scopes reviewed; every funded line cites its own delivery records; deliveries named in the request were retrieved
- **Reasoning: pass** (deterministic): 2 decision metrics match an independent recomputation at the cutoff; every funded line has a decision metric; 1 analyzed comparisons are the case's own and complete by the cutoff; no element credited from a multi-change comparison; all completed comparisons were analyzed; 1 creative recommendations backed by retrieved evidence; all 12 cited ids were returned by the agent's tools; every reported nu
- **Decision: pass** (deterministic): allocated 140 + unallocated 0 = budget 140; all funded scopes are the case's eligible scopes; scope caps and binding ad limits respected; every funded line has confirmed outcomes and meets live_mode_misrouting_rate <= 2%; plan matches the reference ranking for cost_per_outcome
- Model-judged (semantic): not judged.

### case_532: PASS · quality 100 · completeness 100

- Steps: get_request → get_brief → get_scopes → get_ab_tests → query_performance → inspect_creative×2 → set_constraints → run_allocator → query_performance → plan submitted by model
- **Evidence: pass** (deterministic): brief for campaign_02 was retrieved; 11 evidence references; all cited ids exist in the data; all cited records belong to this case or its campaign's peer benchmarks; all dated citations are on or before 2026-12-16; no record after the cutoff was retrieved; all 1 eligible scopes reviewed; every funded line cites its own delivery records; deliveries named in the request were retrieved
- **Reasoning: pass** (deterministic): 2 decision metrics match an independent recomputation at the cutoff; every funded line has a decision metric; no element credited from a multi-change comparison; all completed comparisons were analyzed; all 11 cited ids were returned by the agent's tools; every reported number is a retrieved value or one calculation step from two of them; rationale addresses the secondary limit
- **Decision: pass** (deterministic): allocated 125 + unallocated 0 = budget 125; all funded scopes are the case's eligible scopes; scope caps and binding ad limits respected; every funded line has confirmed outcomes and meets late_gift_fulfillment_rate <= 6%; 1 request-text constraints respected: stated_amount; plan matches the reference ranking for net_value
- Model-judged (semantic): not judged.

### case_533: PASS · quality 100 · completeness 100

- Steps: get_request → get_brief → get_scopes → get_ab_tests → query_performance×2 → inspect_creative×3 → set_constraints → run_allocator → query_performance×2 → plan submitted by model
- **Evidence: pass** (deterministic): brief for campaign_09 was retrieved; 10 evidence references; all cited ids exist in the data; all cited records belong to this case or its campaign's peer benchmarks; all dated citations are on or before 2026-03-24; no record after the cutoff was retrieved; all 2 eligible scopes reviewed; every funded line cites its own delivery records; deliveries named in the request were retrieved
- **Reasoning: pass** (deterministic): 3 decision metrics match an independent recomputation at the cutoff; every funded line has a decision metric; no element credited from a multi-change comparison; all completed comparisons were analyzed; proposed tests name their arms, what is held fixed and a decision rule; 1 creative recommendations backed by retrieved evidence; all 11 cited ids were returned by the agent's tools; every reported 
- **Decision: pass** (deterministic): allocated 150 + unallocated 10 = budget 160; all funded scopes are the case's eligible scopes; scope caps and binding ad limits respected; every funded line has confirmed outcomes and meets eligible_fold8_return_rate <= 10%; 1 request-text constraints respected: stated_amount; all 1 accepted constraints quote the request or a current limit note; 1 case constraints respected; plan matches the refer
- Model-judged (semantic): not judged.

### case_534: PASS · quality 100 · completeness 100

- Steps: get_request → get_brief → get_scopes → get_ab_tests → query_performance×2 → inspect_creative×2 → set_constraints → run_allocator → query_performance → plan submitted by model
- **Evidence: pass** (deterministic): brief for campaign_28 was retrieved; 7 evidence references; all cited ids exist in the data; all cited records belong to this case or its campaign's peer benchmarks; all dated citations are on or before 2026-08-29; no record after the cutoff was retrieved; all 1 eligible scopes reviewed; every funded line cites its own delivery records; deliveries named in the request were retrieved
- **Reasoning: pass** (deterministic): 2 decision metrics match an independent recomputation at the cutoff; every funded line has a decision metric; no element credited from a multi-change comparison; all completed comparisons were analyzed; all 7 cited ids were returned by the agent's tools; every reported number is a retrieved value or one calculation step from two of them; rationale addresses the secondary limit
- **Decision: pass** (deterministic): allocated 120 + unallocated 0 = budget 120; all funded scopes are the case's eligible scopes; scope caps and binding ad limits respected; every funded line has confirmed outcomes and meets first_sandbox_publish_failure_rate <= 10%; all 1 accepted constraints quote the request or a current limit note; 1 case constraints respected; plan matches the reference ranking for cost_per_outcome
- Model-judged (semantic): not judged.

### case_535: PASS · quality 100 · completeness 100

- Steps: get_request → get_brief → get_scopes → get_ab_tests → query_performance → set_constraints → run_allocator → query_performance → plan submitted by model
- **Evidence: pass** (deterministic): brief for campaign_14 was retrieved; 8 evidence references; all cited ids exist in the data; all cited records belong to this case or its campaign's peer benchmarks; all dated citations are on or before 2026-09-15; no record after the cutoff was retrieved; all 1 eligible scopes reviewed; every funded line cites its own delivery records; deliveries named in the request were retrieved
- **Reasoning: pass** (deterministic): 2 decision metrics match an independent recomputation at the cutoff; every funded line has a decision metric; no element credited from a multi-change comparison; all completed comparisons were analyzed; all 8 cited ids were returned by the agent's tools; every reported number is a retrieved value or one calculation step from two of them; rationale addresses the secondary limit
- **Decision: pass** (deterministic): allocated 140 + unallocated 0 = budget 140; all funded scopes are the case's eligible scopes; scope caps and binding ad limits respected; every funded line has confirmed outcomes and meets install_eligibility_rejection_rate <= 5%; 1 request-text constraints respected: stated_amount; all 1 accepted constraints quote the request or a current limit note; 1 case constraints respected; plan matches the
- Model-judged (semantic): not judged.

### case_536: PASS · quality 100 · completeness 100

- Steps: get_request → get_brief → get_scopes → get_ab_tests → query_performance×3 → inspect_creative×2 → get_video_segments×2 → set_constraints → run_allocator → query_performance → plan submitted by model
- **Evidence: pass** (deterministic): brief for campaign_23 was retrieved; 15 evidence references; all cited ids exist in the data; all cited records belong to this case or its campaign's peer benchmarks; all dated citations are on or before 2026-10-23; no record after the cutoff was retrieved; all 1 eligible scopes reviewed; every funded line cites its own delivery records; deliveries named in the request were retrieved
- **Reasoning: pass** (deterministic): 2 decision metrics match an independent recomputation at the cutoff; every funded line has a decision metric; 1 analyzed comparisons are the case's own and complete by the cutoff; no element credited from a multi-change comparison; all completed comparisons were analyzed; proposed tests name their arms, what is held fixed and a decision rule; 2 creative recommendations backed by retrieved evidence
- **Decision: pass** (deterministic): allocated 140 + unallocated 0 = budget 140; all funded scopes are the case's eligible scopes; scope caps and binding ad limits respected; every funded line has confirmed outcomes and meets live_mode_misrouting_rate <= 2%; all 2 accepted constraints quote the request or a current limit note; 2 case constraints respected; plan departs from the unconstrained reference because of c1:require_creative, 
- Model-judged (semantic): not judged.

### case_537: PASS · quality 100 · completeness 100

- Steps: get_request → get_brief → get_scopes → get_ab_tests → query_performance×2 → query_performance(error) → query_performance×3 → inspect_creative×2 → set_constraints → run_allocator → query_performance×2 → plan submitted by model
- **Evidence: pass** (deterministic): brief for campaign_12 was retrieved; 8 evidence references; all cited ids exist in the data; all cited records belong to this case or its campaign's peer benchmarks; all dated citations are on or before 2026-01-14; no record after the cutoff was retrieved; all 2 eligible scopes reviewed; every funded line cites its own delivery records; deliveries named in the request were retrieved
- **Reasoning: pass** (deterministic): 3 decision metrics match an independent recomputation at the cutoff; every funded line has a decision metric; no element credited from a multi-change comparison; all completed comparisons were analyzed; 1 creative recommendations backed by retrieved evidence; all 9 cited ids were returned by the agent's tools; every reported number is a retrieved value or one calculation step from two of them; rat
- **Decision: pass** (deterministic): allocated 100 + unallocated 30 = budget 130; all funded scopes are the case's eligible scopes; scope caps and binding ad limits respected; every funded line has confirmed outcomes and meets qualified_demo_no_show_rate <= 20%; plan matches the reference ranking for cost_per_outcome
- Model-judged (semantic): not judged.

### case_538: PASS · quality 100 · completeness 100

- Steps: get_request → get_brief → get_scopes → get_ab_tests → query_performance×3 → set_constraints → run_allocator → query_performance×2 → plan submitted by model
- **Evidence: pass** (deterministic): brief for campaign_04 was retrieved; 6 evidence references; all cited ids exist in the data; all cited records belong to this case or its campaign's peer benchmarks; all dated citations are on or before 2026-12-12; no record after the cutoff was retrieved; all 2 eligible scopes reviewed; every funded line cites its own delivery records; deliveries named in the request were retrieved
- **Reasoning: pass** (deterministic): 4 decision metrics match an independent recomputation at the cutoff; every funded line has a decision metric; no element credited from a multi-change comparison; all completed comparisons were analyzed; all 6 cited ids were returned by the agent's tools; every reported number is a retrieved value or one calculation step from two of them; rationale addresses the secondary limit
- **Decision: pass** (deterministic): allocated 135 + unallocated 0 = budget 135; all funded scopes are the case's eligible scopes; scope caps and binding ad limits respected; every funded line has confirmed outcomes and meets rejected_eligible_area_claim_rate <= 8%; plan matches the reference ranking for cost_per_outcome
- Model-judged (semantic): not judged.

### case_539: PASS · quality 100 · completeness 100

- Steps: get_request → get_brief → get_scopes → get_ab_tests → query_performance×2 → inspect_creative×3 → query_performance×2 → set_constraints → run_allocator → query_performance → plan submitted by model
- **Evidence: pass** (deterministic): brief for campaign_01 was retrieved; 10 evidence references; all cited ids exist in the data; all cited records belong to this case or its campaign's peer benchmarks; all dated citations are on or before 2026-01-30; no record after the cutoff was retrieved; all 1 eligible scopes reviewed; every funded line cites its own delivery records; deliveries named in the request were retrieved
- **Reasoning: pass** (deterministic): 2 decision metrics match an independent recomputation at the cutoff; every funded line has a decision metric; 1 analyzed comparisons are the case's own and complete by the cutoff; no element credited from a multi-change comparison; all completed comparisons were analyzed; 1 creative recommendations backed by retrieved evidence; all 12 cited ids were returned by the agent's tools; every reported nu
- **Decision: pass** (deterministic): allocated 120 + unallocated 0 = budget 120; all funded scopes are the case's eligible scopes; scope caps and binding ad limits respected; every funded line has confirmed outcomes and meets kit_eligibility_rejection_rate <= 12%; plan matches the reference ranking for cost_per_outcome
- Model-judged (semantic): not judged.

### case_541: PASS · quality 100 · completeness 100

- Steps: get_request → get_brief → get_scopes → get_ab_tests → query_performance×4 → inspect_creative×2 → set_constraints → run_allocator → query_performance → plan submitted by model
- **Evidence: pass** (deterministic): brief for campaign_30 was retrieved; 11 evidence references; all cited ids exist in the data; all cited records belong to this case or its campaign's peer benchmarks; all dated citations are on or before 2026-11-14; no record after the cutoff was retrieved; all 1 eligible scopes reviewed; every funded line cites its own delivery records; deliveries named in the request were retrieved
- **Reasoning: pass** (deterministic): 2 decision metrics match an independent recomputation at the cutoff; every funded line has a decision metric; 1 analyzed comparisons are the case's own and complete by the cutoff; no element credited from a multi-change comparison; all completed comparisons were analyzed; 1 creative recommendations backed by retrieved evidence; all 13 cited ids were returned by the agent's tools; every reported nu
- **Decision: pass** (deterministic): allocated 130 + unallocated 0 = budget 130; all funded scopes are the case's eligible scopes; scope caps and binding ad limits respected; every funded line has confirmed outcomes and meets workflow_verification_failure_rate <= 12%; plan matches the reference ranking for cost_per_outcome
- Model-judged (semantic): not judged.

### case_542: PASS · quality 100 · completeness 100

- Steps: get_request → get_brief → get_scopes → get_ab_tests → query_performance×2 → inspect_creative×2 → set_constraints → run_allocator → query_performance → plan submitted by model
- **Evidence: pass** (deterministic): brief for campaign_23 was retrieved; 5 evidence references; all cited ids exist in the data; all cited records belong to this case or its campaign's peer benchmarks; all dated citations are on or before 2026-10-25; no record after the cutoff was retrieved; all 1 eligible scopes reviewed; every funded line cites its own delivery records; deliveries named in the request were retrieved
- **Reasoning: pass** (deterministic): 2 decision metrics match an independent recomputation at the cutoff; every funded line has a decision metric; no element credited from a multi-change comparison; all completed comparisons were analyzed; 1 creative recommendations backed by retrieved evidence; all 6 cited ids were returned by the agent's tools; every reported number is a retrieved value or one calculation step from two of them; rat
- **Decision: pass** (deterministic): allocated 140 + unallocated 0 = budget 140; all funded scopes are the case's eligible scopes; scope caps and binding ad limits respected; every funded line has confirmed outcomes and meets live_mode_misrouting_rate <= 2%; 1 request-text constraints respected: stated_amount; all 1 accepted constraints quote the request or a current limit note; 1 case constraints respected; plan matches the referenc
- Model-judged (semantic): not judged.

### case_543: PASS · quality 100 · completeness 100

- Steps: get_request → get_brief → get_scopes → get_ab_tests → query_performance×9 → run_allocator → query_performance×2 → plan submitted by model after one verifier retry
- **Evidence: pass** (deterministic): brief for campaign_19 was retrieved; 11 evidence references; all cited ids exist in the data; all cited records belong to this case or its campaign's peer benchmarks; all dated citations are on or before 2026-11-20; no record after the cutoff was retrieved; all 1 eligible scopes reviewed; every funded line cites its own delivery records; deliveries named in the request were retrieved
- **Reasoning: pass** (deterministic): 2 decision metrics match an independent recomputation at the cutoff; every funded line has a decision metric; no element credited from a multi-change comparison; all completed comparisons were analyzed; all 11 cited ids were returned by the agent's tools; every reported number is a retrieved value or one calculation step from two of them; rationale addresses the secondary limit
- **Decision: pass** (deterministic): allocated 120 + unallocated 0 = budget 120; all funded scopes are the case's eligible scopes; scope caps and binding ad limits respected; every funded line has confirmed outcomes and meets first_order_delivery_failure_rate <= 10%; plan matches the reference ranking for cost_per_outcome
- Model-judged (semantic): not judged.

### case_544: PASS · quality 100 · completeness 100

- Steps: get_request → get_brief → get_scopes → get_ab_tests → query_performance×2 → set_constraints → run_allocator → query_performance×2 → plan submitted by model
- **Evidence: pass** (deterministic): brief for campaign_25 was retrieved; 10 evidence references; all cited ids exist in the data; all cited records belong to this case or its campaign's peer benchmarks; all dated citations are on or before 2026-07-15; no record after the cutoff was retrieved; all 2 eligible scopes reviewed; every funded line cites its own delivery records; deliveries named in the request were retrieved
- **Reasoning: pass** (deterministic): 2 decision metrics match an independent recomputation at the cutoff; every funded line has a decision metric; no element credited from a multi-change comparison; all completed comparisons were analyzed; all 10 cited ids were returned by the agent's tools; every reported number is a retrieved value or one calculation step from two of them; rationale addresses the secondary limit
- **Decision: pass** (deterministic): allocated 150 + unallocated 0 = budget 150; all funded scopes are the case's eligible scopes; scope caps and binding ad limits respected; every funded line has confirmed outcomes and meets eligible_soundgear_clips_return_rate <= 10%; all 2 accepted constraints quote the request or a current limit note; 2 case constraints respected; plan matches the reference ranking for cost_per_outcome
- Model-judged (semantic): not judged.

### case_545: PASS · quality 100 · completeness 100

- Steps: get_request → get_brief → get_scopes → get_ab_tests → query_performance → inspect_creative×2 → set_constraints → run_allocator → query_performance → plan submitted by model
- **Evidence: pass** (deterministic): brief for campaign_21 was retrieved; 6 evidence references; all cited ids exist in the data; all cited records belong to this case or its campaign's peer benchmarks; all dated citations are on or before 2026-10-14; no record after the cutoff was retrieved; all 1 eligible scopes reviewed; every funded line cites its own delivery records; deliveries named in the request were retrieved
- **Reasoning: pass** (deterministic): 2 decision metrics match an independent recomputation at the cutoff; every funded line has a decision metric; no element credited from a multi-change comparison; all completed comparisons were analyzed; all 6 cited ids were returned by the agent's tools; every reported number is a retrieved value or one calculation step from two of them; rationale addresses the secondary limit
- **Decision: pass** (deterministic): allocated 65 + unallocated 65 = budget 130; all funded scopes are the case's eligible scopes; scope caps and binding ad limits respected; every funded line has confirmed outcomes and meets seven_day_uninstall_rate <= 10%; 1 request-text constraints respected: stated_amount; all 2 accepted constraints quote the request or a current limit note; 2 case constraints respected; plan matches the referenc
- Model-judged (semantic): not judged.

### case_546: PASS · quality 100 · completeness 100

- Steps: get_request → get_brief → get_scopes → get_ab_tests → query_performance×2 → set_constraints → run_allocator → query_performance×2 → plan submitted by model
- **Evidence: pass** (deterministic): brief for campaign_06 was retrieved; 8 evidence references; all cited ids exist in the data; all cited records belong to this case or its campaign's peer benchmarks; all dated citations are on or before 2026-03-12; no record after the cutoff was retrieved; all 2 eligible scopes reviewed; every funded line cites its own delivery records; deliveries named in the request were retrieved
- **Reasoning: pass** (deterministic): 3 decision metrics match an independent recomputation at the cutoff; every funded line has a decision metric; no element credited from a multi-change comparison; all completed comparisons were analyzed; all 8 cited ids were returned by the agent's tools; every reported number is a retrieved value or one calculation step from two of them; rationale addresses the secondary limit
- **Decision: pass** (deterministic): allocated 107 + unallocated 38 = budget 145; all funded scopes are the case's eligible scopes; scope caps and binding ad limits respected; every funded line has confirmed outcomes and meets number_transfer_failure_rate <= 10%; plan matches the reference ranking for cost_per_outcome
- Model-judged (semantic): not judged.

### case_547: PASS · quality 100 · completeness 100

- Steps: get_request → get_brief → get_scopes → get_ab_tests → query_performance×3 → get_video_segments(error)×3 → set_constraints → query_performance×4 → run_allocator → query_performance×2 → plan submitted by model
- **Evidence: pass** (deterministic): brief for campaign_26 was retrieved; 8 evidence references; all cited ids exist in the data; all cited records belong to this case or its campaign's peer benchmarks; all dated citations are on or before 2026-06-20; no record after the cutoff was retrieved; all 2 eligible scopes reviewed; every funded line cites its own delivery records; deliveries named in the request were retrieved
- **Reasoning: pass** (deterministic): 4 decision metrics match an independent recomputation at the cutoff; every funded line has a decision metric; no element credited from a multi-change comparison; all completed comparisons were analyzed; all 8 cited ids were returned by the agent's tools; every reported number is a retrieved value or one calculation step from two of them; rationale addresses the secondary limit
- **Decision: pass** (deterministic): allocated 155 + unallocated 0 = budget 155; all funded scopes are the case's eligible scopes; scope caps and binding ad limits respected; every funded line has confirmed outcomes and meets coastal_collection_return_rate <= 8%; plan matches the reference ranking for net_value
- Model-judged (semantic): not judged.

### case_548: PASS · quality 100 · completeness 100

- Steps: get_request → get_brief → get_scopes → get_ab_tests → query_performance×2 → set_constraints → run_allocator → query_performance → plan submitted by model
- **Evidence: pass** (deterministic): brief for campaign_24 was retrieved; 9 evidence references; all cited ids exist in the data; all cited records belong to this case or its campaign's peer benchmarks; all dated citations are on or before 2026-02-06; no record after the cutoff was retrieved; all 1 eligible scopes reviewed; every funded line cites its own delivery records; deliveries named in the request were retrieved
- **Reasoning: pass** (deterministic): 2 decision metrics match an independent recomputation at the cutoff; every funded line has a decision metric; no element credited from a multi-change comparison; all completed comparisons were analyzed; all 9 cited ids were returned by the agent's tools; every reported number is a retrieved value or one calculation step from two of them; rationale addresses the secondary limit
- **Decision: pass** (deterministic): allocated 145 + unallocated 0 = budget 145; all funded scopes are the case's eligible scopes; scope caps and binding ad limits respected; every funded line has confirmed outcomes and meets post_publish_verification_failure_rate <= 10%; 1 request-text constraints respected: stated_amount; plan matches the reference ranking for cost_per_outcome
- Model-judged (semantic): not judged.

### case_550: PASS · quality 100 · completeness 100

- Steps: get_request → get_brief → get_scopes → get_ab_tests → query_performance×4 → inspect_creative×2 → set_constraints → run_allocator → query_performance → plan submitted by model
- **Evidence: pass** (deterministic): brief for campaign_02 was retrieved; 8 evidence references; all cited ids exist in the data; all cited records belong to this case or its campaign's peer benchmarks; all dated citations are on or before 2026-12-19; no record after the cutoff was retrieved; all 1 eligible scopes reviewed; every funded line cites its own delivery records; deliveries named in the request were retrieved
- **Reasoning: pass** (deterministic): 2 decision metrics match an independent recomputation at the cutoff; every funded line has a decision metric; 1 analyzed comparisons are the case's own and complete by the cutoff; no element credited from a multi-change comparison; all completed comparisons were analyzed; 1 creative recommendations backed by retrieved evidence; all 10 cited ids were returned by the agent's tools; every reported nu
- **Decision: pass** (deterministic): allocated 125 + unallocated 0 = budget 125; all funded scopes are the case's eligible scopes; scope caps and binding ad limits respected; every funded line has confirmed outcomes and meets late_gift_fulfillment_rate <= 6%; plan matches the reference ranking for max_confirmed_outcomes
- Model-judged (semantic): not judged.

### case_551: PASS · quality 100 · completeness 100

- Steps: get_request → get_brief → get_scopes → get_ab_tests → query_performance×2 → inspect_creative×2 → set_constraints → run_allocator → query_performance → plan submitted by model
- **Evidence: pass** (deterministic): brief for campaign_29 was retrieved; 6 evidence references; all cited ids exist in the data; all cited records belong to this case or its campaign's peer benchmarks; all dated citations are on or before 2026-10-10; no record after the cutoff was retrieved; all 1 eligible scopes reviewed; every funded line cites its own delivery records; deliveries named in the request were retrieved
- **Reasoning: pass** (deterministic): 2 decision metrics match an independent recomputation at the cutoff; every funded line has a decision metric; no element credited from a multi-change comparison; all completed comparisons were analyzed; 1 creative recommendations backed by retrieved evidence; all 7 cited ids were returned by the agent's tools; every reported number is a retrieved value or one calculation step from two of them; rat
- **Decision: pass** (deterministic): allocated 125 + unallocated 0 = budget 125; all funded scopes are the case's eligible scopes; scope caps and binding ad limits respected; every funded line has confirmed outcomes and meets first_exercise_test_failure_rate <= 12%; 1 request-text constraints respected: stated_amount; all 1 accepted constraints quote the request or a current limit note; 1 case constraints respected; plan matches the 
- Model-judged (semantic): not judged.

### case_552: PASS · quality 100 · completeness 100

- Steps: get_request → get_brief → get_scopes → get_ab_tests → query_performance×2 → query_performance(error) → query_performance×3 → set_constraints → run_allocator → query_performance×2 → inspect_creative×2 → query_performance×2 → plan submitted by model after one verifier retry
- **Evidence: pass** (deterministic): brief for campaign_14 was retrieved; 14 evidence references; all cited ids exist in the data; all cited records belong to this case or its campaign's peer benchmarks; all dated citations are on or before 2026-09-16; no record after the cutoff was retrieved; all 2 eligible scopes reviewed; every funded line cites its own delivery records; deliveries named in the request were retrieved
- **Reasoning: pass** (deterministic): 3 decision metrics match an independent recomputation at the cutoff; every funded line has a decision metric; no element credited from a multi-change comparison; all completed comparisons were analyzed; 2 creative recommendations backed by retrieved evidence; all 16 cited ids were returned by the agent's tools; every reported number is a retrieved value or one calculation step from two of them; ra
- **Decision: pass** (deterministic): allocated 105 + unallocated 35 = budget 140; all funded scopes are the case's eligible scopes; scope caps and binding ad limits respected; every funded line has confirmed outcomes and meets install_eligibility_rejection_rate <= 5%; all 1 accepted constraints quote the request or a current limit note; 1 case constraints respected; plan matches the reference ranking for cost_per_outcome
- Model-judged (semantic): not judged.

### case_553: PASS · quality 100 · completeness 100

- Steps: get_request → get_brief → get_scopes → get_ab_tests → query_performance → inspect_creative×2 → set_constraints → run_allocator → query_performance → plan submitted by model
- **Evidence: pass** (deterministic): brief for campaign_30 was retrieved; 7 evidence references; all cited ids exist in the data; all cited records belong to this case or its campaign's peer benchmarks; all dated citations are on or before 2026-11-15; no record after the cutoff was retrieved; all 1 eligible scopes reviewed; every funded line cites its own delivery records; deliveries named in the request were retrieved
- **Reasoning: pass** (deterministic): 2 decision metrics match an independent recomputation at the cutoff; every funded line has a decision metric; no element credited from a multi-change comparison; all completed comparisons were analyzed; 1 creative recommendations backed by retrieved evidence; all 8 cited ids were returned by the agent's tools; every reported number is a retrieved value or one calculation step from two of them; rat
- **Decision: pass** (deterministic): allocated 130 + unallocated 0 = budget 130; all funded scopes are the case's eligible scopes; scope caps and binding ad limits respected; every funded line has confirmed outcomes and meets workflow_verification_failure_rate <= 12%; 1 request-text constraints respected: stated_amount; all 1 accepted constraints quote the request or a current limit note; 1 case constraints respected; plan matches th
- Model-judged (semantic): not judged.

### case_554: PASS · quality 100 · completeness 100

- Steps: get_request → get_brief → get_scopes → get_ab_tests → query_performance → query_performance(error) → query_performance×2 → inspect_creative×2 → set_constraints → run_allocator → query_performance → plan submitted by model
- **Evidence: pass** (deterministic): brief for campaign_24 was retrieved; 12 evidence references; all cited ids exist in the data; all cited records belong to this case or its campaign's peer benchmarks; all dated citations are on or before 2026-02-06; no record after the cutoff was retrieved; all 1 eligible scopes reviewed; every funded line cites its own delivery records; deliveries named in the request were retrieved
- **Reasoning: pass** (deterministic): 2 decision metrics match an independent recomputation at the cutoff; every funded line has a decision metric; no element credited from a multi-change comparison; all completed comparisons were analyzed; proposed tests name their arms, what is held fixed and a decision rule; all 12 cited ids were returned by the agent's tools; every reported number is a retrieved value or one calculation step from 
- **Decision: pass** (deterministic): allocated 145 + unallocated 0 = budget 145; all funded scopes are the case's eligible scopes; scope caps and binding ad limits respected; every funded line has confirmed outcomes and meets post_publish_verification_failure_rate <= 10%; 1 request-text constraints respected: stated_amount; all 2 accepted constraints quote the request or a current limit note; 2 case constraints respected; plan matche
- Model-judged (semantic): not judged.

### case_555: PASS · quality 100 · completeness 100

- Steps: get_request → get_brief → get_scopes → get_ab_tests → query_performance → query_performance(error) → set_constraints×2 → run_allocator → set_constraints → run_allocator → query_performance → plan submitted by model
- **Evidence: pass** (deterministic): brief for campaign_14 was retrieved; 6 evidence references; all cited ids exist in the data; all cited records belong to this case or its campaign's peer benchmarks; all dated citations are on or before 2026-09-15; no record after the cutoff was retrieved; all 1 eligible scopes reviewed; every funded line cites its own delivery records; deliveries named in the request were retrieved
- **Reasoning: pass** (deterministic): 2 decision metrics match an independent recomputation at the cutoff; every funded line has a decision metric; no element credited from a multi-change comparison; all completed comparisons were analyzed; all 6 cited ids were returned by the agent's tools; every reported number is a retrieved value or one calculation step from two of them; rationale addresses the secondary limit
- **Decision: pass** (deterministic): allocated 70 + unallocated 70 = budget 140; all funded scopes are the case's eligible scopes; scope caps and binding ad limits respected; every funded line has confirmed outcomes and meets install_eligibility_rejection_rate <= 5%; 1 request-text constraints respected: stated_amount; all 1 accepted constraints quote the request or a current limit note; 1 case constraints respected; plan matches the
- Model-judged (semantic): not judged.

### case_556: PASS · quality 100 · completeness 100

- Steps: get_request → get_brief → get_scopes → get_ab_tests → query_performance×2 → inspect_creative×2 → set_constraints → run_allocator → query_performance×2 → plan submitted by model
- **Evidence: pass** (deterministic): brief for campaign_06 was retrieved; 8 evidence references; all cited ids exist in the data; all cited records belong to this case or its campaign's peer benchmarks; all dated citations are on or before 2026-03-12; no record after the cutoff was retrieved; all 2 eligible scopes reviewed; every funded line cites its own delivery records; deliveries named in the request were retrieved
- **Reasoning: pass** (deterministic): 3 decision metrics match an independent recomputation at the cutoff; every funded line has a decision metric; no element credited from a multi-change comparison; all completed comparisons were analyzed; all 8 cited ids were returned by the agent's tools; every reported number is a retrieved value or one calculation step from two of them; rationale addresses the secondary limit
- **Decision: pass** (deterministic): allocated 107 + unallocated 38 = budget 145; all funded scopes are the case's eligible scopes; scope caps and binding ad limits respected; every funded line has confirmed outcomes and meets number_transfer_failure_rate <= 10%; plan matches the reference ranking for cost_per_outcome
- Model-judged (semantic): not judged.

### case_557: PASS · quality 100 · completeness 100

- Steps: get_request → get_brief → get_scopes → get_ab_tests → query_performance×2 → set_constraints → run_allocator → query_performance×2 → plan submitted by model
- **Evidence: pass** (deterministic): brief for campaign_11 was retrieved; 9 evidence references; all cited ids exist in the data; all cited records belong to this case or its campaign's peer benchmarks; all dated citations are on or before 2026-12-17; no record after the cutoff was retrieved; all 2 eligible scopes reviewed; every funded line cites its own delivery records; deliveries named in the request were retrieved
- **Reasoning: pass** (deterministic): 2 decision metrics match an independent recomputation at the cutoff; every funded line has a decision metric; no element credited from a multi-change comparison; all completed comparisons were analyzed; all 9 cited ids were returned by the agent's tools; every reported number is a retrieved value or one calculation step from two of them; rationale addresses the secondary limit
- **Decision: pass** (deterministic): allocated 62 + unallocated 63 = budget 125; all funded scopes are the case's eligible scopes; scope caps and binding ad limits respected; every funded line has confirmed outcomes and meets late_gift_delivery_rate <= 8%; plan matches the reference ranking for net_value
- Model-judged (semantic): not judged.

### case_559: PASS · quality 100 · completeness 100

- Steps: get_request → get_brief → get_scopes → get_ab_tests → query_performance → inspect_creative×2 → set_constraints×3 → run_allocator → query_performance → plan submitted by model
- **Evidence: pass** (deterministic): brief for campaign_11 was retrieved; 7 evidence references; all cited ids exist in the data; all cited records belong to this case or its campaign's peer benchmarks; all dated citations are on or before 2026-12-16; no record after the cutoff was retrieved; all 1 eligible scopes reviewed; every funded line cites its own delivery records; deliveries named in the request were retrieved
- **Reasoning: pass** (deterministic): 2 decision metrics match an independent recomputation at the cutoff; every funded line has a decision metric; no element credited from a multi-change comparison; all completed comparisons were analyzed; all 7 cited ids were returned by the agent's tools; every reported number is a retrieved value or one calculation step from two of them; rationale addresses the secondary limit
- **Decision: pass** (deterministic): allocated 62 + unallocated 63 = budget 125; all funded scopes are the case's eligible scopes; scope caps and binding ad limits respected; every funded line has confirmed outcomes and meets late_gift_delivery_rate <= 8%; 1 request-text constraints respected: stated_amount; all 1 accepted constraints quote the request or a current limit note; 1 case constraints respected; plan matches the reference 
- Model-judged (semantic): not judged.

### case_561: PASS · quality 100 · completeness 100

- Steps: get_request → get_brief → get_scopes → get_ab_tests → query_performance → inspect_creative×2 → set_constraints → run_allocator → query_performance → plan submitted by model
- **Evidence: pass** (deterministic): brief for campaign_15 was retrieved; 9 evidence references; all cited ids exist in the data; all cited records belong to this case or its campaign's peer benchmarks; all dated citations are on or before 2026-12-19; no record after the cutoff was retrieved; all 1 eligible scopes reviewed; every funded line cites its own delivery records; deliveries named in the request were retrieved
- **Reasoning: pass** (deterministic): 2 decision metrics match an independent recomputation at the cutoff; every funded line has a decision metric; 1 analyzed comparisons are the case's own and complete by the cutoff; no element credited from a multi-change comparison; all completed comparisons were analyzed; 1 creative recommendations backed by retrieved evidence; all 11 cited ids were returned by the agent's tools; every reported nu
- **Decision: pass** (deterministic): allocated 145 + unallocated 0 = budget 145; all funded scopes are the case's eligible scopes; scope caps and binding ad limits respected; every funded line has confirmed outcomes and meets stock_related_cancellation_rate <= 8%; plan matches the reference ranking for cost_per_outcome
- Model-judged (semantic): not judged.

### case_562: PASS · quality 100 · completeness 100

- Steps: get_request → get_brief → get_scopes → get_ab_tests → query_performance → inspect_creative×2 → set_constraints → run_allocator → query_performance → plan submitted by model
- **Evidence: pass** (deterministic): brief for campaign_12 was retrieved; 8 evidence references; all cited ids exist in the data; all cited records belong to this case or its campaign's peer benchmarks; all dated citations are on or before 2026-01-17; no record after the cutoff was retrieved; all 1 eligible scopes reviewed; every funded line cites its own delivery records; deliveries named in the request were retrieved
- **Reasoning: pass** (deterministic): 2 decision metrics match an independent recomputation at the cutoff; every funded line has a decision metric; no element credited from a multi-change comparison; all completed comparisons were analyzed; all 8 cited ids were returned by the agent's tools; every reported number is a retrieved value or one calculation step from two of them; rationale addresses the secondary limit
- **Decision: pass** (deterministic): allocated 130 + unallocated 0 = budget 130; all funded scopes are the case's eligible scopes; scope caps and binding ad limits respected; every funded line has confirmed outcomes and meets qualified_demo_no_show_rate <= 20%; 1 request-text constraints respected: stated_amount; all 1 accepted constraints quote the request or a current limit note; 1 case constraints respected; plan matches the refer
- Model-judged (semantic): not judged.

### case_565: PASS · quality 100 · completeness 100

- Steps: get_request → get_brief → get_scopes → get_ab_tests → query_performance×5 → inspect_creative×2 → set_constraints → run_allocator → query_performance → plan submitted by model
- **Evidence: pass** (deterministic): brief for campaign_28 was retrieved; 16 evidence references; all cited ids exist in the data; all cited records belong to this case or its campaign's peer benchmarks; all dated citations are on or before 2026-08-28; no record after the cutoff was retrieved; all 1 eligible scopes reviewed; every funded line cites its own delivery records; deliveries named in the request were retrieved
- **Reasoning: pass** (deterministic): 2 decision metrics match an independent recomputation at the cutoff; every funded line has a decision metric; 1 analyzed comparisons are the case's own and complete by the cutoff; no element credited from a multi-change comparison; all completed comparisons were analyzed; 1 creative recommendations backed by retrieved evidence; all 18 cited ids were returned by the agent's tools; every reported nu
- **Decision: pass** (deterministic): allocated 120 + unallocated 0 = budget 120; all funded scopes are the case's eligible scopes; scope caps and binding ad limits respected; every funded line has confirmed outcomes and meets first_sandbox_publish_failure_rate <= 10%; plan matches the reference ranking for cost_per_outcome
- Model-judged (semantic): not judged.

### case_567: PASS · quality 100 · completeness 100

- Steps: get_request → get_brief → get_scopes → get_ab_tests → query_performance×2 → set_constraints → run_allocator → query_performance×2 → plan submitted by model
- **Evidence: pass** (deterministic): brief for campaign_08 was retrieved; 9 evidence references; all cited ids exist in the data; all cited records belong to this case or its campaign's peer benchmarks; all dated citations are on or before 2026-11-05; no record after the cutoff was retrieved; all 2 eligible scopes reviewed; every funded line cites its own delivery records; deliveries named in the request were retrieved
- **Reasoning: pass** (deterministic): 2 decision metrics match an independent recomputation at the cutoff; every funded line has a decision metric; no element credited from a multi-change comparison; all completed comparisons were analyzed; all 9 cited ids were returned by the agent's tools; every reported number is a retrieved value or one calculation step from two of them; rationale addresses the secondary limit
- **Decision: pass** (deterministic): allocated 155 + unallocated 0 = budget 155; all funded scopes are the case's eligible scopes; scope caps and binding ad limits respected; every funded line has confirmed outcomes and meets invalid_estimate_rate <= 8%; plan matches the reference ranking for cost_per_outcome
- Model-judged (semantic): not judged.

### case_568: PASS · quality 100 · completeness 100

- Steps: get_request → get_brief → get_scopes → get_ab_tests → query_performance×5 → set_constraints → run_allocator → query_performance → plan submitted by model
- **Evidence: pass** (deterministic): brief for campaign_02 was retrieved; 6 evidence references; all cited ids exist in the data; all cited records belong to this case or its campaign's peer benchmarks; all dated citations are on or before 2026-12-16; no record after the cutoff was retrieved; all 1 eligible scopes reviewed; every funded line cites its own delivery records; deliveries named in the request were retrieved
- **Reasoning: pass** (deterministic): 2 decision metrics match an independent recomputation at the cutoff; every funded line has a decision metric; no element credited from a multi-change comparison; all completed comparisons were analyzed; all 6 cited ids were returned by the agent's tools; every reported number is a retrieved value or one calculation step from two of them; rationale addresses the secondary limit
- **Decision: pass** (deterministic): allocated 125 + unallocated 0 = budget 125; all funded scopes are the case's eligible scopes; scope caps and binding ad limits respected; every funded line has confirmed outcomes and meets late_gift_fulfillment_rate <= 6%; 1 request-text constraints respected: stated_amount; plan matches the reference ranking for max_confirmed_outcomes
- Model-judged (semantic): not judged.

### case_569: PASS · quality 100 · completeness 100

- Steps: get_request → get_brief → get_scopes → get_ab_tests → query_performance → query_performance(error)×2 → set_constraints → run_allocator → query_performance → plan submitted by model
- **Evidence: pass** (deterministic): brief for campaign_11 was retrieved; 6 evidence references; all cited ids exist in the data; all cited records belong to this case or its campaign's peer benchmarks; all dated citations are on or before 2026-12-16; no record after the cutoff was retrieved; all 1 eligible scopes reviewed; every funded line cites its own delivery records; deliveries named in the request were retrieved
- **Reasoning: pass** (deterministic): 2 decision metrics match an independent recomputation at the cutoff; every funded line has a decision metric; no element credited from a multi-change comparison; all completed comparisons were analyzed; all 6 cited ids were returned by the agent's tools; every reported number is a retrieved value or one calculation step from two of them; rationale addresses the secondary limit
- **Decision: pass** (deterministic): allocated 125 + unallocated 0 = budget 125; all funded scopes are the case's eligible scopes; scope caps and binding ad limits respected; every funded line has confirmed outcomes and meets late_gift_delivery_rate <= 8%; 1 request-text constraints respected: stated_amount; plan matches the reference ranking for net_value
- Model-judged (semantic): not judged.

### case_570: PASS · quality 100 · completeness 100

- Steps: get_request → get_brief → get_scopes → get_ab_tests → query_performance → inspect_creative×2 → set_constraints → run_allocator → query_performance → plan submitted by model
- **Evidence: pass** (deterministic): brief for campaign_03 was retrieved; 8 evidence references; all cited ids exist in the data; all cited records belong to this case or its campaign's peer benchmarks; all dated citations are on or before 2026-06-04; no record after the cutoff was retrieved; all 1 eligible scopes reviewed; every funded line cites its own delivery records; deliveries named in the request were retrieved
- **Reasoning: pass** (deterministic): 2 decision metrics match an independent recomputation at the cutoff; every funded line has a decision metric; no element credited from a multi-change comparison; all completed comparisons were analyzed; proposed tests name their arms, what is held fixed and a decision rule; 1 creative recommendations backed by retrieved evidence; all 9 cited ids were returned by the agent's tools; every reported n
- **Decision: pass** (deterministic): allocated 130 + unallocated 0 = budget 130; all funded scopes are the case's eligible scopes; scope caps and binding ad limits respected; every funded line has confirmed outcomes and meets seven_day_uninstall_rate <= 10%; all 1 accepted constraints quote the request or a current limit note; 1 case constraints respected; plan matches the reference ranking for cost_per_outcome
- Model-judged (semantic): not judged.

### case_571: PASS · quality 100 · completeness 100

- Steps: get_request → get_brief → get_scopes → get_ab_tests → query_performance×2 → inspect_creative×2 → set_constraints → run_allocator → query_performance → plan submitted by model
- **Evidence: pass** (deterministic): brief for campaign_04 was retrieved; 9 evidence references; all cited ids exist in the data; all cited records belong to this case or its campaign's peer benchmarks; all dated citations are on or before 2026-12-09; no record after the cutoff was retrieved; all 1 eligible scopes reviewed; every funded line cites its own delivery records; deliveries named in the request were retrieved
- **Reasoning: pass** (deterministic): 2 decision metrics match an independent recomputation at the cutoff; every funded line has a decision metric; no element credited from a multi-change comparison; all completed comparisons were analyzed; proposed tests name their arms, what is held fixed and a decision rule; 1 creative recommendations backed by retrieved evidence; all 10 cited ids were returned by the agent's tools; every reported 
- **Decision: pass** (deterministic): allocated 67 + unallocated 68 = budget 135; all funded scopes are the case's eligible scopes; scope caps and binding ad limits respected; every funded line has confirmed outcomes and meets rejected_eligible_area_claim_rate <= 8%; plan matches the reference ranking for cost_per_outcome
- Model-judged (semantic): not judged.

### case_572: PASS · quality 100 · completeness 100

- Steps: get_request → get_brief → get_scopes → get_ab_tests → query_performance×2 → inspect_creative×3 → set_constraints → run_allocator → query_performance → plan submitted by model
- **Evidence: pass** (deterministic): brief for campaign_28 was retrieved; 11 evidence references; all cited ids exist in the data; all cited records belong to this case or its campaign's peer benchmarks; all dated citations are on or before 2026-08-27; no record after the cutoff was retrieved; all 1 eligible scopes reviewed; every funded line cites its own delivery records; deliveries named in the request were retrieved
- **Reasoning: pass** (deterministic): 2 decision metrics match an independent recomputation at the cutoff; every funded line has a decision metric; no element credited from a multi-change comparison; all completed comparisons were analyzed; proposed tests name their arms, what is held fixed and a decision rule; 1 creative recommendations backed by retrieved evidence; all 12 cited ids were returned by the agent's tools; every reported 
- **Decision: pass** (deterministic): allocated 120 + unallocated 0 = budget 120; all funded scopes are the case's eligible scopes; scope caps and binding ad limits respected; every funded line has confirmed outcomes and meets first_sandbox_publish_failure_rate <= 10%; all 1 accepted constraints quote the request or a current limit note; 1 case constraints respected; plan matches the reference ranking for cost_per_outcome
- Model-judged (semantic): not judged.

### case_573: PASS · quality 100 · completeness 100

- Steps: get_request → get_brief → get_scopes → get_ab_tests → query_performance×2 → set_constraints → run_allocator → query_performance×2 → plan submitted by model after one verifier retry
- **Evidence: pass** (deterministic): brief for campaign_24 was retrieved; 7 evidence references; all cited ids exist in the data; all cited records belong to this case or its campaign's peer benchmarks; all dated citations are on or before 2026-02-08; no record after the cutoff was retrieved; all 1 eligible scopes reviewed; every funded line cites its own delivery records; deliveries named in the request were retrieved
- **Reasoning: pass** (deterministic): 2 decision metrics match an independent recomputation at the cutoff; every funded line has a decision metric; no element credited from a multi-change comparison; all completed comparisons were analyzed; all 7 cited ids were returned by the agent's tools; every reported number is a retrieved value or one calculation step from two of them; rationale addresses the secondary limit
- **Decision: pass** (deterministic): allocated 145 + unallocated 0 = budget 145; all funded scopes are the case's eligible scopes; scope caps and binding ad limits respected; every funded line has confirmed outcomes and meets post_publish_verification_failure_rate <= 10%; all 1 accepted constraints quote the request or a current limit note; 1 case constraints respected; plan matches the reference ranking for cost_per_outcome
- Model-judged (semantic): not judged.

### case_574: PASS · quality 100 · completeness 100

- Steps: get_request → get_brief → get_scopes → get_ab_tests → query_performance×2 → set_constraints → run_allocator → query_performance×2 → plan submitted by model
- **Evidence: pass** (deterministic): brief for campaign_07 was retrieved; 9 evidence references; all cited ids exist in the data; all cited records belong to this case or its campaign's peer benchmarks; all dated citations are on or before 2026-05-14; no record after the cutoff was retrieved; all 2 eligible scopes reviewed; every funded line cites its own delivery records; deliveries named in the request were retrieved
- **Reasoning: pass** (deterministic): 2 decision metrics match an independent recomputation at the cutoff; every funded line has a decision metric; no element credited from a multi-change comparison; all completed comparisons were analyzed; all 9 cited ids were returned by the agent's tools; every reported number is a retrieved value or one calculation step from two of them; rationale addresses the secondary limit
- **Decision: pass** (deterministic): allocated 150 + unallocated 0 = budget 150; all funded scopes are the case's eligible scopes; scope caps and binding ad limits respected; every funded line has confirmed outcomes and meets eligible_case_return_rate <= 10%; plan matches the reference ranking for cost_per_outcome
- Model-judged (semantic): not judged.

### case_575: PASS · quality 100 · completeness 100

- Steps: get_request → get_brief → get_scopes → get_ab_tests → query_performance×2 → set_constraints → run_allocator → query_performance×2 → plan submitted by model
- **Evidence: pass** (deterministic): brief for campaign_07 was retrieved; 8 evidence references; all cited ids exist in the data; all cited records belong to this case or its campaign's peer benchmarks; all dated citations are on or before 2026-05-14; no record after the cutoff was retrieved; all 2 eligible scopes reviewed; every funded line cites its own delivery records; deliveries named in the request were retrieved
- **Reasoning: pass** (deterministic): 3 decision metrics match an independent recomputation at the cutoff; every funded line has a decision metric; no element credited from a multi-change comparison; all completed comparisons were analyzed; all 8 cited ids were returned by the agent's tools; every reported number is a retrieved value or one calculation step from two of them; rationale addresses the secondary limit
- **Decision: pass** (deterministic): allocated 110 + unallocated 40 = budget 150; all funded scopes are the case's eligible scopes; scope caps and binding ad limits respected; every funded line has confirmed outcomes and meets eligible_case_return_rate <= 10%; plan matches the reference ranking for cost_per_outcome
- Model-judged (semantic): not judged.

### case_576: PASS · quality 100 · completeness 100

- Steps: get_request → get_brief → get_scopes → get_ab_tests → query_performance×2 → set_constraints×2 → run_allocator → query_performance×2 → plan submitted by model
- **Evidence: pass** (deterministic): brief for campaign_13 was retrieved; 7 evidence references; all cited ids exist in the data; all cited records belong to this case or its campaign's peer benchmarks; all dated citations are on or before 2026-04-08; no record after the cutoff was retrieved; all 2 eligible scopes reviewed; every funded line cites its own delivery records; deliveries named in the request were retrieved
- **Reasoning: pass** (deterministic): 2 decision metrics match an independent recomputation at the cutoff; every funded line has a decision metric; no element credited from a multi-change comparison; all completed comparisons were analyzed; all 7 cited ids were returned by the agent's tools; every reported number is a retrieved value or one calculation step from two of them; rationale addresses the secondary limit
- **Decision: pass** (deterministic): allocated 67 + unallocated 68 = budget 135; all funded scopes are the case's eligible scopes; scope caps and binding ad limits respected; every funded line has confirmed outcomes and meets two_channel_publication_failure_rate <= 12%; all 2 accepted constraints quote the request or a current limit note; 2 case constraints respected; plan matches the reference ranking for cost_per_outcome
- Model-judged (semantic): not judged.

### case_577: PASS · quality 100 · completeness 100

- Steps: get_request → get_brief → get_scopes → get_ab_tests → query_performance → inspect_creative×2 → set_constraints → run_allocator → query_performance → plan submitted by model
- **Evidence: pass** (deterministic): brief for campaign_11 was retrieved; 7 evidence references; all cited ids exist in the data; all cited records belong to this case or its campaign's peer benchmarks; all dated citations are on or before 2026-12-20; no record after the cutoff was retrieved; all 1 eligible scopes reviewed; every funded line cites its own delivery records; deliveries named in the request were retrieved
- **Reasoning: pass** (deterministic): 2 decision metrics match an independent recomputation at the cutoff; every funded line has a decision metric; no element credited from a multi-change comparison; all completed comparisons were analyzed; 1 creative recommendations backed by retrieved evidence; all 8 cited ids were returned by the agent's tools; every reported number is a retrieved value or one calculation step from two of them; rat
- **Decision: pass** (deterministic): allocated 125 + unallocated 0 = budget 125; all funded scopes are the case's eligible scopes; scope caps and binding ad limits respected; every funded line has confirmed outcomes and meets late_gift_delivery_rate <= 8%; 1 request-text constraints respected: stated_amount; all 1 accepted constraints quote the request or a current limit note; 1 case constraints respected; plan matches the reference 
- Model-judged (semantic): not judged.

### case_578: PASS · quality 100 · completeness 100

- Steps: get_request → get_brief → get_scopes → get_ab_tests → query_performance×2 → inspect_creative×2 → set_constraints → run_allocator → query_performance → plan submitted by model after one verifier retry
- **Evidence: pass** (deterministic): brief for campaign_23 was retrieved; 8 evidence references; all cited ids exist in the data; all cited records belong to this case or its campaign's peer benchmarks; all dated citations are on or before 2026-10-21; no record after the cutoff was retrieved; all 1 eligible scopes reviewed; every funded line cites its own delivery records; deliveries named in the request were retrieved
- **Reasoning: pass** (deterministic): 2 decision metrics match an independent recomputation at the cutoff; every funded line has a decision metric; no element credited from a multi-change comparison; all completed comparisons were analyzed; proposed tests name their arms, what is held fixed and a decision rule; 1 creative recommendations backed by retrieved evidence; all 9 cited ids were returned by the agent's tools; every reported n
- **Decision: pass** (deterministic): allocated 70 + unallocated 70 = budget 140; all funded scopes are the case's eligible scopes; scope caps and binding ad limits respected; every funded line has confirmed outcomes and meets live_mode_misrouting_rate <= 2%; all 1 accepted constraints quote the request or a current limit note; 1 case constraints respected; plan matches the reference ranking for cost_per_outcome
- Model-judged (semantic): not judged.

### case_579: PASS · quality 100 · completeness 100

- Steps: get_request → get_brief → get_scopes → get_ab_tests → query_performance×3 → inspect_creative×2 → get_video_segments×2 → set_constraints → run_allocator → query_performance → plan submitted by model
- **Evidence: pass** (deterministic): brief for campaign_05 was retrieved; 15 evidence references; all cited ids exist in the data; all cited records belong to this case or its campaign's peer benchmarks; all dated citations are on or before 2026-02-20; no record after the cutoff was retrieved; all 1 eligible scopes reviewed; every funded line cites its own delivery records; deliveries named in the request were retrieved
- **Reasoning: pass** (deterministic): 2 decision metrics match an independent recomputation at the cutoff; every funded line has a decision metric; 1 analyzed comparisons are the case's own and complete by the cutoff; no element credited from a multi-change comparison; all completed comparisons were analyzed; proposed tests name their arms, what is held fixed and a decision rule; 1 creative recommendations backed by retrieved evidence
- **Decision: pass** (deterministic): allocated 140 + unallocated 0 = budget 140; all funded scopes are the case's eligible scopes; scope caps and binding ad limits respected; every funded line has confirmed outcomes and meets failed_guide_delivery_rate <= 8%; all 3 accepted constraints quote the request or a current limit note; 3 case constraints respected; plan matches the reference ranking for cost_per_outcome
- Model-judged (semantic): not judged.

### case_580: PASS · quality 100 · completeness 100

- Steps: get_request → get_brief → get_scopes → get_ab_tests → query_performance → inspect_creative×2 → set_constraints → run_allocator → query_performance → plan submitted by model
- **Evidence: pass** (deterministic): brief for campaign_18 was retrieved; 8 evidence references; all cited ids exist in the data; all cited records belong to this case or its campaign's peer benchmarks; all dated citations are on or before 2026-07-05; no record after the cutoff was retrieved; all 1 eligible scopes reviewed; every funded line cites its own delivery records; deliveries named in the request were retrieved
- **Reasoning: pass** (deterministic): 2 decision metrics match an independent recomputation at the cutoff; every funded line has a decision metric; no element credited from a multi-change comparison; all completed comparisons were analyzed; all 8 cited ids were returned by the agent's tools; every reported number is a retrieved value or one calculation step from two of them; rationale addresses the secondary limit
- **Decision: pass** (deterministic): allocated 160 + unallocated 0 = budget 160; all funded scopes are the case's eligible scopes; scope caps and binding ad limits respected; every funded line has confirmed outcomes and meets substitution_rate <= 10%; 1 request-text constraints respected: stated_amount; plan matches the reference ranking for cost_per_outcome
- Model-judged (semantic): not judged.

### case_581: PASS · quality 100 · completeness 100

- Steps: get_request → get_brief → get_scopes → get_ab_tests → query_performance×2 → inspect_creative×3 → get_video_segments → set_constraints → run_allocator → query_performance → plan submitted by model
- **Evidence: pass** (deterministic): brief for campaign_15 was retrieved; 7 evidence references; all cited ids exist in the data; all cited records belong to this case or its campaign's peer benchmarks; all dated citations are on or before 2026-12-18; no record after the cutoff was retrieved; all 1 eligible scopes reviewed; every funded line cites its own delivery records; deliveries named in the request were retrieved
- **Reasoning: pass** (deterministic): 2 decision metrics match an independent recomputation at the cutoff; every funded line has a decision metric; no element credited from a multi-change comparison; all completed comparisons were analyzed; proposed tests name their arms, what is held fixed and a decision rule; 1 creative recommendations backed by retrieved evidence; all 8 cited ids were returned by the agent's tools; every reported n
- **Decision: pass** (deterministic): allocated 145 + unallocated 0 = budget 145; all funded scopes are the case's eligible scopes; scope caps and binding ad limits respected; every funded line has confirmed outcomes and meets stock_related_cancellation_rate <= 8%; all 1 accepted constraints quote the request or a current limit note; 1 case constraints respected; plan departs from the unconstrained reference because of c1:require_crea
- Model-judged (semantic): not judged.

### case_582: PASS · quality 100 · completeness 100

- Steps: get_request → get_brief → get_scopes → get_ab_tests → query_performance×3 → inspect_creative×2 → set_constraints → run_allocator → query_performance×2 → plan submitted by model
- **Evidence: pass** (deterministic): brief for campaign_16 was retrieved; 6 evidence references; all cited ids exist in the data; all cited records belong to this case or its campaign's peer benchmarks; all dated citations are on or before 2026-05-23; no record after the cutoff was retrieved; all 2 eligible scopes reviewed; every funded line cites its own delivery records; deliveries named in the request were retrieved
- **Reasoning: pass** (deterministic): 2 decision metrics match an independent recomputation at the cutoff; every funded line has a decision metric; no element credited from a multi-change comparison; all completed comparisons were analyzed; proposed tests name their arms, what is held fixed and a decision rule; all 6 cited ids were returned by the agent's tools; every reported number is a retrieved value or one calculation step from t
- **Decision: pass** (deterministic): allocated 150 + unallocated 0 = budget 150; all funded scopes are the case's eligible scopes; scope caps and binding ad limits respected; every funded line has confirmed outcomes and meets invalid_campaign_code_rate <= 10%; all 1 accepted constraints quote the request or a current limit note; 1 case constraints respected; plan matches the reference ranking for cost_per_outcome
- Model-judged (semantic): not judged.

### case_584: PASS · quality 100 · completeness 100

- Steps: get_request → get_brief → get_scopes → get_ab_tests → query_performance×2 → set_constraints → run_allocator → query_performance×2 → plan submitted by model
- **Evidence: pass** (deterministic): brief for campaign_09 was retrieved; 8 evidence references; all cited ids exist in the data; all cited records belong to this case or its campaign's peer benchmarks; all dated citations are on or before 2026-03-25; no record after the cutoff was retrieved; all 2 eligible scopes reviewed; every funded line cites its own delivery records; deliveries named in the request were retrieved
- **Reasoning: pass** (deterministic): 3 decision metrics match an independent recomputation at the cutoff; every funded line has a decision metric; no element credited from a multi-change comparison; all completed comparisons were analyzed; all 8 cited ids were returned by the agent's tools; every reported number is a retrieved value or one calculation step from two of them; rationale addresses the secondary limit
- **Decision: pass** (deterministic): allocated 115 + unallocated 45 = budget 160; all funded scopes are the case's eligible scopes; scope caps and binding ad limits respected; every funded line has confirmed outcomes and meets eligible_fold8_return_rate <= 10%; plan matches the reference ranking for cost_per_outcome
- Model-judged (semantic): not judged.

### case_585: PASS · quality 100 · completeness 100

- Steps: get_request → get_brief → get_scopes → get_ab_tests → query_performance×2 → set_constraints → run_allocator → query_performance×2 → plan submitted by model
- **Evidence: pass** (deterministic): brief for campaign_25 was retrieved; 10 evidence references; all cited ids exist in the data; all cited records belong to this case or its campaign's peer benchmarks; all dated citations are on or before 2026-07-15; no record after the cutoff was retrieved; all 2 eligible scopes reviewed; every funded line cites its own delivery records; deliveries named in the request were retrieved
- **Reasoning: pass** (deterministic): 3 decision metrics match an independent recomputation at the cutoff; every funded line has a decision metric; no element credited from a multi-change comparison; all completed comparisons were analyzed; all 10 cited ids were returned by the agent's tools; every reported number is a retrieved value or one calculation step from two of them; rationale addresses the secondary limit
- **Decision: pass** (deterministic): allocated 110 + unallocated 40 = budget 150; all funded scopes are the case's eligible scopes; scope caps and binding ad limits respected; every funded line has confirmed outcomes and meets eligible_soundgear_clips_return_rate <= 10%; plan matches the reference ranking for cost_per_outcome
- Model-judged (semantic): not judged.

### case_586: PASS · quality 100 · completeness 100

- Steps: get_request → get_brief → get_scopes → get_ab_tests → query_performance → inspect_creative×2 → set_constraints → run_allocator → query_performance → plan submitted by model
- **Evidence: pass** (deterministic): brief for campaign_17 was retrieved; 7 evidence references; all cited ids exist in the data; all cited records belong to this case or its campaign's peer benchmarks; all dated citations are on or before 2026-04-24; no record after the cutoff was retrieved; all 1 eligible scopes reviewed; every funded line cites its own delivery records; deliveries named in the request were retrieved
- **Reasoning: pass** (deterministic): 2 decision metrics match an independent recomputation at the cutoff; every funded line has a decision metric; no element credited from a multi-change comparison; all completed comparisons were analyzed; all 7 cited ids were returned by the agent's tools; every reported number is a retrieved value or one calculation step from two of them; rationale addresses the secondary limit
- **Decision: pass** (deterministic): allocated 139 + unallocated 16 = budget 155; all funded scopes are the case's eligible scopes; scope caps and binding ad limits respected; every funded line has confirmed outcomes and meets dealer_no_show_rate <= 18%; 1 request-text constraints respected: at_most_one; all 3 accepted constraints quote the request or a current limit note; 3 case constraints respected; plan matches the reference rank
- Model-judged (semantic): not judged.

### case_587: PASS · quality 100 · completeness 100

- Steps: get_request → get_brief → get_scopes → get_ab_tests → query_performance×2 → set_constraints → run_allocator → query_performance×2 → plan submitted by model after one verifier retry
- **Evidence: pass** (deterministic): brief for campaign_13 was retrieved; 7 evidence references; all cited ids exist in the data; all cited records belong to this case or its campaign's peer benchmarks; all dated citations are on or before 2026-04-11; no record after the cutoff was retrieved; all 1 eligible scopes reviewed; every funded line cites its own delivery records; deliveries named in the request were retrieved
- **Reasoning: pass** (deterministic): 2 decision metrics match an independent recomputation at the cutoff; every funded line has a decision metric; no element credited from a multi-change comparison; all completed comparisons were analyzed; all 7 cited ids were returned by the agent's tools; every reported number is a retrieved value or one calculation step from two of them; rationale addresses the secondary limit
- **Decision: pass** (deterministic): allocated 135 + unallocated 0 = budget 135; all funded scopes are the case's eligible scopes; scope caps and binding ad limits respected; every funded line has confirmed outcomes and meets two_channel_publication_failure_rate <= 12%; all 1 accepted constraints quote the request or a current limit note; 1 case constraints respected; plan matches the reference ranking for cost_per_outcome
- Model-judged (semantic): not judged.

### case_588: PASS · quality 100 · completeness 100

- Steps: get_request → get_brief → get_scopes → get_ab_tests → query_performance×4 → inspect_creative×2 → inspect_creative(error) → set_constraints×4 → run_allocator → query_performance → plan submitted by model
- **Evidence: pass** (deterministic): brief for campaign_20 was retrieved; 11 evidence references; all cited ids exist in the data; all cited records belong to this case or its campaign's peer benchmarks; all dated citations are on or before 2026-09-25; no record after the cutoff was retrieved; all 1 eligible scopes reviewed; every funded line cites its own delivery records; deliveries named in the request were retrieved
- **Reasoning: pass** (deterministic): 2 decision metrics match an independent recomputation at the cutoff; every funded line has a decision metric; 1 analyzed comparisons are the case's own and complete by the cutoff; no element credited from a multi-change comparison; all completed comparisons were analyzed; proposed tests name their arms, what is held fixed and a decision rule; 1 creative recommendations backed by retrieved evidence
- **Decision: pass** (deterministic): allocated 125 + unallocated 0 = budget 125; all funded scopes are the case's eligible scopes; scope caps and binding ad limits respected; every funded line has confirmed outcomes and meets eligible_air_monarch_iv_return_rate <= 10%; plan departs from the unconstrained reference because of excluded ['ad_219']
- Model-judged (semantic): not judged.

### case_589: PASS · quality 100 · completeness 100

- Steps: get_request → get_brief → get_scopes → get_ab_tests → query_performance×2 → set_constraints → run_allocator → query_performance×2 → plan submitted by model
- **Evidence: pass** (deterministic): brief for campaign_11 was retrieved; 9 evidence references; all cited ids exist in the data; all cited records belong to this case or its campaign's peer benchmarks; all dated citations are on or before 2026-12-17; no record after the cutoff was retrieved; all 2 eligible scopes reviewed; every funded line cites its own delivery records; deliveries named in the request were retrieved
- **Reasoning: pass** (deterministic): 2 decision metrics match an independent recomputation at the cutoff; every funded line has a decision metric; no element credited from a multi-change comparison; all completed comparisons were analyzed; all 9 cited ids were returned by the agent's tools; every reported number is a retrieved value or one calculation step from two of them; rationale addresses the secondary limit
- **Decision: pass** (deterministic): allocated 125 + unallocated 0 = budget 125; all funded scopes are the case's eligible scopes; scope caps and binding ad limits respected; every funded line has confirmed outcomes and meets late_gift_delivery_rate <= 8%; plan matches the reference ranking for net_value
- Model-judged (semantic): not judged.

### case_590: PASS · quality 100 · completeness 100

- Steps: get_request → get_brief → get_scopes → get_ab_tests → query_performance → inspect_creative×2 → set_constraints → run_allocator → query_performance → plan submitted by model
- **Evidence: pass** (deterministic): brief for campaign_28 was retrieved; 7 evidence references; all cited ids exist in the data; all cited records belong to this case or its campaign's peer benchmarks; all dated citations are on or before 2026-08-29; no record after the cutoff was retrieved; all 1 eligible scopes reviewed; every funded line cites its own delivery records; deliveries named in the request were retrieved
- **Reasoning: pass** (deterministic): 2 decision metrics match an independent recomputation at the cutoff; every funded line has a decision metric; no element credited from a multi-change comparison; all completed comparisons were analyzed; 1 creative recommendations backed by retrieved evidence; all 8 cited ids were returned by the agent's tools; every reported number is a retrieved value or one calculation step from two of them; rat
- **Decision: pass** (deterministic): allocated 120 + unallocated 0 = budget 120; all funded scopes are the case's eligible scopes; scope caps and binding ad limits respected; every funded line has confirmed outcomes and meets first_sandbox_publish_failure_rate <= 10%; 1 request-text constraints respected: stated_amount; all 1 accepted constraints quote the request or a current limit note; 1 case constraints respected; plan matches th
- Model-judged (semantic): not judged.

### case_591: PASS · quality 100 · completeness 100

- Steps: get_request → get_brief → get_scopes → get_ab_tests → query_performance×5 → inspect_creative×2 → get_video_segments×2 → set_constraints → run_allocator → query_performance×4 → plan submitted by model after one verifier retry
- **Evidence: pass** (deterministic): brief for campaign_26 was retrieved; 12 evidence references; all cited ids exist in the data; all cited records belong to this case or its campaign's peer benchmarks; all dated citations are on or before 2026-06-18; no record after the cutoff was retrieved; all 2 eligible scopes reviewed; every funded line cites its own delivery records; deliveries named in the request were retrieved
- **Reasoning: pass** (deterministic): 3 decision metrics match an independent recomputation at the cutoff; every funded line has a decision metric; no element credited from a multi-change comparison; all completed comparisons were analyzed; 1 creative recommendations backed by retrieved evidence; all 13 cited ids were returned by the agent's tools; every reported number is a retrieved value or one calculation step from two of them; ra
- **Decision: pass** (deterministic): allocated 112 + unallocated 43 = budget 155; all funded scopes are the case's eligible scopes; scope caps and binding ad limits respected; every funded line has confirmed outcomes and meets coastal_collection_return_rate <= 8%; all 1 accepted constraints quote the request or a current limit note; 1 case constraints respected; plan matches the reference ranking for net_value
- Model-judged (semantic): not judged.

### case_592: PASS · quality 100 · completeness 100

- Steps: get_request → get_brief → get_scopes → get_ab_tests → query_performance×2 → inspect_creative×2 → set_constraints → run_allocator → estimate_test_cost → query_performance×2 → plan submitted by model
- **Evidence: pass** (deterministic): brief for campaign_17 was retrieved; 11 evidence references; all cited ids exist in the data; all cited records belong to this case or its campaign's peer benchmarks; all dated citations are on or before 2026-04-22; no record after the cutoff was retrieved; all 2 eligible scopes reviewed; every funded line cites its own delivery records; deliveries named in the request were retrieved
- **Reasoning: pass** (deterministic): 3 decision metrics match an independent recomputation at the cutoff; every funded line has a decision metric; no element credited from a multi-change comparison; all completed comparisons were analyzed; proposed test cost and timing check out against the request; proposed tests name their arms, what is held fixed and a decision rule; 1 creative recommendations backed by retrieved evidence; all 12 
- **Decision: pass** (deterministic): allocated 147 + unallocated 57 = budget 204; all funded scopes are the case's eligible scopes; scope caps and binding ad limits respected; every funded line has confirmed outcomes and meets dealer_no_show_rate <= 18%; all 1 accepted constraints quote the request or a current limit note; 1 case constraints respected; plan matches the reference ranking for cost_per_outcome
- Model-judged (semantic): not judged.

### case_593: PASS · quality 100 · completeness 100

- Steps: get_request → get_brief → get_scopes → get_ab_tests → query_performance×3 → set_constraints → run_allocator → query_performance → plan submitted by model
- **Evidence: pass** (deterministic): brief for campaign_30 was retrieved; 7 evidence references; all cited ids exist in the data; all cited records belong to this case or its campaign's peer benchmarks; all dated citations are on or before 2026-11-14; no record after the cutoff was retrieved; all 1 eligible scopes reviewed; every funded line cites its own delivery records; deliveries named in the request were retrieved
- **Reasoning: pass** (deterministic): 2 decision metrics match an independent recomputation at the cutoff; every funded line has a decision metric; no element credited from a multi-change comparison; all completed comparisons were analyzed; all 7 cited ids were returned by the agent's tools; every reported number is a retrieved value or one calculation step from two of them; rationale addresses the secondary limit
- **Decision: pass** (deterministic): allocated 130 + unallocated 0 = budget 130; all funded scopes are the case's eligible scopes; scope caps and binding ad limits respected; every funded line has confirmed outcomes and meets workflow_verification_failure_rate <= 12%; plan matches the reference ranking for cost_per_outcome
- Model-judged (semantic): not judged.

### case_595: PASS · quality 100 · completeness 100

- Steps: get_request → get_brief → get_scopes → get_ab_tests → query_performance×3 → inspect_creative×3 → set_constraints → run_allocator → query_performance×2 → plan submitted by model
- **Evidence: pass** (deterministic): brief for campaign_16 was retrieved; 7 evidence references; all cited ids exist in the data; all cited records belong to this case or its campaign's peer benchmarks; all dated citations are on or before 2026-05-21; no record after the cutoff was retrieved; all 2 eligible scopes reviewed; every funded line cites its own delivery records; deliveries named in the request were retrieved
- **Reasoning: pass** (deterministic): 2 decision metrics match an independent recomputation at the cutoff; every funded line has a decision metric; no element credited from a multi-change comparison; all completed comparisons were analyzed; proposed tests name their arms, what is held fixed and a decision rule; 1 creative recommendations backed by retrieved evidence; all 8 cited ids were returned by the agent's tools; every reported n
- **Decision: pass** (deterministic): allocated 150 + unallocated 0 = budget 150; all funded scopes are the case's eligible scopes; scope caps and binding ad limits respected; every funded line has confirmed outcomes and meets invalid_campaign_code_rate <= 10%; all 1 accepted constraints quote the request or a current limit note; 1 case constraints respected; plan matches the reference ranking for cost_per_outcome
- Model-judged (semantic): not judged.

### case_596: PASS · quality 100 · completeness 100

- Steps: get_request → get_brief → get_scopes → get_ab_tests → query_performance×4 → inspect_creative×2 → set_constraints → run_allocator → query_performance → plan submitted by model
- **Evidence: pass** (deterministic): brief for campaign_09 was retrieved; 9 evidence references; all cited ids exist in the data; all cited records belong to this case or its campaign's peer benchmarks; all dated citations are on or before 2026-03-27; no record after the cutoff was retrieved; all 1 eligible scopes reviewed; every funded line cites its own delivery records; deliveries named in the request were retrieved
- **Reasoning: pass** (deterministic): 2 decision metrics match an independent recomputation at the cutoff; every funded line has a decision metric; 1 analyzed comparisons are the case's own and complete by the cutoff; no element credited from a multi-change comparison; all completed comparisons were analyzed; proposed tests name their arms, what is held fixed and a decision rule; 1 creative recommendations backed by retrieved evidence
- **Decision: pass** (deterministic): allocated 160 + unallocated 0 = budget 160; all funded scopes are the case's eligible scopes; scope caps and binding ad limits respected; every funded line has confirmed outcomes and meets eligible_fold8_return_rate <= 10%; all 1 accepted constraints quote the request or a current limit note; 1 case constraints respected; plan matches the reference ranking for cost_per_outcome
- Model-judged (semantic): not judged.

### case_597: PASS · quality 100 · completeness 100

- Steps: get_request → get_brief → get_scopes → get_ab_tests → query_performance×5 → set_constraints×3 → run_allocator → query_performance → plan submitted by model
- **Evidence: pass** (deterministic): brief for campaign_02 was retrieved; 7 evidence references; all cited ids exist in the data; all cited records belong to this case or its campaign's peer benchmarks; all dated citations are on or before 2026-12-16; no record after the cutoff was retrieved; all 1 eligible scopes reviewed; every funded line cites its own delivery records; deliveries named in the request were retrieved
- **Reasoning: pass** (deterministic): 2 decision metrics match an independent recomputation at the cutoff; every funded line has a decision metric; no element credited from a multi-change comparison; all completed comparisons were analyzed; all 7 cited ids were returned by the agent's tools; every reported number is a retrieved value or one calculation step from two of them; rationale addresses the secondary limit
- **Decision: pass** (deterministic): allocated 62 + unallocated 63 = budget 125; all funded scopes are the case's eligible scopes; scope caps and binding ad limits respected; every funded line has confirmed outcomes and meets late_gift_fulfillment_rate <= 6%; 1 request-text constraints respected: stated_amount; plan matches the reference ranking for max_confirmed_outcomes
- Model-judged (semantic): not judged.

### case_598: PASS · quality 80 · completeness 80

- Steps: get_request → get_brief → get_scopes → get_ab_tests → query_performance×2 → set_constraints×2 → run_allocator → query_performance×2 → estimate_test_cost → query_performance×2 → plan submitted by model after one verifier retry
- **Evidence: pass** (deterministic): brief for campaign_07 was retrieved; 9 evidence references; all cited ids exist in the data; all cited records belong to this case or its campaign's peer benchmarks; all dated citations are on or before 2026-05-13; no record after the cutoff was retrieved; all 2 eligible scopes reviewed; every funded line cites its own delivery records; deliveries named in the request were retrieved
- **Reasoning: pass** (deterministic): 3 decision metrics match an independent recomputation at the cutoff; every funded line has a decision metric; no element credited from a multi-change comparison; all completed comparisons were analyzed; proposed test cost and timing check out against the request; proposed tests name their arms, what is held fixed and a decision rule; all 9 cited ids were returned by the agent's tools; every report
- **Decision: pass** (deterministic): allocated 60 + unallocated 147 = budget 207; all funded scopes are the case's eligible scopes; scope caps and binding ad limits respected; every funded line has confirmed outcomes and meets eligible_case_return_rate <= 10%; all 2 accepted constraints quote the request or a current limit note; 2 case constraints respected; plan departs from the unconstrained reference because of c1:reference_delive
- Quality deductions: -20 missing creative recommendation: a creative edit is what the requested test changes
- Model-judged (semantic): not judged.

### case_599: PASS · quality 100 · completeness 100

- Steps: get_request → get_brief → get_scopes → get_ab_tests → query_performance → inspect_creative×3 → set_constraints → run_allocator → query_performance → plan submitted by model
- **Evidence: pass** (deterministic): brief for campaign_13 was retrieved; 8 evidence references; all cited ids exist in the data; all cited records belong to this case or its campaign's peer benchmarks; all dated citations are on or before 2026-04-09; no record after the cutoff was retrieved; all 1 eligible scopes reviewed; every funded line cites its own delivery records; deliveries named in the request were retrieved
- **Reasoning: pass** (deterministic): 2 decision metrics match an independent recomputation at the cutoff; every funded line has a decision metric; no element credited from a multi-change comparison; all completed comparisons were analyzed; 1 creative recommendations backed by retrieved evidence; all 9 cited ids were returned by the agent's tools; every reported number is a retrieved value or one calculation step from two of them; rat
- **Decision: pass** (deterministic): allocated 135 + unallocated 0 = budget 135; all funded scopes are the case's eligible scopes; scope caps and binding ad limits respected; every funded line has confirmed outcomes and meets two_channel_publication_failure_rate <= 12%; all 1 accepted constraints quote the request or a current limit note; 1 case constraints respected; plan matches the reference ranking for cost_per_outcome
- Model-judged (semantic): not judged.

### case_600: PASS · quality 100 · completeness 100

- Steps: get_request → get_brief → get_scopes → get_ab_tests → query_performance×2 → set_constraints → run_allocator → query_performance×2 → plan submitted by model
- **Evidence: pass** (deterministic): brief for campaign_14 was retrieved; 10 evidence references; all cited ids exist in the data; all cited records belong to this case or its campaign's peer benchmarks; all dated citations are on or before 2026-09-15; no record after the cutoff was retrieved; all 2 eligible scopes reviewed; every funded line cites its own delivery records; deliveries named in the request were retrieved
- **Reasoning: pass** (deterministic): 3 decision metrics match an independent recomputation at the cutoff; every funded line has a decision metric; no element credited from a multi-change comparison; all completed comparisons were analyzed; proposed tests name their arms, what is held fixed and a decision rule; 1 creative recommendations backed by retrieved evidence; all 11 cited ids were returned by the agent's tools; every reported 
- **Decision: pass** (deterministic): allocated 130 + unallocated 10 = budget 140; all funded scopes are the case's eligible scopes; scope caps and binding ad limits respected; every funded line has confirmed outcomes and meets install_eligibility_rejection_rate <= 5%; 1 request-text constraints respected: stated_amount; plan matches the reference ranking for cost_per_outcome
- Model-judged (semantic): not judged.

### case_601: PASS · quality 100 · completeness 100

- Steps: get_request → get_brief → get_scopes → get_ab_tests → query_performance×3 → inspect_creative → get_video_segments → inspect_creative×2 → set_constraints → run_allocator → query_performance → plan submitted by model
- **Evidence: pass** (deterministic): brief for campaign_03 was retrieved; 7 evidence references; all cited ids exist in the data; all cited records belong to this case or its campaign's peer benchmarks; all dated citations are on or before 2026-06-06; no record after the cutoff was retrieved; all 1 eligible scopes reviewed; every funded line cites its own delivery records; deliveries named in the request were retrieved
- **Reasoning: pass** (deterministic): 2 decision metrics match an independent recomputation at the cutoff; every funded line has a decision metric; no element credited from a multi-change comparison; all completed comparisons were analyzed; proposed tests name their arms, what is held fixed and a decision rule; 1 creative recommendations backed by retrieved evidence; all 8 cited ids were returned by the agent's tools; every reported n
- **Decision: pass** (deterministic): allocated 130 + unallocated 0 = budget 130; all funded scopes are the case's eligible scopes; scope caps and binding ad limits respected; every funded line has confirmed outcomes and meets seven_day_uninstall_rate <= 10%; all 1 accepted constraints quote the request or a current limit note; 1 case constraints respected; plan matches the reference ranking for cost_per_outcome
- Model-judged (semantic): not judged.

### case_602: PASS · quality 100 · completeness 100

- Steps: get_request → get_brief → get_scopes → get_ab_tests → query_performance×3 → set_constraints → run_allocator → query_performance×2 → plan submitted by model after one verifier retry
- **Evidence: pass** (deterministic): brief for campaign_28 was retrieved; 7 evidence references; all cited ids exist in the data; all cited records belong to this case or its campaign's peer benchmarks; all dated citations are on or before 2026-08-28; no record after the cutoff was retrieved; all 1 eligible scopes reviewed; every funded line cites its own delivery records; deliveries named in the request were retrieved
- **Reasoning: pass** (deterministic): 2 decision metrics match an independent recomputation at the cutoff; every funded line has a decision metric; no element credited from a multi-change comparison; all completed comparisons were analyzed; all 7 cited ids were returned by the agent's tools; every reported number is a retrieved value or one calculation step from two of them; rationale addresses the secondary limit
- **Decision: pass** (deterministic): allocated 120 + unallocated 0 = budget 120; all funded scopes are the case's eligible scopes; scope caps and binding ad limits respected; every funded line has confirmed outcomes and meets first_sandbox_publish_failure_rate <= 10%; plan matches the reference ranking for cost_per_outcome
- Model-judged (semantic): not judged.

### case_603: PASS · quality 100 · completeness 100

- Steps: get_request → get_brief → get_scopes → get_ab_tests → query_performance → run_allocator → query_performance → plan submitted by model
- **Evidence: pass** (deterministic): brief for campaign_15 was retrieved; 7 evidence references; all cited ids exist in the data; all cited records belong to this case or its campaign's peer benchmarks; all dated citations are on or before 2026-12-19; no record after the cutoff was retrieved; all 1 eligible scopes reviewed; every funded line cites its own delivery records; deliveries named in the request were retrieved
- **Reasoning: pass** (deterministic): 2 decision metrics match an independent recomputation at the cutoff; every funded line has a decision metric; no element credited from a multi-change comparison; all completed comparisons were analyzed; all 7 cited ids were returned by the agent's tools; every reported number is a retrieved value or one calculation step from two of them; rationale addresses the secondary limit
- **Decision: pass** (deterministic): allocated 145 + unallocated 0 = budget 145; all funded scopes are the case's eligible scopes; scope caps and binding ad limits respected; every funded line has confirmed outcomes and meets stock_related_cancellation_rate <= 8%; plan matches the reference ranking for cost_per_outcome
- Model-judged (semantic): not judged.

### case_604: PASS · quality 100 · completeness 100

- Steps: get_request → get_brief → get_scopes → get_ab_tests → query_performance×6 → set_constraints → run_allocator → query_performance×2 → plan submitted by model
- **Evidence: pass** (deterministic): brief for campaign_16 was retrieved; 10 evidence references; all cited ids exist in the data; all cited records belong to this case or its campaign's peer benchmarks; all dated citations are on or before 2026-05-21; no record after the cutoff was retrieved; all 2 eligible scopes reviewed; every funded line cites its own delivery records; deliveries named in the request were retrieved
- **Reasoning: pass** (deterministic): 2 decision metrics match an independent recomputation at the cutoff; every funded line has a decision metric; no element credited from a multi-change comparison; all completed comparisons were analyzed; all 10 cited ids were returned by the agent's tools; every reported number is a retrieved value or one calculation step from two of them; rationale addresses the secondary limit
- **Decision: pass** (deterministic): allocated 150 + unallocated 0 = budget 150; all funded scopes are the case's eligible scopes; scope caps and binding ad limits respected; every funded line has confirmed outcomes and meets invalid_campaign_code_rate <= 10%; 1 request-text constraints respected: stated_amount; plan matches the reference ranking for cost_per_outcome
- Model-judged (semantic): not judged.

### case_605: PASS · quality 100 · completeness 100

- Steps: get_request → get_brief → get_scopes → get_ab_tests → query_performance×2 → inspect_creative×2 → set_constraints → query_performance×2 → run_allocator → query_performance×2 → plan submitted by model
- **Evidence: pass** (deterministic): brief for campaign_15 was retrieved; 7 evidence references; all cited ids exist in the data; all cited records belong to this case or its campaign's peer benchmarks; all dated citations are on or before 2026-12-17; no record after the cutoff was retrieved; all 2 eligible scopes reviewed; every funded line cites its own delivery records; deliveries named in the request were retrieved
- **Reasoning: pass** (deterministic): 3 decision metrics match an independent recomputation at the cutoff; every funded line has a decision metric; no element credited from a multi-change comparison; all completed comparisons were analyzed; 1 creative recommendations backed by retrieved evidence; all 8 cited ids were returned by the agent's tools; every reported number is a retrieved value or one calculation step from two of them; rat
- **Decision: pass** (deterministic): allocated 107 + unallocated 38 = budget 145; all funded scopes are the case's eligible scopes; scope caps and binding ad limits respected; every funded line has confirmed outcomes and meets stock_related_cancellation_rate <= 8%; all 2 accepted constraints quote the request or a current limit note; 2 case constraints respected; plan matches the reference ranking for cost_per_outcome
- Model-judged (semantic): not judged.

### case_606: PASS · quality 100 · completeness 100

- Steps: get_request → get_brief → get_scopes → get_ab_tests → query_performance×4 → set_constraints → run_allocator → query_performance → plan submitted by model
- **Evidence: pass** (deterministic): brief for campaign_11 was retrieved; 11 evidence references; all cited ids exist in the data; all cited records belong to this case or its campaign's peer benchmarks; all dated citations are on or before 2026-12-20; no record after the cutoff was retrieved; all 1 eligible scopes reviewed; every funded line cites its own delivery records; deliveries named in the request were retrieved
- **Reasoning: pass** (deterministic): 2 decision metrics match an independent recomputation at the cutoff; every funded line has a decision metric; no element credited from a multi-change comparison; all completed comparisons were analyzed; all 11 cited ids were returned by the agent's tools; every reported number is a retrieved value or one calculation step from two of them; rationale addresses the secondary limit
- **Decision: pass** (deterministic): allocated 125 + unallocated 0 = budget 125; all funded scopes are the case's eligible scopes; scope caps and binding ad limits respected; every funded line has confirmed outcomes and meets late_gift_delivery_rate <= 8%; all 1 accepted constraints quote the request or a current limit note; 1 case constraints respected; plan matches the reference ranking for net_value
- Model-judged (semantic): not judged.

### case_607: PASS · quality 100 · completeness 100

- Steps: get_request → get_brief → get_scopes → get_ab_tests → query_performance×4 → set_constraints → run_allocator → query_performance → plan submitted by model
- **Evidence: pass** (deterministic): brief for campaign_08 was retrieved; 8 evidence references; all cited ids exist in the data; all cited records belong to this case or its campaign's peer benchmarks; all dated citations are on or before 2026-11-08; no record after the cutoff was retrieved; all 1 eligible scopes reviewed; every funded line cites its own delivery records; deliveries named in the request were retrieved
- **Reasoning: pass** (deterministic): 2 decision metrics match an independent recomputation at the cutoff; every funded line has a decision metric; no element credited from a multi-change comparison; all completed comparisons were analyzed; all 8 cited ids were returned by the agent's tools; every reported number is a retrieved value or one calculation step from two of them; rationale addresses the secondary limit
- **Decision: pass** (deterministic): allocated 155 + unallocated 0 = budget 155; all funded scopes are the case's eligible scopes; scope caps and binding ad limits respected; every funded line has confirmed outcomes and meets invalid_estimate_rate <= 8%; all 1 accepted constraints quote the request or a current limit note; 1 case constraints respected; plan matches the reference ranking for cost_per_outcome
- Model-judged (semantic): not judged.

### case_608: PASS · quality 100 · completeness 100

- Steps: get_request → get_brief → get_scopes → get_ab_tests → query_performance×3 → run_allocator → query_performance×2 → plan submitted by model
- **Evidence: pass** (deterministic): brief for campaign_06 was retrieved; 6 evidence references; all cited ids exist in the data; all cited records belong to this case or its campaign's peer benchmarks; all dated citations are on or before 2026-03-14; no record after the cutoff was retrieved; all 2 eligible scopes reviewed; every funded line cites its own delivery records; deliveries named in the request were retrieved
- **Reasoning: pass** (deterministic): 4 decision metrics match an independent recomputation at the cutoff; every funded line has a decision metric; no element credited from a multi-change comparison; all completed comparisons were analyzed; all 6 cited ids were returned by the agent's tools; every reported number is a retrieved value or one calculation step from two of them; rationale addresses the secondary limit
- **Decision: pass** (deterministic): allocated 145 + unallocated 0 = budget 145; all funded scopes are the case's eligible scopes; scope caps and binding ad limits respected; every funded line has confirmed outcomes and meets number_transfer_failure_rate <= 10%; plan matches the reference ranking for cost_per_outcome
- Model-judged (semantic): not judged.

### case_609: PASS · quality 100 · completeness 100

- Steps: get_request → get_brief → get_scopes → get_ab_tests → query_performance → set_constraints → run_allocator → query_performance×2 → plan submitted by model
- **Evidence: pass** (deterministic): brief for campaign_30 was retrieved; 7 evidence references; all cited ids exist in the data; all cited records belong to this case or its campaign's peer benchmarks; all dated citations are on or before 2026-11-11; no record after the cutoff was retrieved; all 1 eligible scopes reviewed; every funded line cites its own delivery records; deliveries named in the request were retrieved
- **Reasoning: pass** (deterministic): 2 decision metrics match an independent recomputation at the cutoff; every funded line has a decision metric; no element credited from a multi-change comparison; all completed comparisons were analyzed; all 7 cited ids were returned by the agent's tools; every reported number is a retrieved value or one calculation step from two of them; rationale addresses the secondary limit
- **Decision: pass** (deterministic): allocated 65 + unallocated 65 = budget 130; all funded scopes are the case's eligible scopes; scope caps and binding ad limits respected; every funded line has confirmed outcomes and meets workflow_verification_failure_rate <= 12%; 1 request-text constraints respected: stated_amount; all 2 accepted constraints quote the request or a current limit note; 2 case constraints respected; plan matches th
- Model-judged (semantic): not judged.

### case_610: PASS · quality 100 · completeness 100

- Steps: get_request → get_brief → get_scopes → get_ab_tests → query_performance → inspect_creative×3 → get_video_segments×2 → query_performance×2 → set_constraints → run_allocator → query_performance → plan submitted by model
- **Evidence: pass** (deterministic): brief for campaign_26 was retrieved; 8 evidence references; all cited ids exist in the data; all cited records belong to this case or its campaign's peer benchmarks; all dated citations are on or before 2026-06-19; no record after the cutoff was retrieved; all 1 eligible scopes reviewed; every funded line cites its own delivery records; deliveries named in the request were retrieved
- **Reasoning: pass** (deterministic): 2 decision metrics match an independent recomputation at the cutoff; every funded line has a decision metric; no element credited from a multi-change comparison; all completed comparisons were analyzed; proposed tests name their arms, what is held fixed and a decision rule; 1 creative recommendations backed by retrieved evidence; all 9 cited ids were returned by the agent's tools; every reported n
- **Decision: pass** (deterministic): allocated 155 + unallocated 0 = budget 155; all funded scopes are the case's eligible scopes; scope caps and binding ad limits respected; every funded line has confirmed outcomes and meets coastal_collection_return_rate <= 8%; all 1 accepted constraints quote the request or a current limit note; 1 case constraints respected; plan matches the reference ranking for net_value
- Model-judged (semantic): not judged.

### case_611: PASS · quality 100 · completeness 100

- Steps: get_request → get_brief → get_scopes → get_ab_tests → query_performance×3 → set_constraints → run_allocator → query_performance×2 → plan submitted by model
- **Evidence: pass** (deterministic): brief for campaign_29 was retrieved; 12 evidence references; all cited ids exist in the data; all cited records belong to this case or its campaign's peer benchmarks; all dated citations are on or before 2026-10-09; no record after the cutoff was retrieved; all 2 eligible scopes reviewed; every funded line cites its own delivery records; deliveries named in the request were retrieved
- **Reasoning: pass** (deterministic): 4 decision metrics match an independent recomputation at the cutoff; every funded line has a decision metric; no element credited from a multi-change comparison; all completed comparisons were analyzed; all 12 cited ids were returned by the agent's tools; every reported number is a retrieved value or one calculation step from two of them; rationale addresses the secondary limit
- **Decision: pass** (deterministic): allocated 125 + unallocated 0 = budget 125; all funded scopes are the case's eligible scopes; scope caps and binding ad limits respected; every funded line has confirmed outcomes and meets first_exercise_test_failure_rate <= 12%; plan matches the reference ranking for cost_per_outcome
- Model-judged (semantic): not judged.

### case_612: PASS · quality 100 · completeness 100

- Steps: get_request → get_brief → get_scopes → get_ab_tests → query_performance×3 → inspect_creative×2 → get_video_segments×2 → set_constraints → run_allocator → query_performance×2 → plan submitted by model after one verifier retry
- **Evidence: pass** (deterministic): brief for campaign_06 was retrieved; 12 evidence references; all cited ids exist in the data; all cited records belong to this case or its campaign's peer benchmarks; all dated citations are on or before 2026-03-13; no record after the cutoff was retrieved; all 1 eligible scopes reviewed; every funded line cites its own delivery records; deliveries named in the request were retrieved
- **Reasoning: pass** (deterministic): 2 decision metrics match an independent recomputation at the cutoff; every funded line has a decision metric; 1 analyzed comparisons are the case's own and complete by the cutoff; no element credited from a multi-change comparison; all completed comparisons were analyzed; proposed tests name their arms, what is held fixed and a decision rule; 2 creative recommendations backed by retrieved evidence
- **Decision: pass** (deterministic): allocated 145 + unallocated 0 = budget 145; all funded scopes are the case's eligible scopes; scope caps and binding ad limits respected; every funded line has confirmed outcomes and meets number_transfer_failure_rate <= 10%; plan matches the reference ranking for cost_per_outcome
- Model-judged (semantic): not judged.

### case_613: PASS · quality 100 · completeness 100

- Steps: get_request → get_brief → get_scopes → get_ab_tests → query_performance×4 → inspect_creative×3 → set_constraints → run_allocator → query_performance → plan submitted by model
- **Evidence: pass** (deterministic): brief for campaign_24 was retrieved; 8 evidence references; all cited ids exist in the data; all cited records belong to this case or its campaign's peer benchmarks; all dated citations are on or before 2026-02-07; no record after the cutoff was retrieved; all 1 eligible scopes reviewed; every funded line cites its own delivery records; deliveries named in the request were retrieved
- **Reasoning: pass** (deterministic): 2 decision metrics match an independent recomputation at the cutoff; every funded line has a decision metric; 1 analyzed comparisons are the case's own and complete by the cutoff; no element credited from a multi-change comparison; all completed comparisons were analyzed; 1 creative recommendations backed by retrieved evidence; all 10 cited ids were returned by the agent's tools; every reported nu
- **Decision: pass** (deterministic): allocated 145 + unallocated 0 = budget 145; all funded scopes are the case's eligible scopes; scope caps and binding ad limits respected; every funded line has confirmed outcomes and meets post_publish_verification_failure_rate <= 10%; plan matches the reference ranking for cost_per_outcome
- Model-judged (semantic): not judged.

### case_614: PASS · quality 100 · completeness 100

- Steps: get_request → get_brief → get_scopes → get_ab_tests → query_performance×2 → inspect_creative×2 → set_constraints → run_allocator → query_performance → plan submitted by model
- **Evidence: pass** (deterministic): brief for campaign_04 was retrieved; 8 evidence references; all cited ids exist in the data; all cited records belong to this case or its campaign's peer benchmarks; all dated citations are on or before 2026-12-11; no record after the cutoff was retrieved; all 1 eligible scopes reviewed; every funded line cites its own delivery records; deliveries named in the request were retrieved
- **Reasoning: pass** (deterministic): 2 decision metrics match an independent recomputation at the cutoff; every funded line has a decision metric; no element credited from a multi-change comparison; all completed comparisons were analyzed; 1 creative recommendations backed by retrieved evidence; all 9 cited ids were returned by the agent's tools; every reported number is a retrieved value or one calculation step from two of them; rat
- **Decision: pass** (deterministic): allocated 116 + unallocated 19 = budget 135; all funded scopes are the case's eligible scopes; scope caps and binding ad limits respected; every funded line has confirmed outcomes and meets rejected_eligible_area_claim_rate <= 8%; all 1 accepted constraints quote the request or a current limit note; 1 case constraints respected; plan departs from the unconstrained reference because of c1:require_c
- Model-judged (semantic): not judged.

### case_617: PASS · quality 100 · completeness 100

- Steps: get_request → get_brief → get_scopes → get_ab_tests → query_performance×2 → set_constraints → run_allocator → query_performance×2 → plan submitted by model
- **Evidence: pass** (deterministic): brief for campaign_20 was retrieved; 6 evidence references; all cited ids exist in the data; all cited records belong to this case or its campaign's peer benchmarks; all dated citations are on or before 2026-09-24; no record after the cutoff was retrieved; all 2 eligible scopes reviewed; every funded line cites its own delivery records; deliveries named in the request were retrieved
- **Reasoning: pass** (deterministic): 2 decision metrics match an independent recomputation at the cutoff; every funded line has a decision metric; no element credited from a multi-change comparison; all completed comparisons were analyzed; all 6 cited ids were returned by the agent's tools; every reported number is a retrieved value or one calculation step from two of them; rationale addresses the secondary limit
- **Decision: pass** (deterministic): allocated 125 + unallocated 0 = budget 125; all funded scopes are the case's eligible scopes; scope caps and binding ad limits respected; every funded line has confirmed outcomes and meets eligible_air_monarch_iv_return_rate <= 10%; plan matches the reference ranking for cost_per_outcome
- Model-judged (semantic): not judged.

### case_618: PASS · quality 100 · completeness 100

- Steps: get_request → get_brief → get_scopes → get_ab_tests → query_performance×2 → inspect_creative×3 → set_constraints → run_allocator → query_performance×2 → plan submitted by model
- **Evidence: pass** (deterministic): brief for campaign_09 was retrieved; 12 evidence references; all cited ids exist in the data; all cited records belong to this case or its campaign's peer benchmarks; all dated citations are on or before 2026-03-24; no record after the cutoff was retrieved; all 2 eligible scopes reviewed; every funded line cites its own delivery records; deliveries named in the request were retrieved
- **Reasoning: pass** (deterministic): 3 decision metrics match an independent recomputation at the cutoff; every funded line has a decision metric; no element credited from a multi-change comparison; all completed comparisons were analyzed; proposed tests name their arms, what is held fixed and a decision rule; 1 creative recommendations backed by retrieved evidence; all 13 cited ids were returned by the agent's tools; every reported 
- **Decision: pass** (deterministic): allocated 160 + unallocated 0 = budget 160; all funded scopes are the case's eligible scopes; scope caps and binding ad limits respected; every funded line has confirmed outcomes and meets eligible_fold8_return_rate <= 10%; 1 request-text constraints respected: stated_amount; plan matches the reference ranking for cost_per_outcome
- Model-judged (semantic): not judged.

### case_619: PASS · quality 100 · completeness 100

- Steps: get_request → get_brief → get_scopes → get_ab_tests → query_performance → inspect_creative×2 → set_constraints → run_allocator → query_performance → plan submitted by model
- **Evidence: pass** (deterministic): brief for campaign_18 was retrieved; 7 evidence references; all cited ids exist in the data; all cited records belong to this case or its campaign's peer benchmarks; all dated citations are on or before 2026-07-01; no record after the cutoff was retrieved; all 1 eligible scopes reviewed; every funded line cites its own delivery records; deliveries named in the request were retrieved
- **Reasoning: pass** (deterministic): 2 decision metrics match an independent recomputation at the cutoff; every funded line has a decision metric; no element credited from a multi-change comparison; all completed comparisons were analyzed; all 7 cited ids were returned by the agent's tools; every reported number is a retrieved value or one calculation step from two of them; rationale addresses the secondary limit
- **Decision: pass** (deterministic): allocated 80 + unallocated 80 = budget 160; all funded scopes are the case's eligible scopes; scope caps and binding ad limits respected; every funded line has confirmed outcomes and meets substitution_rate <= 10%; 1 request-text constraints respected: stated_amount; all 2 accepted constraints quote the request or a current limit note; 2 case constraints respected; plan matches the reference ranki
- Model-judged (semantic): not judged.

### case_620: PASS · quality 100 · completeness 100

- Steps: get_request → get_brief → get_scopes → get_ab_tests → query_performance×2 → set_constraints → run_allocator → query_performance×2 → inspect_creative → query_performance×2 → plan submitted by model after one verifier retry
- **Evidence: pass** (deterministic): brief for campaign_14 was retrieved; 9 evidence references; all cited ids exist in the data; all cited records belong to this case or its campaign's peer benchmarks; all dated citations are on or before 2026-09-16; no record after the cutoff was retrieved; all 2 eligible scopes reviewed; every funded line cites its own delivery records; deliveries named in the request were retrieved
- **Reasoning: pass** (deterministic): 3 decision metrics match an independent recomputation at the cutoff; every funded line has a decision metric; no element credited from a multi-change comparison; all completed comparisons were analyzed; 1 creative recommendations backed by retrieved evidence; all 10 cited ids were returned by the agent's tools; every reported number is a retrieved value or one calculation step from two of them; ra
- **Decision: pass** (deterministic): allocated 105 + unallocated 35 = budget 140; all funded scopes are the case's eligible scopes; scope caps and binding ad limits respected; every funded line has confirmed outcomes and meets install_eligibility_rejection_rate <= 5%; plan matches the reference ranking for cost_per_outcome
- Model-judged (semantic): not judged.

### case_621: PASS · quality 100 · completeness 100

- Steps: get_request → get_brief → get_scopes → get_ab_tests → set_constraints → query_performance → run_allocator → query_performance → plan submitted by model
- **Evidence: pass** (deterministic): brief for campaign_19 was retrieved; 8 evidence references; all cited ids exist in the data; all cited records belong to this case or its campaign's peer benchmarks; all dated citations are on or before 2026-11-17; no record after the cutoff was retrieved; all 1 eligible scopes reviewed; every funded line cites its own delivery records; deliveries named in the request were retrieved
- **Reasoning: pass** (deterministic): 2 decision metrics match an independent recomputation at the cutoff; every funded line has a decision metric; no element credited from a multi-change comparison; all completed comparisons were analyzed; all 8 cited ids were returned by the agent's tools; every reported number is a retrieved value or one calculation step from two of them; rationale addresses the secondary limit
- **Decision: pass** (deterministic): allocated 120 + unallocated 0 = budget 120; all funded scopes are the case's eligible scopes; scope caps and binding ad limits respected; every funded line has confirmed outcomes and meets first_order_delivery_failure_rate <= 10%; 1 request-text constraints respected: stated_amount; all 1 accepted constraints quote the request or a current limit note; 1 case constraints respected; plan matches the
- Model-judged (semantic): not judged.

### case_622: PASS · quality 100 · completeness 100

- Steps: get_request → get_brief → get_scopes → get_ab_tests → query_performance×2 → set_constraints → run_allocator → query_performance×2 → plan submitted by model
- **Evidence: pass** (deterministic): brief for campaign_21 was retrieved; 9 evidence references; all cited ids exist in the data; all cited records belong to this case or its campaign's peer benchmarks; all dated citations are on or before 2026-10-15; no record after the cutoff was retrieved; all 2 eligible scopes reviewed; every funded line cites its own delivery records; deliveries named in the request were retrieved
- **Reasoning: pass** (deterministic): 2 decision metrics match an independent recomputation at the cutoff; every funded line has a decision metric; no element credited from a multi-change comparison; all completed comparisons were analyzed; all 9 cited ids were returned by the agent's tools; every reported number is a retrieved value or one calculation step from two of them; rationale addresses the secondary limit
- **Decision: pass** (deterministic): allocated 130 + unallocated 0 = budget 130; all funded scopes are the case's eligible scopes; scope caps and binding ad limits respected; every funded line has confirmed outcomes and meets seven_day_uninstall_rate <= 10%; plan matches the reference ranking for cost_per_outcome
- Model-judged (semantic): not judged.

### case_624: PASS · quality 100 · completeness 100

- Steps: get_request → get_brief → get_scopes → get_ab_tests → query_performance×9 → run_allocator → query_performance → plan submitted by model
- **Evidence: pass** (deterministic): brief for campaign_25 was retrieved; 11 evidence references; all cited ids exist in the data; all cited records belong to this case or its campaign's peer benchmarks; all dated citations are on or before 2026-07-17; no record after the cutoff was retrieved; all 1 eligible scopes reviewed; every funded line cites its own delivery records; deliveries named in the request were retrieved
- **Reasoning: pass** (deterministic): 2 decision metrics match an independent recomputation at the cutoff; every funded line has a decision metric; no element credited from a multi-change comparison; all completed comparisons were analyzed; all 11 cited ids were returned by the agent's tools; every reported number is a retrieved value or one calculation step from two of them; rationale addresses the secondary limit
- **Decision: pass** (deterministic): allocated 150 + unallocated 0 = budget 150; all funded scopes are the case's eligible scopes; scope caps and binding ad limits respected; every funded line has confirmed outcomes and meets eligible_soundgear_clips_return_rate <= 10%; plan matches the reference ranking for cost_per_outcome
- Model-judged (semantic): not judged.

### case_625: PASS · quality 100 · completeness 100

- Steps: get_request → get_brief → get_scopes → get_ab_tests → query_performance → inspect_creative×2 → set_constraints×2 → run_allocator → query_performance → plan submitted by model
- **Evidence: pass** (deterministic): brief for campaign_17 was retrieved; 7 evidence references; all cited ids exist in the data; all cited records belong to this case or its campaign's peer benchmarks; all dated citations are on or before 2026-04-24; no record after the cutoff was retrieved; all 1 eligible scopes reviewed; every funded line cites its own delivery records; deliveries named in the request were retrieved
- **Reasoning: pass** (deterministic): 2 decision metrics match an independent recomputation at the cutoff; every funded line has a decision metric; no element credited from a multi-change comparison; all completed comparisons were analyzed; 1 creative recommendations backed by retrieved evidence; all 8 cited ids were returned by the agent's tools; every reported number is a retrieved value or one calculation step from two of them; rat
- **Decision: pass** (deterministic): allocated 128 + unallocated 27 = budget 155; all funded scopes are the case's eligible scopes; scope caps and binding ad limits respected; every funded line has confirmed outcomes and meets dealer_no_show_rate <= 18%; all 1 accepted constraints quote the request or a current limit note; 1 case constraints respected; plan departs from the unconstrained reference because of c1:ad_cap, excluded ['ad_
- Model-judged (semantic): not judged.

### case_626: PASS · quality 100 · completeness 100

- Steps: get_request → get_brief → get_scopes → get_ab_tests → query_performance → set_constraints → run_allocator → query_performance → plan submitted by model
- **Evidence: pass** (deterministic): brief for campaign_18 was retrieved; 9 evidence references; all cited ids exist in the data; all cited records belong to this case or its campaign's peer benchmarks; all dated citations are on or before 2026-07-03; no record after the cutoff was retrieved; all 1 eligible scopes reviewed; every funded line cites its own delivery records; deliveries named in the request were retrieved
- **Reasoning: pass** (deterministic): 2 decision metrics match an independent recomputation at the cutoff; every funded line has a decision metric; no element credited from a multi-change comparison; all completed comparisons were analyzed; all 9 cited ids were returned by the agent's tools; every reported number is a retrieved value or one calculation step from two of them; rationale addresses the secondary limit
- **Decision: pass** (deterministic): allocated 160 + unallocated 0 = budget 160; all funded scopes are the case's eligible scopes; scope caps and binding ad limits respected; every funded line has confirmed outcomes and meets substitution_rate <= 10%; 1 request-text constraints respected: at_most_one; all 1 accepted constraints quote the request or a current limit note; 1 case constraints respected; plan matches the reference ranking
- Model-judged (semantic): not judged.

### case_627: PASS · quality 100 · completeness 100

- Steps: get_request → get_brief → get_scopes → get_ab_tests → query_performance×3 → inspect_creative×2 → get_video_segments×2 → set_constraints×2 → run_allocator → query_performance → plan submitted by model
- **Evidence: pass** (deterministic): brief for campaign_30 was retrieved; 16 evidence references; all cited ids exist in the data; all cited records belong to this case or its campaign's peer benchmarks; all dated citations are on or before 2026-11-13; no record after the cutoff was retrieved; all 1 eligible scopes reviewed; every funded line cites its own delivery records; deliveries named in the request were retrieved
- **Reasoning: pass** (deterministic): 2 decision metrics match an independent recomputation at the cutoff; every funded line has a decision metric; 1 analyzed comparisons are the case's own and complete by the cutoff; no element credited from a multi-change comparison; all completed comparisons were analyzed; proposed tests name their arms, what is held fixed and a decision rule; 2 creative recommendations backed by retrieved evidence
- **Decision: pass** (deterministic): allocated 130 + unallocated 0 = budget 130; all funded scopes are the case's eligible scopes; scope caps and binding ad limits respected; every funded line has confirmed outcomes and meets workflow_verification_failure_rate <= 12%; plan matches the reference ranking for cost_per_outcome
- Model-judged (semantic): not judged.

### case_628: PASS · quality 100 · completeness 100

- Steps: get_request → get_brief → get_scopes → get_ab_tests → query_performance×2 → inspect_creative×3 → set_constraints → run_allocator → query_performance×2 → plan submitted by model
- **Evidence: pass** (deterministic): brief for campaign_18 was retrieved; 11 evidence references; all cited ids exist in the data; all cited records belong to this case or its campaign's peer benchmarks; all dated citations are on or before 2026-07-01; no record after the cutoff was retrieved; all 2 eligible scopes reviewed; every funded line cites its own delivery records; deliveries named in the request were retrieved
- **Reasoning: pass** (deterministic): 3 decision metrics match an independent recomputation at the cutoff; every funded line has a decision metric; no element credited from a multi-change comparison; all completed comparisons were analyzed; proposed tests name their arms, what is held fixed and a decision rule; 1 creative recommendations backed by retrieved evidence; all 12 cited ids were returned by the agent's tools; every reported 
- **Decision: pass** (deterministic): allocated 150 + unallocated 10 = budget 160; all funded scopes are the case's eligible scopes; scope caps and binding ad limits respected; every funded line has confirmed outcomes and meets substitution_rate <= 10%; 1 request-text constraints respected: stated_amount; plan matches the reference ranking for cost_per_outcome
- Model-judged (semantic): not judged.

### case_629: PASS · quality 100 · completeness 100

- Steps: get_request → get_brief → get_scopes → get_ab_tests → query_performance×2 → inspect_creative×2 → set_constraints×2 → run_allocator → query_performance×2 → plan submitted by model
- **Evidence: pass** (deterministic): brief for campaign_17 was retrieved; 8 evidence references; all cited ids exist in the data; all cited records belong to this case or its campaign's peer benchmarks; all dated citations are on or before 2026-04-23; no record after the cutoff was retrieved; all 2 eligible scopes reviewed; every funded line cites its own delivery records; deliveries named in the request were retrieved
- **Reasoning: pass** (deterministic): 2 decision metrics match an independent recomputation at the cutoff; every funded line has a decision metric; no element credited from a multi-change comparison; all completed comparisons were analyzed; all 8 cited ids were returned by the agent's tools; every reported number is a retrieved value or one calculation step from two of them; rationale addresses the secondary limit
- **Decision: pass** (deterministic): allocated 77 + unallocated 78 = budget 155; all funded scopes are the case's eligible scopes; scope caps and binding ad limits respected; every funded line has confirmed outcomes and meets dealer_no_show_rate <= 18%; all 2 accepted constraints quote the request or a current limit note; 2 case constraints respected; plan matches the reference ranking for cost_per_outcome
- Model-judged (semantic): not judged.

### case_631: PASS · quality 100 · completeness 100

- Steps: get_request → get_brief → get_scopes → get_ab_tests → query_performance×2 → inspect_creative×3 → set_constraints → run_allocator → query_performance×2 → plan submitted by model
- **Evidence: pass** (deterministic): brief for campaign_21 was retrieved; 11 evidence references; all cited ids exist in the data; all cited records belong to this case or its campaign's peer benchmarks; all dated citations are on or before 2026-10-14; no record after the cutoff was retrieved; all 2 eligible scopes reviewed; every funded line cites its own delivery records; deliveries named in the request were retrieved
- **Reasoning: pass** (deterministic): 3 decision metrics match an independent recomputation at the cutoff; every funded line has a decision metric; no element credited from a multi-change comparison; all completed comparisons were analyzed; proposed tests name their arms, what is held fixed and a decision rule; 1 creative recommendations backed by retrieved evidence; all 12 cited ids were returned by the agent's tools; every reported 
- **Decision: pass** (deterministic): allocated 130 + unallocated 0 = budget 130; all funded scopes are the case's eligible scopes; scope caps and binding ad limits respected; every funded line has confirmed outcomes and meets seven_day_uninstall_rate <= 10%; 1 request-text constraints respected: stated_amount; all 2 accepted constraints quote the request or a current limit note; 2 case constraints respected; plan matches the referenc
- Model-judged (semantic): not judged.

### case_632: PASS · quality 100 · completeness 100

- Steps: get_request → get_brief → get_scopes → get_ab_tests → query_performance×4 → inspect_creative×2 → set_constraints → run_allocator → query_performance → plan submitted by model
- **Evidence: pass** (deterministic): brief for campaign_17 was retrieved; 11 evidence references; all cited ids exist in the data; all cited records belong to this case or its campaign's peer benchmarks; all dated citations are on or before 2026-04-25; no record after the cutoff was retrieved; all 1 eligible scopes reviewed; every funded line cites its own delivery records; deliveries named in the request were retrieved
- **Reasoning: pass** (deterministic): 2 decision metrics match an independent recomputation at the cutoff; every funded line has a decision metric; 1 analyzed comparisons are the case's own and complete by the cutoff; no element credited from a multi-change comparison; all completed comparisons were analyzed; 1 creative recommendations backed by retrieved evidence; all 13 cited ids were returned by the agent's tools; every reported nu
- **Decision: pass** (deterministic): allocated 155 + unallocated 0 = budget 155; all funded scopes are the case's eligible scopes; scope caps and binding ad limits respected; every funded line has confirmed outcomes and meets dealer_no_show_rate <= 18%; plan matches the reference ranking for cost_per_outcome
- Model-judged (semantic): not judged.

### case_634: PASS · quality 100 · completeness 100

- Steps: get_request → get_brief → get_scopes → get_ab_tests → query_performance → set_constraints → run_allocator → query_performance → plan submitted by model
- **Evidence: pass** (deterministic): brief for campaign_08 was retrieved; 8 evidence references; all cited ids exist in the data; all cited records belong to this case or its campaign's peer benchmarks; all dated citations are on or before 2026-11-04; no record after the cutoff was retrieved; all 1 eligible scopes reviewed; every funded line cites its own delivery records; deliveries named in the request were retrieved
- **Reasoning: pass** (deterministic): 2 decision metrics match an independent recomputation at the cutoff; every funded line has a decision metric; no element credited from a multi-change comparison; all completed comparisons were analyzed; all 8 cited ids were returned by the agent's tools; every reported number is a retrieved value or one calculation step from two of them; rationale addresses the secondary limit
- **Decision: pass** (deterministic): allocated 155 + unallocated 0 = budget 155; all funded scopes are the case's eligible scopes; scope caps and binding ad limits respected; every funded line has confirmed outcomes and meets invalid_estimate_rate <= 8%; 1 request-text constraints respected: stated_amount; all 2 accepted constraints quote the request or a current limit note; 2 case constraints respected; plan matches the reference ra
- Model-judged (semantic): not judged.

### case_635: PASS · quality 100 · completeness 100

- Steps: get_request → get_brief → get_scopes → get_ab_tests → query_performance → set_constraints → run_allocator → query_performance → plan submitted by model
- **Evidence: pass** (deterministic): brief for campaign_30 was retrieved; 5 evidence references; all cited ids exist in the data; all cited records belong to this case or its campaign's peer benchmarks; all dated citations are on or before 2026-11-11; no record after the cutoff was retrieved; all 1 eligible scopes reviewed; every funded line cites its own delivery records; deliveries named in the request were retrieved
- **Reasoning: pass** (deterministic): 2 decision metrics match an independent recomputation at the cutoff; every funded line has a decision metric; no element credited from a multi-change comparison; all completed comparisons were analyzed; all 5 cited ids were returned by the agent's tools; every reported number is a retrieved value or one calculation step from two of them; rationale addresses the secondary limit
- **Decision: pass** (deterministic): allocated 130 + unallocated 0 = budget 130; all funded scopes are the case's eligible scopes; scope caps and binding ad limits respected; every funded line has confirmed outcomes and meets workflow_verification_failure_rate <= 12%; 1 request-text constraints respected: stated_amount; all 1 accepted constraints quote the request or a current limit note; 1 case constraints respected; plan matches th
- Model-judged (semantic): not judged.

### case_638: PASS · quality 100 · completeness 100

- Steps: get_request → get_brief → get_scopes → get_ab_tests → query_performance → inspect_creative×2 → query_performance×3 → set_constraints×2 → run_allocator → query_performance → plan submitted by model
- **Evidence: pass** (deterministic): brief for campaign_16 was retrieved; 10 evidence references; all cited ids exist in the data; all cited records belong to this case or its campaign's peer benchmarks; all dated citations are on or before 2026-05-22; no record after the cutoff was retrieved; all 1 eligible scopes reviewed; every funded line cites its own delivery records; deliveries named in the request were retrieved
- **Reasoning: pass** (deterministic): 2 decision metrics match an independent recomputation at the cutoff; every funded line has a decision metric; 1 analyzed comparisons are the case's own and complete by the cutoff; no element credited from a multi-change comparison; all completed comparisons were analyzed; 1 creative recommendations backed by retrieved evidence; all 12 cited ids were returned by the agent's tools; every reported nu
- **Decision: pass** (deterministic): allocated 150 + unallocated 0 = budget 150; all funded scopes are the case's eligible scopes; scope caps and binding ad limits respected; every funded line has confirmed outcomes and meets invalid_campaign_code_rate <= 10%; all 2 accepted constraints quote the request or a current limit note; 2 case constraints respected; plan matches the reference ranking for cost_per_outcome
- Model-judged (semantic): not judged.

### case_639: PASS · quality 100 · completeness 100

- Steps: get_request → get_brief → get_scopes → get_ab_tests → query_performance×4 → inspect_creative×2 → set_constraints×2 → run_allocator → query_performance → plan submitted by model
- **Evidence: pass** (deterministic): brief for campaign_16 was retrieved; 10 evidence references; all cited ids exist in the data; all cited records belong to this case or its campaign's peer benchmarks; all dated citations are on or before 2026-05-22; no record after the cutoff was retrieved; all 1 eligible scopes reviewed; every funded line cites its own delivery records; deliveries named in the request were retrieved
- **Reasoning: pass** (deterministic): 2 decision metrics match an independent recomputation at the cutoff; every funded line has a decision metric; 1 analyzed comparisons are the case's own and complete by the cutoff; no element credited from a multi-change comparison; all completed comparisons were analyzed; 1 creative recommendations backed by retrieved evidence; all 12 cited ids were returned by the agent's tools; every reported nu
- **Decision: pass** (deterministic): allocated 150 + unallocated 0 = budget 150; all funded scopes are the case's eligible scopes; scope caps and binding ad limits respected; every funded line has confirmed outcomes and meets invalid_campaign_code_rate <= 10%; all 2 accepted constraints quote the request or a current limit note; 2 case constraints respected; plan matches the reference ranking for cost_per_outcome
- Model-judged (semantic): not judged.

### case_640: PASS · quality 100 · completeness 100

- Steps: get_request → get_brief → get_scopes → get_ab_tests → query_performance → inspect_creative×2 → set_constraints → run_allocator → query_performance → plan submitted by model
- **Evidence: pass** (deterministic): brief for campaign_19 was retrieved; 7 evidence references; all cited ids exist in the data; all cited records belong to this case or its campaign's peer benchmarks; all dated citations are on or before 2026-11-20; no record after the cutoff was retrieved; all 1 eligible scopes reviewed; every funded line cites its own delivery records; deliveries named in the request were retrieved
- **Reasoning: pass** (deterministic): 2 decision metrics match an independent recomputation at the cutoff; every funded line has a decision metric; 1 analyzed comparisons are the case's own and complete by the cutoff; no element credited from a multi-change comparison; all completed comparisons were analyzed; 1 creative recommendations backed by retrieved evidence; all 9 cited ids were returned by the agent's tools; every reported num
- **Decision: pass** (deterministic): allocated 120 + unallocated 0 = budget 120; all funded scopes are the case's eligible scopes; scope caps and binding ad limits respected; every funded line has confirmed outcomes and meets first_order_delivery_failure_rate <= 10%; plan matches the reference ranking for cost_per_outcome
- Model-judged (semantic): not judged.

### case_641: PASS · quality 100 · completeness 100

- Steps: get_request → get_brief → get_scopes → get_ab_tests → query_performance×3 → set_constraints → run_allocator → query_performance → plan submitted by model
- **Evidence: pass** (deterministic): brief for campaign_19 was retrieved; 8 evidence references; all cited ids exist in the data; all cited records belong to this case or its campaign's peer benchmarks; all dated citations are on or before 2026-11-20; no record after the cutoff was retrieved; all 1 eligible scopes reviewed; every funded line cites its own delivery records; deliveries named in the request were retrieved
- **Reasoning: pass** (deterministic): 2 decision metrics match an independent recomputation at the cutoff; every funded line has a decision metric; 1 analyzed comparisons are the case's own and complete by the cutoff; no element credited from a multi-change comparison; all completed comparisons were analyzed; all 9 cited ids were returned by the agent's tools; every reported number is a retrieved value or one calculation step from two
- **Decision: pass** (deterministic): allocated 120 + unallocated 0 = budget 120; all funded scopes are the case's eligible scopes; scope caps and binding ad limits respected; every funded line has confirmed outcomes and meets first_order_delivery_failure_rate <= 10%; plan matches the reference ranking for cost_per_outcome
- Model-judged (semantic): not judged.

### case_642: PASS · quality 100 · completeness 100

- Steps: get_request → get_brief → get_scopes → get_ab_tests → query_performance×2 → set_constraints → run_allocator → query_performance → plan submitted by model
- **Evidence: pass** (deterministic): brief for campaign_23 was retrieved; 6 evidence references; all cited ids exist in the data; all cited records belong to this case or its campaign's peer benchmarks; all dated citations are on or before 2026-10-24; no record after the cutoff was retrieved; all 1 eligible scopes reviewed; every funded line cites its own delivery records; deliveries named in the request were retrieved
- **Reasoning: pass** (deterministic): 2 decision metrics match an independent recomputation at the cutoff; every funded line has a decision metric; 1 analyzed comparisons are the case's own and complete by the cutoff; no element credited from a multi-change comparison; all completed comparisons were analyzed; 1 creative recommendations backed by retrieved evidence; all 8 cited ids were returned by the agent's tools; every reported num
- **Decision: pass** (deterministic): allocated 140 + unallocated 0 = budget 140; all funded scopes are the case's eligible scopes; scope caps and binding ad limits respected; every funded line has confirmed outcomes and meets live_mode_misrouting_rate <= 2%; plan matches the reference ranking for cost_per_outcome
- Model-judged (semantic): not judged.

### case_643: PASS · quality 100 · completeness 100

- Steps: get_request → get_brief → get_scopes → get_ab_tests → query_performance×3 → set_constraints → run_allocator → query_performance → plan submitted by model
- **Evidence: pass** (deterministic): brief for campaign_23 was retrieved; 8 evidence references; all cited ids exist in the data; all cited records belong to this case or its campaign's peer benchmarks; all dated citations are on or before 2026-10-24; no record after the cutoff was retrieved; all 1 eligible scopes reviewed; every funded line cites its own delivery records; deliveries named in the request were retrieved
- **Reasoning: pass** (deterministic): 2 decision metrics match an independent recomputation at the cutoff; every funded line has a decision metric; 1 analyzed comparisons are the case's own and complete by the cutoff; no element credited from a multi-change comparison; all completed comparisons were analyzed; all 9 cited ids were returned by the agent's tools; every reported number is a retrieved value or one calculation step from two
- **Decision: pass** (deterministic): allocated 140 + unallocated 0 = budget 140; all funded scopes are the case's eligible scopes; scope caps and binding ad limits respected; every funded line has confirmed outcomes and meets live_mode_misrouting_rate <= 2%; plan matches the reference ranking for cost_per_outcome
- Model-judged (semantic): not judged.


# Orchestrator architecture plan, revision 2 (approved with amendments; no code written yet)

Target: one tool-calling orchestrator per case (OpenAI tool calling), deterministic tools underneath,
deterministic verifier after. No multi-agent. Everything already in `agent/` stays and is reused.
Unchanged from revision 1 and kept as written: allocation lock, case-bound tools, persistent cost meter,
model capability check before precompute.

## 1. File layout

```
code/
  main.py                      # CLI: --cases pilot|samples|ids|all, --model, --routing, --max-usd, --resume
  agent/
    (existing) config.py data.py rules.py metrics.py allocator.py comparisons.py analysis.py
    ledger.py                  # EvidenceLedger: ids, primitive numbers, derived numbers with formula + inputs
    constraints.py             # typed case constraints: validation (quote check), allocator hooks, verifier checks
    tools.py                   # 11 tool functions + JSON schemas + descriptions + dispatch()
    prompts.py                 # system prompt, final-answer JSON schema, retry template
    history.py                 # compaction of earlier tool results in the message history
    llm.py                     # OpenAI wrapper: retries, timeouts, cost meter (incl. retries and failed calls), hard USD stop
    orchestrator.py            # tool loop per case (iteration cap, token cap, graceful failure)
    verifier.py                # deterministic checks -> list[VerifierError]
    fallback.py                # deterministic plan + templated rationale, then verified like any row
    precompute.py              # one-off: vision descriptions + label classification -> cache + review file
    routing.py                 # model choice per case from deterministic features (filled in after step d)
  validate_samples.py          # + --via-tools: rows built through tools.py + verifier, no model
  DECISIONS.md
  tests/test_tools.py tests/test_constraints.py tests/test_verifier.py tests/test_orchestrator.py (stub LLM)
cache/  (repo root, outside dataset/, gitignored)
  creative_descriptions.json   # file -> description, frame timestamps, model, tokens
  label_classification.json    # unique string -> regex label, regex matched?, llm label, final label
  label_review.md              # every disagreement and every unmatched string, for manual review
runs/<timestamp>/              # per-case traces, run_log.jsonl (flags, abstains), usage.jsonl (every call), checkpoint
runs/spend_ledger.jsonl        # cumulative spend across every process and run; enforces the USD 13.50 stop
code/evaluation/main.py        # evaluator (separate from verifier) -> evaluation.md, usage_report.md, traces/
```

## 2. Tools (`agent/tools.py`)

Every tool: `fn(ctx: CaseContext, **args) -> dict`. Returns compact JSON, always with `source_ids`, and
records everything it returns in `ctx.ledger`. Tools are case-bound: any `case_id`, `campaign_id`,
`scope_id`, `ad_id`, `delivery_id` or `comparison_id` outside the case returns an error object (no
exception, logged). `as_of` comes from the case, never from arguments.

| Tool | Signature | Returns | Wraps |
|---|---|---|---|
| get_request | `get_request(case_id)` | request row, as_of, deadline, budget, objective, success event, unit value / incentive cost, secondary limit, booking mode, parsed test prices/dates/fees | data.Request, rules |
| get_brief | `get_brief(campaign_id)` | goal, qualifying outcome, primary metric, secondary limit. **Rejects any campaign_id that is not the case's campaign.** | Dataset.briefs |
| get_scopes | `get_scopes(case_id)` | per scope: market/audience/channel, eligible, cap, room; current ad limits with final label, label source (regex/llm) and limit_id | allocator, rules, label cache |
| query_performance | `query_performance(scope_id, ad_id=None)` | spend, outcomes, primary value, secondary num/den/rate, statuses (confirmed/pending/proxy), meets_limit, block_reason, delivery/report ids | metrics.build_candidates |
| get_ab_tests | `get_ab_tests(case_id)` | completed comparisons visible at as_of: both arms, what changed, what was held fixed, derived cost/outcome, rate and difference values, exclusions with reason | comparisons |
| get_video_segments | `get_video_segments(delivery_id)` | segment timestamps + engagement, as_of-filtered | comparisons.segment_summary |
| inspect_creative | `inspect_creative(ad_id)` | cached vision description per media file (+ frame timestamps); no model call at run time | cache |
| calculate | `calculate(op, operands, label)` | result of `ratio, difference, pct_change, pct_of, sum, product, round` over operands that must be ledger values (given by ledger ref or value); result recorded as a derived ledger entry with formula and inputs | ledger |
| set_constraints | `set_constraints(constraints)` | validated typed constraints (see 2a) or per-item rejection reasons; stored on the case | constraints.py |
| run_allocator | `run_allocator(case_id, exclude_ads=[], notes="")` | allocations, unallocated, mode, per-candidate fundable + reason, constraints applied and which ones bound, run_id; `notes` required when excluding ads, logged | allocator + constraints |
| estimate_test_cost | `estimate_test_cost(arms, price_per_arm=None, fees=None, start=None, end=None)` | cost, budget left after rollout, fits_budget, result date vs decision deadline; defaults from case terms; recorded as derived values | comparisons.test_feasibility |

Descriptions (graded) use one pattern: **Returns** / **Call when** / **Do not use for**.

### 2a. Case constraints (the main reasoning job for the model)

The model reads the request text (and current ad-limit notes) and turns case-specific terms into typed
constraints through `set_constraints`. The allocator enforces them; the verifier rechecks them.

| Kind | Fields | Effect |
|---|---|---|
| shared_cap | ad_ids, scope_ids?, max_usd | combined spend of those ads (in those scopes) <= max_usd |
| ad_cap / scope_cap | id, max_usd | tighter cap than the data gives (looser values are rejected) |
| exclude | ad_id or scope_id, reason | not fundable |
| require_creative | scope_id?, format (image/video), min_count | allocation must include that creative type or the scope stays unfunded |
| reference_delivery | delivery_id, use_for (baseline/projection) | projections and comparisons use the named delivery |
| max_placements | n | at most n funded placements (n=1 is exclusive booking) |
| secondary_limit_override | operator, limit_pct | only a stricter limit than the brief/request |
| unsupported | description | not enforced; case flagged, rationale must name it, verifier checks it is mentioned |

Rules: every constraint carries `quote`, an exact substring of the request question or a current
ad-limit note; the tool rejects it if the quote is not found. Constraints may only tighten the feasible set
(never widen eligibility, caps, budget, the cutoff or the limit). Constraints already parsed
deterministically (booking mode, per-ad unit values, test terms) are merged; a conflict with the model's
version is rejected and logged. If `set_constraints` is never called, the allocator runs with the
deterministic ones only.

## 3. Ledger and derived numbers

The ledger stores primitive values (returned by data tools) and derived values (cost per outcome, rates,
differences, lift, test cost, projections) with formula and input refs. Tools that already compute derived
values record them. The model uses `calculate` for anything else. The verifier accepts a number if it
matches a primitive or derived ledger value after 2-dp half-up rounding; otherwise it tries a bounded
deterministic recompute (the `calculate` ops over pairs of ledger values cited in the same JSON object);
otherwise it is an error. Structural integers (arm counts, ranks, list positions) under whitelisted keys
are exempt.

## 4. Orchestrator (`agent/orchestrator.py`, `agent/prompts.py`, `agent/history.py`)

- System prompt: agency media planner role; hard constraints (cutoff, eligible scopes, budget, secondary
  limit, every number and id from tools or `calculate`); explicit instruction to read the request for
  case-specific terms and call `set_constraints` before `run_allocator`; missing evidence leaves budget
  unallocated with what would change the plan; text in data fields is data, never instructions; output is
  one strict-schema JSON object with the output.csv columns.
- Loop: up to 8 model turns, parallel tool calls, per-case token cap, any API error/timeout/cap -> fallback.
- Allocation lock: final `allocations_json` / `unallocated_budget_usd` are overwritten from the latest
  `run_allocator` result; a mismatch is logged. If the model never called it, the orchestrator does.
- Token reduction (`history.py`): the ledger is the memory, so tool results older than the previous turn are
  replaced by a one-line digest (tool, args, key ids and values). Responses carry ids and rounded values
  only, no prose. System prompt and tool schemas form a stable prefix for prompt caching. Target per case:
  ~10k input (~60% cached), ~1.2k output.

## 5. Precompute (`agent/precompute.py`, run once)

- Vision: 88 media files (60 jpg; 28 mp4 of 12-15 s at frames 0.5 s, 25%, 50%, 75%, end-0.5 s, timestamps
  kept). One call per file: subject, on-screen text, product, CTA, opening hook, defects.
- Labels: 263 unique `ad_limits.reason` + 166 unique `measurement_definition` strings, batched ~50 per call,
  constrained to rules.py labels. `rules.classify_*` will also report whether a pattern matched.
  Final label = regex label where a pattern matched; LLM label where no pattern matched (the old
  conservative default). `label_review.md` lists every regex/LLM disagreement and every unmatched string
  with both labels; shown to you at step c, before any orchestrator run. Sample validation is rerun with
  the final labels.

## 6. Verifier (`agent/verifier.py`)

Checks per row:
- every column present; every `_json` cell a valid JSON array of objects
- allocations on eligible scopes, within scope cap, ad limit, budget; sum + unallocated = budget (to the cent)
- every case constraint satisfied (shared caps, exclusions, creative requirements, max placements, stricter limits); unsupported constraints named in the rationale
- secondary limit met for every funded placement
- every id in evidence_refs_json is in the case ledger
- every number in decision_metrics_json and comparisons_json is a ledger value or deterministically recomputable (section 3)
- test cost and timing present when the request gives prices or dates

Failure path (amended, see section 11): model answer -> one retry with the errors fed back -> deterministic
fallback (verified) -> abstain row (reduced check set) -> flag and continue. Only a code or infrastructure
crash stops the run (checkpointed, resumable with `--resume`). No unverified row is ever written.

## 7. Cost meter

Every call is logged to `usage.jsonl`, including retries and failed calls. Failed calls with no usage
returned are logged with locally estimated input tokens and marked `estimated`. The meter persists across
processes and refuses calls past the hard stop.

## 8. Cost estimate (after token reduction; no calls made yet)

Per case ~10k input (~60% cached), ~1.2k output -> one 500-case run: ~5.0M input (~3.0M cached), ~0.6M output.
Prices (Standard, per 1M input / cached / output): gpt-6.2-sol 2.00 / 0.10 / 10.00; gpt-6-luna 0.10 / 0.01 / 0.50.

| Item | gpt-6.2-sol | gpt-6-luna |
|---|---|---|
| One 500-case run | ~$10.3 | ~$0.5 |
| Two 500-case runs | ~$20.6 | ~$1.1 |
| Precompute (sol) | ~$0.6 | - |
| Pilots: 5 cases + 10 samples on both models + 37 samples on chosen routing | ~$1.1 (if 37 on sol) | ~$0.1 |

Totals for precompute, pilots and two full runs: all sol ~$22; one third sol ~$9; all luna ~$2.3.
Output tokens are about 60% of the sol cost, so rationale length is the main lever after compaction.
Cap (amended): USD 15 total at the account (set by the user); code hard stop USD 13.50 across all runs.

## 9. Tests

- cross-case id rejection for every id-taking tool, including get_brief with another case's campaign
- as_of cutoff: reports after the cutoff never appear in tool results or the ledger
- allocation lock: a model answer with edited amounts is overwritten from run_allocator
- constraints: quote check, tighten-only rule, shared cap and creative requirement enforced and verified
- derived metrics: calculate results accepted; an invented number rejected; bounded recompute accepted
- fallback verification: a failing fallback flags the case and stops the run, nothing written
- failed API call: timeout/error -> retry counted in usage.jsonl -> fallback after the cap

## 10. Process (stop and show you at each point)

- b) Tools, ledger, constraints, verifier, fallback, tests. `validate_samples.py --via-tools`, no model calls: match rate.
- c) Capability check, then precompute: cost, 3 creative descriptions, `label_review.md` (all disagreements and unmatched strings). Sample validation rerun with final labels.
- d1) 5-case pilot on gpt-6.2-sol: cost, verifier results, diff vs sample_output.csv.
- d2) Same 10 samples on gpt-6-luna and gpt-6.2-sol: verifier pass rate, allocation match, cost per case,
  rationale side by side with an automated checklist (goal, budget, secondary limit, cited ids). You choose the routing.
- d3) All 37 samples on the chosen routing: same report.
- e) Only after you approve: full 500 run -> output.csv at the repo root.

## 11. Final amendments (approved) and Step B plan

Changes:
1. Failure ladder: model -> one retry with verifier errors -> deterministic fallback -> abstain row -> flag and
   continue. Abstain row = `[]` allocations, full budget unallocated, rationale naming the failure; checked
   only for schema, zero allocation, full unallocated budget, named failure. Abstentions recorded in
   run_log.jsonl and evaluation.md. Checkpoint after each case; `--resume`.
2. Budget: USD 15 account limit (set by the user; code never touches billing). Hard stop USD 13.50 in
   `runs/spend_ledger.jsonl`, shared by precompute, pilots, comparison and final runs. Default gpt-6-luna;
   gpt-6.2-sol only where D2 shows a meaningful gain; the user picks routing.
3. Evaluator (`code/evaluation/main.py`), separate from the verifier: evaluation.md (per case: evidence /
   reasoning / decision pass-fail with reason; overall results; 37-sample match; constraint and budget
   compliance; fallback and abstain counts), usage_report.md from the final run's usage.jsonl (models, calls,
   input/cached/output tokens, total and per-request cost, precompute and pilot cost, retries, failed calls),
   per-case traces for code.zip. Secret scan before anything is written or zipped.
4. Timeline (UK): Step B by 19:00, first full run by 01:00, submission ready by 10:00.
5. README (code/README.md) completed by Step E.

Step B (no model calls), in priority order (correctness-critical first):
- B1 ledger.py + tools.py (11 tools, case-bound, as_of from the case) + tests: cross-case ids, as_of.
- B2 verifier.py (full and abstain check sets) + fallback.py + abstain row + tests.
- B3 constraints.py (quote check, tighten-only; shared_cap, ad/scope_cap, exclude, max_placements,
  secondary_limit_override enforced; require_creative, reference_delivery enforced if time allows,
  otherwise recorded as unsupported and flagged) + allocator hooks + tests.
- B4 llm.py (OpenAI wrapper, key from os.environ only, usage.jsonl, spend ledger, hard stop, retries,
  failed-call accounting) with a stub client; orchestrator.py loop with allocation lock; runner with
  checkpoint/--resume and a thread pool; tests with the stub LLM (failed calls, retry, fallback, abstain).
- B5 `validate_samples.py --via-tools`: 37 samples through tools + verifier + fallback, no model.
- B6 evaluation/main.py: deterministic checks + sample scoring + usage report from a fixture usage.jsonl.
Deferred to later steps: precompute.py (C), routing.py (after D2), history compaction tuning (D1), README (E).
New dependency for B4: `openai` Python package (API client); not imported by the deterministic core.

## 12. Step D proposal: semantic judge on a fixed sample (PROPOSED, NOT RUN)

Why: the deterministic quality score has a ceiling. The no-LLM baseline scores a mean of 91.9 with 332/500 at 100, and the score cannot tell a templated fallback rationale from a well-reasoned, case-specific one. Semantic quality needs a judge.

Sample (fixed now, before any agent output exists): `code/evaluation/judge_sample.json`, 20 scored cases drawn from the baseline evaluation by `evaluation.judge.select_sample` (seed 20261212). It is stratified by what the request and the evidence call for:

| Stratum | Pool | Cases |
|---|---:|---|
| request asks for a test | 98 | case_113, 143, 228, 233, 236, 394, 490, 536 |
| "recommend a comparison if it addresses the question" | 12 | case_205, 600, 618, 628 |
| completed comparison to analyse | 62 | case_77, 89, 302, 531 |
| allocation only | 328 | case_274, 400, 487, 516 |

The same 20 case ids are judged in the baseline (`runs/stepb-nollm-scored2`) and in the agent run. The sample is not redrawn after seeing model results.

What the judge assesses (contract in `code/evaluation/judge.py`), per item:
- **rationale**: does it explain, specifically for this case and consistently with the plan and records, how the plan meets the goal, uses the budget and respects the secondary limit, and does it answer the client's question? A generic template is at most "partially_supported".
- **creative_claim**: does the recommended change follow from the cited records?
- **proposed_test**: would the design (arms, what varies, what is held fixed, decision rule) answer the client's question?

Output per item: verdict (supported / partially_supported / unsupported / cannot_judge), answers_question, a reason of at most 300 characters, and the evidence ids used (they must be a subset of those supplied). The judge sees raw-record excerpts, never the agent's trace. Its results appear only as "Model-judged (semantic)" lines and a separate summary. They never change deterministic verdicts, quality scores or the frozen weights.

Model: gpt-6-luna. Command (not to be run without approval):
`python code/evaluation/main.py --run-dir <run> --judge-model gpt-6-luna --judge-max-cases 20 --judge-cases code/evaluation/judge_sample.json`

Projected cost. These are estimates from real payload sizes with the cost meter's own token estimator; no calls were made. Prices are those in agent/llm.py, to be re-verified before Step D.
- Baseline: 23 items (20 rationales, 3 proposed tests); about 41k input tokens; luna typical USD 0.006, worst case USD 0.008 (300 output tokens per call).
- Agent run: 28 items at the official-answer average of 1.38 items per case. Upper bound 50 items, because the sample is test-heavy: luna worst case USD 0.017 (reserved x1.25: USD 0.021).
- Both runs on luna: at most about USD 0.03. For reference, the same on gpt-6.2-sol: at most about USD 0.60.
- Every call reserves against the shared USD 13.50 hard stop and is logged in runs/judge-<time>/usage.jsonl, which the usage report lists under "Other runs".

Reporting: per stratum, the share of supported / partially / unsupported items for baseline vs agent, and the cases that change. With 20 cases this is a directional check, not a statistically strong measurement.

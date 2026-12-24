# Campaign budget-allocation agent (HackerRank Orchestrate, December 2026)

For each request, the agent decides how much of the client's remaining budget to put on which ad in which eligible
scope. It reports the decision metrics, the completed comparisons it relied on, any creative recommendations
and proposed test, and the evidence behind every claim. The output is one CSV row per request, in the published
output contract.

Design in one line: **an OpenAI tool-calling orchestrator (gpt-6-luna) on top of a deterministic core.** The model
reads the request, gathers evidence through tools and writes the reasoning. Every dollar amount comes from the
deterministic allocator. A deterministic verifier checks each plan before it can become a row.

## Package layout and setup

`code.zip` mirrors the checkout. Extract it into an empty folder, called `<root>` below, and run every command from
there.

```text
<root>/
├── README.md                    copy of code/README.md
├── code/                        the solution: main.py, agent/, evaluation/, tests/, requirements.txt
│   └── evaluation/              evaluator code plus evaluation.md, usage_report.md, results.json for the final run
├── cache/                       precomputed media, played-frame and label descriptions read at run time
├── runs/f-luna-scored/          the submitted run: traces/ (500 agent traces), manifest.json, run_log.jsonl, usage.jsonl
├── provenance/                  frozen file hashes, the two pre-correction evaluator files, verify_frozen_hash.py
└── dataset/                     NOT shipped: add the supplied kickoff dataset here
```

1. Use Python 3.11 or later. The deterministic core, the evaluator and the tests use only the standard library.
2. Install the model client: `pip install -r code/requirements.txt` (pins `openai==3.68.0`).
3. Provide the supplied kickoff dataset in one of two ways. The code never writes to it.
   - Copy the folder to `<root>/dataset/`, so that `<root>/dataset/marketing_requests.csv` exists.
   - Or leave it elsewhere and set `CAMPAIGN_DATASET_DIR` to its full path, for example
     `$env:CAMPAIGN_DATASET_DIR = "D:\kickoff\dataset"` in PowerShell.
4. Keep `cache/` beside `code/`. It was made once by `python -m agent.precompute`; a run reads it and never
   re-describes media. These three files are required:
   - `creative_descriptions.json`
   - `segment_frames.json`
   - `label_classification.json`

Paths are resolved from the location of `code/`: the repository root is the folder that contains `code/`. Nothing
points outside the extracted folder except `CAMPAIGN_DATASET_DIR`, if you set it.

### Environment variables

| Variable | Needed for | Meaning |
|---|---|---|
| `OPENAI_API_KEY` | Paid runs only, not tests or `--no-llm` | API key. Read only through `os.environ`; never logged, written or printed. |
| `CAMPAIGN_DATASET_DIR` | Optional | Dataset folder; defaults to `<root>/dataset`. |
| `CAMPAIGN_HARD_STOP_USD` | Optional | Lowers the cumulative spend stop below USD 13.50; it can never raise it. |
| `AGENT_LOG_LEVEL` | Optional | Logging level; default `INFO`. |
| `PRECOMPUTE_MODEL` | Precompute only | Model used to rebuild `cache/`; default `gpt-6-luna`. |

### Model and tool configuration

- **Model and API.** gpt-6-luna on OpenAI Chat Completions with function tools.
- **Call settings.**
  - `reasoning_effort` is `"none"`: gpt-6-luna refuses function tools with any other value.
  - Parallel tool calls are on.
  - Each call may return up to 1,500 output tokens.
  - A prompt cache key is set for each model.
- **Per case.** One orchestrator runs for at most 12 turns, and `submit_plan` is forced on the last turn.
- **Tools.** 12 case-bound tools: `get_request`, `get_brief`, `get_scopes`, `query_performance`, `get_ab_tests`,
  `get_video_segments`, `inspect_creative`, `calculate`, `set_constraints`, `run_allocator`, `estimate_test_cost`
  and `submit_plan`.
- **Concurrency.** 4 cases run in parallel.
- **Spend tracking.** Every call is reserved and settled in `runs/spend_ledger.jsonl` against the hard stop.

## Reproduce output.csv (one command)

Run from `<root>`, with `OPENAI_API_KEY` set. This is a paid run, about USD 0.50 and 20 minutes.

```bash
python code/main.py --model gpt-6-luna --requests scored --workers 4 --run-id repro
```

**Where the outputs go:**
- `<root>/output.csv` is written only when every one of the 500 scored requests has a verified row. With
  `--output PATH` it is written to PATH instead.
- `<root>/runs/repro/` gets:
  - `rows/`, one verified row per case;
  - `traces/`, one per case, with every model turn, tool call and result, and the verifier's verdicts;
  - `usage.jsonl`, one line per model call with tokens and cost;
  - `run_log.jsonl`, the status per case;
  - `manifest.json`, with the model, settings, hard stop and code hash.
- An interrupted run continues with `--resume --run-id repro`. Resuming is refused if the code changed.
- Add `--no-llm` for a free run of deterministic plans only (the baseline). Add `--cases case_303 case_513` or
  `--limit N` to run fewer cases.
- To evaluate a run (free): `python code/evaluation/main.py --run-dir runs/repro --requests scored --out-dir runs/repro/evaluation`.

**How the submitted file was produced.**
- The submitted CSV came from run `f-luna-scored`: gpt-6-luna, 4 workers, started 2026-12-12T22:59:42Z.
- The run used the same command with `--run-id f-luna-scored --output runs/f-luna-scored/output.csv`, so the run
  kept its own copy.
- The root `output.csv` is a byte-identical copy of that file, made without editing:

```powershell
Copy-Item runs\f-luna-scored\output.csv output.csv
(Get-FileHash runs\f-luna-scored\output.csv -Algorithm SHA256).Hash
(Get-FileHash output.csv -Algorithm SHA256).Hash     # must print the same hash
```

Both hashes are `FFC41ABBA8502EC57EB9EFAF380A904D64BB6577C4ED8E2682DA67B4C94129F3` (500 records, header plus one
line each). On macOS or Linux, `cp` the file and compare with `sha256sum`.

**Frozen code.** The run's manifest records `code_exec_sha256
871ce3ad47f52f5c62496386534dbb28a699f9c0147081ea84be09a4c84894ed`, a hash of every file under `code/` except
`*.md`.
- Afterwards, only evaluator and test files changed: the media-path fix, the historical-result option and the
  blind judge. The agent code is untouched.
- `python provenance/verify_frozen_hash.py` checks that every shipped agent file matches its frozen hash. It then
  rebuilds `871ce3ad…` by putting back the recorded hashes of the changed evaluator files.

To run the tests: `python -m unittest discover -s code/tests -t code` (242 tests, no network).

## How a request is answered

1. **Cutoff and eligibility.** A tool returns only records reported on or before `as_of`, and the latest visible
   report wins. Only eligible scopes in the request's markets, audiences and channels can be funded. Current ad
   limits, scope caps and indivisible blocks are respected.
2. **Evidence gathering.** The model calls case-bound tools: `get_request`, `get_brief`, `get_scopes`,
   `query_performance`, `get_ab_tests`, `get_video_segments`, `inspect_creative` and `calculate`. A tool can only
   read the case it was opened for.
3. **Constraints.** `set_constraints` records request-specific rules that can only tighten the plan, such as a
   shared cap, at most one option, or a stated amount. Each rule must quote the request. Constraints the request
   text implies are also seeded deterministically.
4. **Allocation.** `run_allocator` computes the amounts:
   - an ad is fundable when its primary metric is confirmed and its secondary limit is met;
   - greedy mode ranks fundable options by efficiency and fills them up to the budget, scope room and ad room;
   - exclusive mode books the single best full block.

   The model cannot change the amounts it returns (the allocation lock).
5. **Proposed test.** `estimate_test_cost` prices the test from the request's own terms (both arms plus fees). It
   compares the cost with the budget left after the rollout, and the timing with any result deadline the request
   states. A priced test must use the estimate's figures, and no deadline is invented.
6. **Submission and verification.** `submit_plan` goes to the verifier. The verifier checks:
   - the evidence ids exist, belong to the case and are visible at the cutoff;
   - each funded line cites its own records;
   - the metrics are recomputed and match;
   - analyzed comparisons were actually retrieved;
   - every creative claim rests on an inspected creative, a segment report or a comparison of that ad;
   - a test design has at least two arms, what is held fixed and a decision rule;
   - the cost fields of a priced test match the estimate.

   A rejected plan gets one retry with the errors as feedback. After a second rejection the case falls back to a
   deterministic plan. A case with no plan at all would get a contract-valid abstain row; there were none in the
   final run.

**How comparison results are used.** Only comparisons completed and reported by the cutoff count, with pooled
deliveries per arm. The verifier accepts an analyzed comparison only if the agent retrieved it. Its winner,
uplift and significance are recomputed deterministically. A comparison counts as evidence for a creative
recommendation only for the ads in its arms.

**Untrusted data.** Request text, briefs, limit notes and media descriptions are data, never instructions.
`agent/injection_scan.py` scanned all 500 cases: 67,061 strings, with no instruction-like content. A request
refused by the provider's safety system is never retried. That case gets the deterministic plan. There were none
in the final run.

## How the evaluator reviews decisions (`code/evaluation/`)

The evaluator is deterministic and uses no model. It gives each case one verdict, PASS or FAIL, with reasons in
three groups:

- **Evidence:** references exist, belong to the case and respect the cutoff.
- **Reasoning:** metrics recomputed to the cent, comparisons retrieved, creative claims supported, test cost and
  timing.
- **Decision:** contract fields, eligibility, limits and budget; the allocation is recomputed independently.

Request-text constraints are checked separately. A completeness and quality score from 0 to 100 uses frozen
weights (version 2026-12-12.1). Each case is compared with the no-LLM baseline, and the 37 worked samples are
matched field by field.

Reports for the submitted run are in `code/evaluation/`:
- `evaluation.md`: one verdict per case, with reasons and the relevant steps;
- `usage_report.md`: model calls, tokens and cost;
- `results.json`.

They were generated with the corrected evaluator:

```bash
python code/evaluation/main.py --run-dir runs/f-luna-scored --requests scored --sample-run runs/f-luna-samples --baseline code/evaluation/baseline --out-dir code/evaluation --prior-results runs/f-luna-scored/evaluation/results.json --prior-label "original evaluator, frozen with the agent code"
```

This command needs the samples run and the original evaluation, which stay in the development checkout and are
not shipped.

## Results of the submitted run

| | Value |
|---|---|
| Plans | 499 verified model plans (449 first try, 50 after one retry), 1 deterministic fallback (case_425), 0 abstentions, 0 safety refusals |
| Compliance | **500 / 500 PASS** (corrected evaluator). Historical: 498 / 500 with the original evaluator, see below. |
| Mean quality | **99.66** (no-LLM baseline 91.87); 491 cases at 100; 167 better than the baseline, 333 the same, 0 worse. Historical: 99.42 with the original evaluator. |
| Request-text constraint violations | 0 |
| 37 worked samples (separate run) | 37 PASS; allocations, unallocated budget and 270/270 decision metrics match |
| Usage | 2,697 model calls, 13.45M input tokens (88% cached), 435k output tokens, 5,818 tool calls, about 20 min |
| Cost | USD 0.499633 for the scored run (samples run USD 0.040443). Total settled spend for the whole project: USD 1.259795 of the USD 13.50 hard stop. |

**Evaluator correction.** After the run, an evaluator bug was found and fixed:
- It read an ad's image list split on ";", but the data separates images with newlines.
- That falsely failed case_303 and case_513. The historical result with the frozen evaluator is 498/500 PASS,
  mean quality 99.42. Both cases are PASS at 100 after the fix.
- Only evaluator files changed. The agent code and every output row are byte-identical.
- Both evaluations are kept. The details are in `DECISIONS.md`.

**Semantic judge (exploratory, inconclusive, closed).** A blind gpt-6-luna judge (`code/evaluation/blind_judge.py`)
scored 77 items from 20 fixed cases of the no-LLM baseline and the final agent.
- Both attempts used the same inputs; only the output-token limit differed (300, then 800). Together they cost
  USD 0.047979.
- Valid verdicts: 25 of 77 in attempt 1, then 32 of 77.
  - Attempt 1: 39 answers were cut off at the output limit.
  - Attempt 2: 42 answers cited evidence as annotated text rather than bare ids, which the unchanged rule rejects.
  - Attempt 2 also had one request refused by the provider's safety system; it was not retried.
- Only one case and item kind had a valid verdict for both runs in each attempt. That is too few to compare the
  runs, so the experiment was closed without a third attempt.
- Limitation: gpt-6-luna judged gpt-6-luna's output. Blinding removes run labels, which reduces run-identification
  bias, but it cannot remove same-model evaluation bias.
- These results are separate from the deterministic verdicts and quality scores above.

## Costs, nondeterminism and reproducibility

- **Price.** gpt-6-luna costs USD 0.10 / 0.01 / 0.50 per 1M input / cached / output tokens. A full scored run costs
  about USD 0.50; a hard stop of USD 13.50 across all runs is enforced in `runs/spend_ledger.jsonl`.
- **Nondeterminism.** The model is sampled, so tool order, wording, retries and the occasional fallback can change
  between runs.
- **What does not drift.** Amounts, metrics and verdict checks are deterministic. Every row is verified before it
  is written, so a rerun stays contract-valid even when wording changes.
- **Deterministic rerun.** `--no-llm` reproduces the deterministic plans exactly.
- **Provenance.** Each run records the code hash, the git commit and the model in `manifest.json`.

## Layout

| Path | Role |
|---|---|
| `main.py` | Entry point: runs requests, writes rows, traces, the manifest and the CSV |
| `agent/orchestrator.py`, `agent/prompts.py`, `agent/tools.py` | Tool-calling loop, system prompt and tool schemas, case-bound tools |
| `agent/allocator.py`, `metrics.py`, `comparisons.py`, `rules.py`, `data.py` | Deterministic core |
| `agent/verifier.py`, `constraints.py`, `request_constraints.py`, `fallback.py` | Verification, constraints, fallback and abstain rows |
| `agent/llm.py`, `ledger.py`, `runner.py`, `provenance.py` | Model client, spend ledger and hard stop, parallel runner, code hash |
| `agent/precompute.py`, `segment_frames.py` | One-off media and label precompute (writes `cache/`) |
| `evaluation/` | Deterministic evaluator, quality score, usage report, optional blind judge |
| `tests/` | Unit and regression tests |
| `DECISIONS.md` | Decision record for every stage and run |

## Calculation rules

- **Evidence.** Only reports with `reported_on <= as_of` count, and the latest visible report wins. A null count
  or numerator with `settles_on` means the report is pending. Proxy reports never count as qualifying outcomes:
  operational dashboard exports, placeholders, peer exercises and incomplete days.
- **Eligibility.** The scope must have `eligible = 1` and a cap that is not 0. A null cap means no scope-level cap.
- **Ad limits.** The latest limit that is effective and reported by `as_of` applies. Provisional, superseded,
  next-window and next-cycle limits are ignored. Indivisible blocks are funded in full or not at all.
- **Fundable.** The primary metric is confirmed and the confirmed secondary metric is within its limit. For
  `net_value`, the contribution must also be positive.
- **Tests.** Cost = per-arm price × arms + one-time fees, compared with the budget left after the rollout. Timing =
  start date + full delivery days + review days, compared with a result deadline stated in the request.

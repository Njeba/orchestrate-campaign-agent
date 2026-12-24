# Campaign Budget Agent — HackerRank Orchestrate (December 2026)

**Ranked #325 out of 4,448 developers · Top 7.3% · First hackathon · Built in 24 hours**

![Campaign Budget Agent Architecture](docs/architecture.png)

An AI agent that recommends how a marketing agency should distribute each client's advertising budget across campaigns while respecting budget limits, spending caps, and performance constraints.

Built for the HackerRank Orchestrate 2026 hackathon and evaluated against 500 campaign requests.

**Core principle: the AI reasons, deterministic code does the maths, and an independent verifier checks the result.**

- **LLM reasoning:** A tool-calling model examines campaign briefs, performance reports, A/B tests, and available creative evidence.
- **Evidence-based decisions:** The agent retrieves case-specific evidence and records the information used to support its decisions.
- **Deterministic allocation:** A dedicated allocator calculates budget amounts. The model cannot directly change the allocated amounts.
- **Constraint verification:** An independent verifier checks budget totals, spending limits, secondary constraints, and evidence requirements.
- **Controlled recovery:** Invalid plans receive one retry before the system uses a deterministic fallback or abstains.

### Results

| Metric | Result |
|---|---:|
| Competition ranking | #325 / 4,448 |
| Verified AI plans | 499 / 500 |
| Request-text constraint violations | 0 (no-LLM baseline: 9) |
| My evaluator | 500 / 500 cases pass |
| Mean quality score (my evaluator) | 99.66 (no-LLM baseline: 91.87) |
| Dataset-independent tests | 167 (145 pass, 22 skip) |

*The full test suite requires the HackerRank dataset and a `runs/` directory. See [Testing](#6-testing).*

**Built by Junior Njeba — First Class BEng (Hons) Electronics and Robotics, Anglia Ruskin University.**

Claude Code was used as an implementation assistant. I directed the architecture, design decisions, approval gates, and validation strategy. See [`code/DECISIONS.md`](code/DECISIONS.md) for documented engineering decisions.

---

## 1. Project overview

Campaign budget allocation involves more than distributing money between advertising campaigns. Decisions must account for client requirements, campaign performance, spending limits, creative suitability, and evidence supporting each recommendation.

This project explores how an AI agent can handle the reasoning and evidence-gathering process while keeping financial calculations and critical constraints under deterministic programmatic control.

The system combines:

- LLM-based reasoning and tool calling.
- Structured campaign data retrieval.
- Evidence tracking and provenance.
- Request constraint extraction.
- Deterministic budget allocation.
- Independent plan verification.
- Retry, fallback, and abstention mechanisms.
- Independent evaluation.

The objective is to use AI where flexible reasoning is useful without allowing probabilistic model output to control critical financial calculations.

## 2. System architecture

The application follows this execution flow:

1. **Request ingestion:** Loads campaign requests and establishes the applicable cutoff.
2. **Orchestration:** The LLM decides which tools and evidence are needed for the current case.
3. **Evidence retrieval:** Case-bound tools retrieve campaign briefs, performance reports, A/B tests, and creative evidence.
4. **Evidence ledger:** Retrieved information is recorded so that decisions can be checked against their supporting evidence.
5. **Constraint extraction:** The model records request-specific rules through `set_constraints`; each must quote the request and may only tighten the plan. Known phrasings (shared caps, "at most one", stated amounts) are also parsed deterministically, so they're enforced even if the model misses them.
6. **Deterministic allocation:** The allocator calculates the budget distribution using the applicable allocation mode.
7. **Plan submission:** The proposed allocation is passed to the submission tool.
8. **Verification:** The verifier independently checks the proposed plan.
9. **Recovery:** Invalid plans receive one retry, followed by deterministic fallback or abstention when necessary.
10. **Output and evaluation:** Results are recorded and independently evaluated.

### Architectural separation

| Component | Responsibility |
|---|---|
| Orchestrator | LLM reasoning and tool selection |
| Tools | Case-specific evidence retrieval |
| Evidence ledger | Records retrieved evidence |
| Constraint extraction | Converts request-specific requirements into structured constraints |
| Allocator | Calculates deterministic budget amounts |
| Verifier | Checks financial and evidence constraints |
| Fallback | Produces a deterministic alternative |
| Evaluator | Independently assesses completed outputs |

The separation between reasoning, allocation, and verification is a central design decision.

## 3. Key engineering features

### LLM orchestration and tool calling

The orchestrator uses a tool-calling model to determine what information is needed before making a recommendation.

The implementation includes:

- 12 available tools, including `submit_plan`.
- A maximum of 12 orchestration turns.
- Four workers by default.
- A 1,500-token output cap.
- Case-bound evidence retrieval.
- A controlled submission process.

### Deterministic budget allocation

The LLM does not determine the final dollar amounts.

Instead, the allocator handles the mathematical allocation and supports the implemented allocation modes, including greedy and exclusive allocation.

This separation makes the financial calculations reproducible and easier to test.

### Constraint verification

The verifier checks the submitted plan against the applicable requirements, including:

- Budget reconciliation.
- Spending limits.
- Secondary constraints.
- Evidence requirements.
- Allocation validity.

An invalid submission receives one retry. If verification still fails, the system can use its deterministic fallback or abstain.

### Evidence and provenance

The evidence ledger records retrieved information used during the reasoning process.

This helps distinguish between information actually retrieved by the agent and unsupported claims made in its final recommendation.

### Creative analysis

The system supports creative evidence retrieval, including image descriptions and video-frame analysis when precomputed descriptions are available.

The cache is optional. Without it, the agent can still execute and verify plans, but creative recommendations have less visual evidence available.

## 4. Evaluation

*Measured with the project's own deterministic evaluator, not the official competition grading.*

The project was evaluated against 500 campaign requests.

The evaluation process independently checks completed outputs rather than relying solely on the LLM's own assessment.

The implementation includes evaluation of:

- Budget allocation correctness.
- Constraint compliance.
- Per-arm campaign performance.
- Evidence and output quality.
- Comparison outcomes.

### Final evaluation results

**Final run:** 500/500 cases pass the evaluator; mean quality score 99.66 vs 91.87 for the no-LLM baseline; 0 request-text constraint violations (the baseline had 9); all 37 official samples match on allocations and metrics.

A full 500-case run costs approximately USD 0.50 (USD 1.26 for the whole project).

### A/B test comparisons

Only comparisons completed and reported by the applicable cutoff are considered.

The winning arm is recomputed deterministically using pooled delivery data. The implementation calculates cost per outcome and secondary-metric rates per arm, then selects the winning arm from those meeting the applicable secondary limit.

**The system does not perform statistical significance testing.**

See the evaluation reports under `code/evaluation/` for the recorded results and methodology.

## 5. Reproducibility and setup

### Requirements

- Python 3.11 or later.
- Git.
- The public HackerRank Orchestrate dataset for the full evaluation and test suite.
- OpenAI package and valid API credentials for paid LLM execution.

The deterministic `--no-llm` execution mode does not require an API key.

### Clone the repository

```bash
git clone https://github.com/Njeba/orchestrate-campaign-agent.git
cd orchestrate-campaign-agent
```

### Install dependencies

```bash
pip install -r code/requirements.txt
```

### Obtain the dataset

The competition dataset is not included in this repository.

Obtain it from the public HackerRank starter repository:

[HackerRank Orchestrate December 2026 starter repository](https://github.com/interviewstreet/hackerrank-orchestrate-december26)

Copy the `dataset/` directory into the root of this repository, so the layout becomes:

```text
orchestrate-campaign-agent/
├── code/
├── dataset/
├── README.md
└── .gitignore
```

Some tests and modules expect the dataset at this root location. Setting `CAMPAIGN_DATASET_DIR` does not currently override every hard-coded dataset reference.

### Run the deterministic sample demonstration

```bash
python code/main.py --no-llm --requests samples --run-id demo
```

This mode does not make paid LLM calls.

### Validate sample outputs

```bash
python code/validate_samples.py
```

The audited sample run validated 37 of 37 sample rows for allocations, unallocated amounts, and metrics.

### Run the application with an LLM

Paid execution requires the appropriate API package and credentials.

Set `OPENAI_API_KEY` first.

A cumulative hard stop of **USD 13.50** is enforced across all runs. `CAMPAIGN_HARD_STOP_USD` can only lower this limit.

**Important:** If the `openai` package or API key is missing, the current implementation retries and then falls back to deterministic plans rather than stopping immediately.

For example:

```bash
python code/main.py --model gpt-6-luna --requests samples --cases case_01 case_02
```

Review the CLI help before running paid operations:

```bash
python code/main.py --help
```

## 6. Testing

The project includes a 242-test suite covering allocation, verification, orchestration, tools, evaluation, and supporting functionality.

### Run dataset-independent tests

From the `code/` directory:

```bash
python -m unittest tests.test_allocator tests.test_blind_judge tests.test_evaluator tests.test_evaluator_quality tests.test_llm_runner tests.test_precompute tests.test_rules tests.test_samples tests.test_tool_params tests.test_tools tests.test_turns tests.test_usage_precision tests.test_verifier
```

**Audited result:** 167 tests ran: 145 passed, 22 skipped, 0 errors.

### Run the full test suite

The full suite requires the HackerRank dataset in the repository root and a `runs/` directory.

Create the directory:

```bash
mkdir runs
```

Then run from the repository root:

```bash
python -m unittest discover -s code/tests -t code
```

The full test suite contains 242 tests. Some tests are skipped because they depend on run outputs or other execution artifacts not included in the public repository.

## 7. Repository structure

```text
orchestrate-campaign-agent/
│
├── README.md
├── .gitignore
├── docs/
│   └── architecture.png
│
└── code/
    ├── main.py
    ├── requirements.txt
    ├── validate_samples.py
    ├── DECISIONS.md
    ├── PLAN_orchestrator.md
    │
    ├── agent/
    │   ├── orchestrator.py
    │   ├── tools.py
    │   ├── allocator.py
    │   ├── verifier.py
    │   ├── fallback.py
    │   ├── ledger.py
    │   ├── request_constraints.py
    │   └── ...
    │
    ├── evaluation/
    │   ├── evaluation.md
    │   ├── baseline/
    │   └── ...
    │
    └── tests/
        └── ...
```

The public repository includes the agent source code, tests, evaluation materials, and documentation.

The following are not included:

- The HackerRank dataset.
- Precomputed `cache/` files.
- Run traces and generated logs.
- Generated `output.csv` files.
- Temporary archives and submission artifacts.

The evaluation reports are retained as supporting evidence of the work performed.

## 8. Limitations

The project has several deliberate and current limitations:

- Statistical significance testing is not implemented for A/B comparisons.
- The deterministic safety net covers only known request phrasings; other wordings rely on the model extracting them.
- Creative reasoning is less comprehensive when optional image and video caches are unavailable.
- The deterministic quality evaluator cannot fully assess the quality of written explanations.
- Some tests require the original dataset or run artifacts to execute.

These limitations are important when interpreting the evaluation results and considering future improvements.

## 9. Future improvements

Potential areas for further engineering include:

- More comprehensive natural-language constraint extraction.
- Better handling of missing or incomplete creative evidence.
- Expanded statistical analysis for campaign comparisons.
- Improved test isolation from external datasets.
- Earlier validation of paid-run credentials and dependencies.
- More detailed observability and execution monitoring.

## 10. Engineering decisions

Key design decisions and their rationale are documented in:

[`code/DECISIONS.md`](code/DECISIONS.md)

The project demonstrates an approach to building AI agents in which probabilistic reasoning is separated from deterministic financial operations, with independent verification used to maintain control over the final output.

---

**Author:** Junior Njeba  
**Qualification:** First Class BEng (Hons) Electronics and Robotics  
**GitHub:** [github.com/Njeba](https://github.com/Njeba)  
**Project:** [orchestrate-campaign-agent](https://github.com/Njeba/orchestrate-campaign-agent)

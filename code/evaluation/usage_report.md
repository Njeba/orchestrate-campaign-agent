# Token usage and cost report

Run: `f-luna-scored` (the run that produced the submitted `output.csv`). Requests in the run: **500**. Source: `usage.jsonl`, one line per model call attempt, including retries and failed calls.

Three kinds of figures appear below and are never mixed: **recorded usage** (token counts the API returned), **cost computed from recorded usage** (those tokens x the price table in `code/agent/llm.py`, summed unrounded per call; not an invoice amount, and a failed call counted at an estimated input cost is marked) and **projections** (planning estimates for calls that have not been made).

## Recorded usage and cost

| Provider | Model | Attempts | Successful calls | Rate-limited (not billed) | Failed | Input tokens | of which cached | Output tokens | Total tokens | Cost computed from recorded usage (USD) |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| OpenAI | gpt-6-luna | 2697 | 2697 | 0 | 0 | 13,448,092 | 11,809,292 | 435,320 | 13,883,412 | 0.499633 |

## Per-request averages

- Total tokens: 13,883,412; average per request: 27,767 (input 26,896, output 871).
- Cost computed from recorded usage: USD 0.499633 in total; USD 0.000999 per request.
- Model calls per request: 5.39 successful (5.39 attempts).
- Retries and failures: 0 rate-limited attempts (not billed), 0 failed attempts (0 counted at an estimated input cost), 0 fatal.

## Other runs (precompute, pilots, comparisons)

| Run | Models | Attempts | Cost computed from recorded usage (USD) |
|---|---|---:|---:|
| d1-luna-samples | gpt-6-luna | 16 | 0.001842 |
| d1-luna-scored | gpt-6-luna | 22 | 0.002491 |
| d1b-luna-samples | gpt-6-luna | 16 | 0.003307 |
| d1b-luna-scored | gpt-6-luna | 19 | 0.005115 |
| d1c-luna-samples | gpt-6-luna | 16 | 0.003600 |
| d1c-luna-scored | gpt-6-luna | 16 | 0.004410 |
| d1d-luna-samples | gpt-6-luna | 255 | 0.044769 |
| d1e-luna-schema-check | gpt-6-luna | 5 | 0.000291 |
| d1e-sol-check | gpt-6.2-sol | 5 | 0.000190 |
| e-luna-scored | gpt-6-luna | 217 | 0.039903 |
| e2-luna-scored | gpt-6-luna | 2754 | 0.513725 |
| f-luna-samples | gpt-6-luna | 218 | 0.040443 |
| g-blind-judge | gpt-6-luna | 77 | 0.023546 |
| g2-blind-judge | gpt-6-luna | 77 | 0.024439 |
| precompute | gpt-6-luna | 130 | 0.051810 |

## Projections (not actual spend)

Planning assumption per request: 10,000 input tokens (6,000 cached) and 1,200 output tokens. Projected cost of one model run over 500 requests:

| Model | Projected cost (USD) |
|---|---:|
| gpt-6-luna | 0.5300 |
| gpt-6.2-sol | 10.3000 |

## Cumulative spend (all runs)

Settled spend recorded in `runs/spend_ledger.jsonl` (authoritative, unrounded): USD 1.259795 (hard stop USD 13.50).


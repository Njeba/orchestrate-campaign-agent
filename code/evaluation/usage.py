"""Token and cost accounting from usage.jsonl files (written by agent/llm.py, one line per attempt)."""
from __future__ import annotations

import json
from dataclasses import dataclass, field
from pathlib import Path


@dataclass
class ModelUsage:
    model: str
    attempts: int = 0
    ok_calls: int = 0
    rate_limited: int = 0
    errors: int = 0
    fatal: int = 0
    estimated_billed: int = 0
    input_tokens: int = 0
    cached_tokens: int = 0
    output_tokens: int = 0
    cost_usd: float = 0.0
    cases: set[str] = field(default_factory=set)

    @property
    def total_tokens(self) -> int:
        return self.input_tokens + self.output_tokens


def read_usage(path: Path) -> list[dict]:
    if not path.exists():
        return []
    out = []
    for line in path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if line:
            try:
                out.append(json.loads(line))
            except json.JSONDecodeError:
                continue  # a torn last line from a killed process; everything before it counts
    return out


def record_cost(r: dict) -> float:
    """Unrounded cost of one usage record, recomputed from its token counts and the verified price table
    (agent/llm.py PRICES), the same formula the spend ledger settles with. The per-record ``cost_usd`` field
    is rounded to 6 decimals for readability and is never summed. Records that were not billed cost 0.
    A model missing from the price table falls back to the recorded value (and is visible in the report)."""
    if not r.get("billed"):
        return 0.0
    from agent.llm import PRICES, cost_usd  # noqa: PLC0415
    model = r.get("model")
    if model not in PRICES:
        return float(r.get("cost_usd") or 0.0)
    return cost_usd(model, int(r.get("input_tokens") or 0), int(r.get("cached_tokens") or 0),
                    int(r.get("output_tokens") or 0))


def summarise(records: list[dict]) -> dict[str, ModelUsage]:
    per: dict[str, ModelUsage] = {}
    for r in records:
        m = per.setdefault(r.get("model", "unknown"), ModelUsage(r.get("model", "unknown")))
        m.attempts += 1
        st = r.get("status")
        if st == "ok":
            m.ok_calls += 1
        elif st == "rate_limited":
            m.rate_limited += 1
        elif st == "fatal_error":
            m.fatal += 1
        else:
            m.errors += 1
        if r.get("billed") and r.get("estimated"):
            m.estimated_billed += 1
        inp, cached, out = (int(r.get(k) or 0) for k in ("input_tokens", "cached_tokens", "output_tokens"))
        m.input_tokens += inp
        m.cached_tokens += cached
        m.output_tokens += out
        m.cost_usd += record_cost(r)
        if r.get("case_id"):
            m.cases.add(r["case_id"])
    return per


def spend_ledger_total(path: Path) -> float | None:
    """Settled spend across every run (reservations still open are not counted here)."""
    if not path.exists():
        return None
    total = 0.0
    for line in path.read_text(encoding="utf-8").splitlines():
        try:
            rec = json.loads(line)
        except json.JSONDecodeError:
            continue
        if rec.get("kind") == "settle":
            total += float(rec.get("usd") or 0.0)
    return total


def render(run_dir: Path, n_requests: int, runs_root: Path, provider: str = "OpenAI") -> str:
    final = summarise(read_usage(run_dir / "usage.jsonl"))
    lines = ["# Token usage and cost report", "",
             f"Run: `{run_dir.name}` (the run that produced the submitted `output.csv`). Requests in the run: "
             f"**{n_requests}**. Source: `usage.jsonl`, one line per model call attempt, including retries and "
             "failed calls.", "",
             "Three kinds of figures appear below and are never mixed: **recorded usage** (token counts the API "
             "returned), **cost computed from recorded usage** (those tokens x the price table in "
             "`code/agent/llm.py`, summed unrounded per call; not an invoice amount, and a failed call counted at an "
             "estimated input cost is marked) and **projections** (planning estimates for calls that have not been made).", "",
             "## Recorded usage and cost", ""]
    if not final:
        lines += ["**No model calls were recorded for this run** (deterministic plans only: `--no-llm`). Recorded "
                  "input tokens: 0. Recorded output tokens: 0. Cost computed from recorded usage: USD 0.00. No "
                  "expenditure is estimated or implied for this run.", ""]
    else:
        lines += ["| Provider | Model | Attempts | Successful calls | Rate-limited (not billed) | Failed | "
                  "Input tokens | of which cached | Output tokens | Total tokens | Cost computed from recorded usage (USD) |",
                  "|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|"]
        tot = ModelUsage("total")
        for m in sorted(final.values(), key=lambda x: x.model):
            lines.append(f"| {provider} | {m.model} | {m.attempts} | {m.ok_calls} | {m.rate_limited} | "
                         f"{m.errors + m.fatal} | {m.input_tokens:,} | {m.cached_tokens:,} | {m.output_tokens:,} | "
                         f"{m.total_tokens:,} | {m.cost_usd:.6f} |")
            for f in ("attempts", "ok_calls", "rate_limited", "errors", "fatal", "input_tokens", "cached_tokens",
                      "output_tokens", "estimated_billed"):
                setattr(tot, f, getattr(tot, f) + getattr(m, f))
            tot.cost_usd += m.cost_usd
        if len(final) > 1:
            lines.append(f"| **all** | **all models** | {tot.attempts} | {tot.ok_calls} | {tot.rate_limited} | "
                         f"{tot.errors + tot.fatal} | {tot.input_tokens:,} | {tot.cached_tokens:,} | "
                         f"{tot.output_tokens:,} | {tot.total_tokens:,} | {tot.cost_usd:.6f} |")
        n = max(n_requests, 1)
        lines += ["", "## Per-request averages", "",
                  f"- Total tokens: {tot.total_tokens:,}; average per request: {tot.total_tokens / n:,.0f} "
                  f"(input {tot.input_tokens / n:,.0f}, output {tot.output_tokens / n:,.0f}).",
                  f"- Cost computed from recorded usage: USD {tot.cost_usd:.6f} in total; USD {tot.cost_usd / n:.6f} per request.",
                  f"- Model calls per request: {tot.ok_calls / n:.2f} successful ({tot.attempts / n:.2f} attempts).",
                  f"- Retries and failures: {tot.rate_limited} rate-limited attempts (not billed), "
                  f"{tot.errors} failed attempts ({tot.estimated_billed} counted at an estimated input cost), "
                  f"{tot.fatal} fatal.", ""]
    others = []
    for d in sorted(p for p in runs_root.iterdir() if p.is_dir() and p != run_dir) if runs_root.exists() else []:
        s = summarise(read_usage(d / "usage.jsonl"))
        if s:
            others.append((d.name, sum(m.attempts for m in s.values()), sum(m.cost_usd for m in s.values()),
                           ", ".join(sorted(s))))
    lines += ["## Other runs (precompute, pilots, comparisons)", ""]
    if others:
        lines += ["| Run | Models | Attempts | Cost computed from recorded usage (USD) |", "|---|---|---:|---:|"]
        lines += [f"| {name} | {models} | {att} | {cost:.6f} |" for name, att, cost, models in others]
    else:
        lines.append("None recorded.")
    from agent.llm import EST_CACHED, EST_INPUT, EST_OUTPUT, PRICES, projected_cost
    lines += ["", "## Projections (not actual spend)", "",
              f"Planning assumption per request: {EST_INPUT:,} input tokens ({EST_CACHED:,} cached) and "
              f"{EST_OUTPUT:,} output tokens. Projected cost of one model run over {n_requests} requests:", "",
              "| Model | Projected cost (USD) |", "|---|---:|"]
    lines += [f"| {m} | {projected_cost(m, n_requests):.4f} |" for m in sorted(PRICES)]
    led = spend_ledger_total(runs_root / "spend_ledger.jsonl")
    lines += ["", "## Cumulative spend (all runs)", "",
              (f"Settled spend recorded in `runs/spend_ledger.jsonl` (authoritative, unrounded): USD {led:.6f} "
               "(hard stop USD 13.50)."
               if led is not None else "No spend ledger found under `runs/` (no settled paid calls recorded there)."), ""]
    return "\n".join(lines)

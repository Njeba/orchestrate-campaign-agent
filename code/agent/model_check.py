"""Model capability check: the smallest calls that show whether a model can run the agent loop.

    python -m agent.model_check project --model gpt-6.2-sol     # worst-case cost, no calls
    python -m agent.model_check run --model gpt-6.2-sol --out runs/d1e-sol-check

Checks (no case workload): function tool calling with each reasoning setting (default, "none", "low"),
strict structured output, and one call with the agent's real system prompt and all 11 tool schemas
(the exact set_constraints/submit_plan schemas), using the first reasoning setting that worked.
Every call goes through LLMClient (spend ledger, hard stop, usage log). A 400 is recorded, not retried.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

from .llm import PRICES, LLMClient, LLMFatal, SpendLedger, UsageLog, estimate_tokens
from .prompts import SYSTEM_PROMPT, TOOL_SCHEMAS

MAX_OUT = 400
ECHO = {"type": "function", "function": {"name": "echo", "description": "Echo a word.", "parameters": {
    "type": "object", "properties": {"word": {"type": "string"}}, "required": ["word"], "additionalProperties": False}}}
SCHEMA = {"type": "json_schema", "json_schema": {"name": "t", "strict": True, "schema": {
    "type": "object", "additionalProperties": False, "required": ["n"], "properties": {"n": {"type": "integer"}}}}}
AGENT_MSGS = [{"role": "system", "content": SYSTEM_PROMPT},
              {"role": "user", "content": "Capability check only: call get_request with no arguments."}]


def plan(model: str) -> list[tuple[str, int]]:
    """(name, estimated input tokens) for every call the check can make."""
    small = 80
    return [("tools_default", small), ("tools_none", small), ("tools_low", small), ("structured_output", small),
            ("agent_tools", estimate_tokens(AGENT_MSGS) + estimate_tokens(TOOL_SCHEMAS))]


def project(model: str) -> dict:
    p_in, _, p_out = PRICES[model]
    calls = [{"call": n, "est_input_tokens": t, "worst_usd": (t * p_in + MAX_OUT * p_out) / 1e6} for n, t in plan(model)]
    return {"model": model, "max_output_tokens": MAX_OUT, "calls": calls,
            "worst_case_usd": round(sum(c["worst_usd"] for c in calls), 6),
            "note": "worst case: every call billed and every output token used (reasoning tokens bill as output)"}


def _usage(c) -> dict:
    return {"input_tokens": c.input_tokens, "cached_tokens": c.cached_tokens, "output_tokens": c.output_tokens,
            "reasoning_tokens": c.reasoning_tokens, "finish_reason": c.finish_reason, "cost_usd": round(c.cost_usd, 6)}


def run(model: str, out: Path) -> dict:
    client = LLMClient(model, UsageLog(out / "usage.jsonl"), SpendLedger(), max_output_tokens=MAX_OUT)
    res: dict = {"model": model, "checks": {}}

    def call(name, msgs, **kw):
        try:
            c = client.request(msgs, f"check:{name}", "check", max_output_tokens=MAX_OUT, **kw)
        except LLMFatal as e:          # 400s are not billed; record the API's own message
            res["checks"][name] = {"ok": False, "error": str(e)[:400]}
            return None
        return c

    working = None
    for name, effort in (("tools_default", None), ("tools_none", "none"), ("tools_low", "low")):
        kw = {"tools": [ECHO], "tool_choice": "required"}
        if effort is not None:
            kw["reasoning_effort"] = effort
        c = call(name, [{"role": "user", "content": "Call echo with word=ok."}], **kw)
        if c is not None:
            ok = bool(c.tool_calls) and c.tool_calls[0]["name"] == "echo"
            res["checks"][name] = {"ok": ok, "reasoning_effort": effort or "(not sent)",
                                   "arguments": c.tool_calls[0]["arguments"] if c.tool_calls else None, **_usage(c)}
            if ok and working is None:
                working = effort or "(not sent)"
    c = call("structured_output", [{"role": "user", "content": "Return n = 2 + 3."}], response_format=SCHEMA)
    if c is not None:
        try:
            val = json.loads(c.message.get("content") or "")["n"]
        except (ValueError, KeyError, TypeError):
            val = None
        res["checks"]["structured_output"] = {"ok": val == 5, "value": val, **_usage(c)}
    res["tool_reasoning_effort"] = working
    if working is not None:
        kw = {"tools": TOOL_SCHEMAS, "tool_choice": "auto"}
        if working != "(not sent)":
            kw["reasoning_effort"] = working
        c = call("agent_tools", AGENT_MSGS, **kw)
        if c is not None:
            names = [t["name"] for t in c.tool_calls or []]
            res["checks"]["agent_tools"] = {"ok": names[:1] == ["get_request"], "tool_calls": names,
                                            "reasoning_effort": working, **_usage(c)}
    res["total_cost_usd"] = round(sum(v.get("cost_usd", 0) for v in res["checks"].values()), 6)
    out.mkdir(parents=True, exist_ok=True)
    (out / "capability_check.json").write_text(json.dumps(res, indent=1), encoding="utf-8")
    return res


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["project", "run", "responses"])
    ap.add_argument("--model", required=True)
    ap.add_argument("--out", type=Path)
    a = ap.parse_args()
    fn = {"project": lambda: project(a.model), "run": lambda: run(a.model, a.out),
          "responses": lambda: responses_probe(a.model, a.out)}[a.cmd]
    print(json.dumps(fn(), indent=1))



# ------------------------------------------------- Responses API probe (tool calling only)
def responses_probe(model: str, out: Path, effort: str = "low") -> dict:
    """One minimal function-tool call on /v1/responses, reserved and settled in the spend ledger.
    Used only because chat completions refuses function tools for this model."""
    import os
    import time

    import openai  # noqa: PLC0415

    p_in, p_cached, p_out = PRICES[model]
    spend = SpendLedger()
    meta = {"case_id": "check:responses_tools", "model": model}
    rid = spend.reserve(1.25 * (80 * p_in + MAX_OUT * p_out) / 1e6, meta)
    tool = {"type": "function", "name": "echo", "description": "Echo a word.", "strict": True, "parameters": {
        "type": "object", "properties": {"word": {"type": "string"}}, "required": ["word"], "additionalProperties": False}}
    rec: dict = {"api": "/v1/responses", "model": model, "reasoning_effort": effort}
    try:
        cl = openai.OpenAI(api_key=os.environ["OPENAI_API_KEY"])
        r = cl.responses.create(model=model, input="Call echo with word=ok.", tools=[tool], tool_choice="required",
                                reasoning={"effort": effort}, max_output_tokens=MAX_OUT, store=False)
    except openai.BadRequestError as e:
        spend.release(rid, meta)
        rec.update(ok=False, error=f"{type(e).__name__}: {str(e)[:300]}")
    else:
        u = r.usage
        cached = getattr(getattr(u, "input_tokens_details", None), "cached_tokens", 0) or 0
        reasoning = getattr(getattr(u, "output_tokens_details", None), "reasoning_tokens", 0) or 0
        usd = ((u.input_tokens - cached) * p_in + cached * p_cached + u.output_tokens * p_out) / 1e6
        spend.settle(rid, usd, meta)
        calls = [o for o in r.output if getattr(o, "type", "") == "function_call"]
        rec.update(ok=bool(calls) and calls[0].name == "echo", arguments=calls[0].arguments if calls else None,
                   input_tokens=u.input_tokens, cached_tokens=cached, output_tokens=u.output_tokens,
                   reasoning_tokens=reasoning, status=r.status, cost_usd=round(usd, 6))
        UsageLog(out / "usage.jsonl").write({"ts": time.time(), "case_id": meta["case_id"], "model": model,
                                             "api": "responses", "input_tokens": u.input_tokens,
                                             "cached_tokens": cached, "output_tokens": u.output_tokens,
                                             "reasoning_tokens": reasoning, "cost_usd": usd, "ok": rec["ok"]})
    path = out / "capability_check.json"
    res = json.loads(path.read_text(encoding="utf-8"))
    res["checks"]["responses_tools"] = rec
    res["total_cost_usd"] = round(sum(v.get("cost_usd", 0) for v in res["checks"].values()), 6)
    path.write_text(json.dumps(res, indent=1), encoding="utf-8")
    return rec


if __name__ == "__main__":
    main()

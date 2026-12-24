"""One tool-calling loop per case, with the failure ladder:

model answer -> one retry with verifier errors -> deterministic fallback -> abstain row.

BudgetExceeded and LLMFatal propagate (the runner stops scheduling); every other
per-case failure ends in a verified row. A row is never returned unverified.
"""
from __future__ import annotations

import json
import logging
import re
import traceback
from dataclasses import dataclass, field
from typing import Any

from . import rules
from .analysis import analyse_case, to_csv_row
from .data import Dataset, Request
from .fallback import abstain_row, fallback_row
from .comparisons import _RESULT_DEADLINE_RE, result_deadline
from .llm import (SAFETY_REFUSAL, BudgetExceeded, LLMClient, LLMFatal, LLMSafetyRefusal, LLMUnavailable,
                  estimate_tokens, scrub)
from .prompts import ALL_TOOLS, RETRY_TEMPLATE, SYSTEM_PROMPT, USER_TEMPLATE
from .tools import CaseContext, dispatch
from .verifier import verify

log = logging.getLogger(__name__)
TOOL_RESULT_CHARS = 6000
KEEP_RECENT_TOOL_MESSAGES = 8
MAX_TURNS = 12
# History is compacted only when the estimated prompt passes this many tokens (D1 showed ~4k-tokens contexts
# being digested needlessly, so the model re-fetched results). Pinned results are never digested.
COMPACT_TOKEN_THRESHOLD = 24_000
PINNED_TOOLS = frozenset({"get_request", "get_brief", "get_scopes", "get_ab_tests"})
FINAL_TURN_NOTE = ("Final turn: call submit_plan now, using only the evidence and constraints already retrieved in "
                   "this conversation. Amounts come from the latest run_allocator result (it runs automatically "
                   "with your accepted constraints if you have not called it). Do not request more data.")


class PlanError(ValueError):
    """The submitted plan cannot be turned into a row (wrong shapes); fed back like verifier errors."""


@dataclass
class CaseOutcome:
    case_id: str
    row: dict[str, str]
    status: str                       # model | model_retry | fallback | abstain
    failure: str | None = None
    verifier_errors: list[list[str]] = field(default_factory=list)
    crashed: bool = False
    trace: dict[str, Any] = field(default_factory=dict)


def _compact_json(obj: Any, limit: int = TOOL_RESULT_CHARS) -> str:
    text = json.dumps(obj, ensure_ascii=False, separators=(",", ":"), default=str)
    if len(text) > limit:
        text = text[:limit] + '..."(truncated; everything is in the ledger)"'
    return text


def _tool_names(messages: list[dict]) -> dict[str, str]:
    """tool_call_id -> tool name, from the assistant messages that issued the calls."""
    names = {}
    for m in messages:
        for tc in m.get("tool_calls") or []:
            names[tc["id"]] = tc["function"]["name"]
    return names


def compact_history(messages: list[dict], keep_recent: int = KEEP_RECENT_TOOL_MESSAGES,
                    token_threshold: int = COMPACT_TOKEN_THRESHOLD) -> int:
    """Replace older, unpinned tool results by one-line digests, oldest first, only while the estimated
    prompt is above token_threshold. Results of PINNED_TOOLS (request, brief, scopes, completed A/B tests)
    and the keep_recent newest tool results are never digested; the ledger keeps every value regardless.
    Returns the number of results digested."""
    if estimate_tokens(messages) <= token_threshold:
        return 0
    names = _tool_names(messages)
    tool_idx = [i for i, m in enumerate(messages) if m.get("role") == "tool"]
    candidates = [i for i in (tool_idx[:-keep_recent] if keep_recent else tool_idx)
                  if names.get(messages[i].get("tool_call_id")) not in PINNED_TOOLS]
    done = 0
    for i in candidates:
        content = messages[i]["content"]
        if content.startswith('{"digest"'):
            continue
        try:
            ids = json.loads(content).get("source_ids", [])
        except (json.JSONDecodeError, AttributeError):
            ids = []
        tool = names.get(messages[i].get("tool_call_id"), "tool")
        messages[i]["content"] = json.dumps({"digest": f"earlier {tool} result compacted; source_ids={ids[:12]}; "
                                                       "call it again only if you need its details"})
        done += 1
        if estimate_tokens(messages) <= token_threshold:
            break
    return done


def _answered_calls(messages: list[dict]) -> list[tuple[str, str, str, str]]:
    """(name, canonical args, tool_call_id, result content) for every answered call, pairing each call with
    the tool message that follows its own assistant message (ids are not assumed unique across turns)."""
    out = []
    for a, m in enumerate(messages):
        calls = m.get("tool_calls") or []
        if m.get("role") != "assistant" or not calls:
            continue
        replies = {}
        for later in messages[a + 1:]:
            if later.get("role") == "assistant":
                break
            if later.get("role") == "tool":
                replies.setdefault(later.get("tool_call_id"), later["content"])
        for tc in calls:
            try:
                args = json.dumps(json.loads(tc["function"]["arguments"] or "{}"), sort_keys=True)
            except json.JSONDecodeError:
                continue
            if tc["id"] in replies:
                out.append((tc["function"]["name"], args, tc["id"], replies[tc["id"]]))
    return out


def _duplicate_note(messages: list[dict], name: str, arguments: str) -> dict | None:
    """If an identical call's full result is still in the conversation, point to it instead of re-fetching."""
    try:
        key = json.dumps(json.loads(arguments or "{}"), sort_keys=True)
    except json.JSONDecodeError:
        return None
    for n, args, cid, content in _answered_calls(messages):
        if n == name and args == key and not content.startswith(('{"digest"', '{"note"')):
            return {"note": f"identical call already answered earlier in this conversation (tool_call_id {cid}); "
                            "use that result instead of requesting it again"}
    return None


def _list_of_dicts(args: dict, key: str) -> list[dict]:
    v = args.get(key, [])
    if not isinstance(v, list) or not all(isinstance(x, dict) for x in v):
        raise PlanError(f"{key} must be an array of objects")
    return v


COST_FIELDS = ("estimated_cost_usd", "available_for_test_usd", "fits_budget")


def normalise_comparisons(ctx: CaseContext, comparisons: list[dict]) -> list[dict]:
    """Shape-only normalisation, so a sound plan is never rejected for formatting alone:
    a bare string where the contract wants a list of strings becomes a one-item list; null optional fields are
    dropped. For a proposed test, cost fields are copied from the agent's own estimate_test_cost result when it
    called the tool, never invented; a priced test without an estimate is left for the verifier to reject (one
    retry). The deterministic fallback calls the estimate itself. Content is not changed."""
    out = []
    for c in comparisons:
        c = {k: v for k, v in c.items() if v is not None or k == "comparison_id"}
        for key in ("arms", "varied", "held_fixed"):
            if isinstance(c.get(key), str):
                c[key] = [c[key]]
        out.append(c)
    proposed = [c for c in out if c.get("status") == "proposed"]
    tc = ctx.last_test_cost
    if tc is None:        # cost, budget fit and timing verdicts can only come from an estimate
        for c in proposed:
            for key in (*COST_FIELDS, "fits_deadline"):
                c.pop(key, None)
    if proposed and tc is not None and tc.get("estimated_cost_usd") is not None:
        for c in proposed:
            for key in COST_FIELDS:
                c[key] = tc[key]
    if tc is not None:     # the deadline verdict is copied from the estimate, never asserted without it
        for c in proposed:
            if tc.get("fits_deadline") is not None:
                c["fits_deadline"] = tc["fits_deadline"]
                c.pop("deadline_check", None)
            else:
                c.pop("fits_deadline", None)
                c["deadline_check"] = deadline_note(ctx, tc)
    return out


def deadline_note(ctx: CaseContext, tc: dict) -> str:
    """What the row may say about timing when the estimate gives no fits_deadline: never that a stated date
    is absent, and never a verdict."""
    stated = tc.get("result_deadline") or result_deadline(ctx.req.question, int(ctx.req.as_of[:4]))
    if stated:
        return (f"result deadline {stated} stated; the available terms do not give a result date, "
                "so timing is not assessed")
    if _RESULT_DEADLINE_RE.search(ctx.req.question or ""):
        return ("the request asks for a result by a point it does not date explicitly; "
                "timing is not assessed")
    return "no deadline provided"


def disclose_unsupported(ctx: CaseContext, rationale: str) -> str:
    """Accepted unsupported requirements are always named in the rationale (transparency)."""
    items = ctx.constraints.of("unsupported")
    if not items or re.search(r"not supported|unsupported", rationale, re.I):
        return rationale
    return rationale.rstrip() + " Not supported by the automated plan: " + "; ".join(
        c.data["description"].rstrip(".") for c in items) + "."


def funded_line_refs(ctx: CaseContext, refs: list[dict]) -> list[dict]:
    """Add, for every funded line, its delivery and secondary-report citations (retrieved records only)."""
    refs = list(refs)
    cited = {r.get("source_id") for r in refs}
    for a in ctx.last_alloc.allocations if ctx.last_alloc else []:
        for d in ctx.deliveries.values():
            if d["ad_id"] != a.ad_id or d["scope_id"] != a.scope_id:
                continue
            did = d["delivery_id"]
            if did not in cited and ctx.ledger.has_source(did):
                refs.append({"source_id": did, "detail": f"Delivery of funded line {a.ad_id}/{a.scope_id}."})
                cited.add(did)
            for x in ctx.ds.secondary_by_delivery.get(did, []):
                if x["report_id"] not in cited and ctx.ledger.has_source(x["report_id"]):
                    refs.append({"source_id": x["report_id"],
                                 "detail": f"Secondary-limit report for funded line {a.ad_id}/{a.scope_id}."})
                    cited.add(x["report_id"])
    return refs


def build_row(ctx: CaseContext, args: dict) -> dict[str, str]:
    """Row from a submitted plan. Amounts and decision metrics come from tools (allocation lock)."""
    if not isinstance(args, dict):
        raise PlanError("submit_plan arguments must be an object")
    rationale = args.get("rationale")
    if not isinstance(rationale, str) or not rationale.strip():
        raise PlanError("rationale must be a non-empty string")
    if ctx.last_alloc is None:
        dispatch(ctx, "run_allocator", {"case_id": ctx.req.case_id})
    for sid in sorted(ctx.scopes):  # every reported decision metric must be retrieved evidence
        if ctx.scopes[sid]["eligible"]:
            dispatch(ctx, "query_performance", {"scope_id": sid})
    analysis = analyse_case(ctx.ds, ctx.req, allocation=ctx.last_alloc)
    comparisons = normalise_comparisons(ctx, _list_of_dicts(args, "comparisons"))
    rationale = disclose_unsupported(ctx, rationale)
    refs = funded_line_refs(ctx, _list_of_dicts(args, "evidence_refs"))
    return to_csv_row(ctx.req.case_id, analysis.allocations_json(), ctx.last_alloc.unallocated,
                      analysis.decision_metrics(), _list_of_dicts(args, "creative_recommendations"),
                      comparisons, refs, rationale)


def _model_loop(ctx: CaseContext, llm: LLMClient, out: CaseOutcome, max_turns: int) -> dict[str, str] | None:
    """Up to max_turns model turns. On the last turn submit_plan is forced (tool_choice), so the model must
    submit from what it has already retrieved. A submission that fails verification gets exactly one retry;
    if that happens on the last turn, one extra forced turn is granted for the retry only. Verification is
    never skipped: an unverified plan is never returned."""
    req = ctx.req
    messages: list[dict] = [{"role": "system", "content": SYSTEM_PROMPT.format(max_turns=max_turns)},
                            {"role": "user", "content": USER_TEMPLATE.format(
                                case_id=req.case_id, campaign_id=req.campaign_id, question=req.question,
                                max_turns=max_turns)}]
    out.trace["messages"] = messages
    out.trace["forced_turns"] = []
    retry_used = False
    pending_retry = False
    turn = 0
    while True:
        turn += 1
        last = turn >= max_turns
        if turn > max_turns and not pending_retry:
            break
        forced = last or pending_retry and turn > max_turns
        if forced:
            messages.append({"role": "user", "content": FINAL_TURN_NOTE})
            out.trace["forced_turns"].append(turn)
            comp = llm.complete(messages, ALL_TOOLS, req.case_id, attempt_tag=f"turn{turn}-forced",
                                tool_choice={"type": "function", "function": {"name": "submit_plan"}})
        else:
            comp = llm.complete(messages, ALL_TOOLS, req.case_id, attempt_tag=f"turn{turn}")
        messages.append(comp.message)
        if not comp.tool_calls:
            messages.append({"role": "user", "content": "Call submit_plan with your final plan."})
            if turn >= max_turns:
                break
            continue
        submitted = None
        for tc in comp.tool_calls:
            if tc["name"] == "submit_plan":
                submitted = tc
                continue
            result = _duplicate_note(messages, tc["name"], tc["arguments"]) or dispatch(ctx, tc["name"], tc["arguments"])
            messages.append({"role": "tool", "tool_call_id": tc["id"], "content": _compact_json(result)})
        pending_retry = False
        if submitted is not None:
            try:
                args = json.loads(submitted["arguments"] or "{}")
                row = build_row(ctx, args)
                errors = [str(e) for e in verify(row, ctx)]
            except (PlanError, json.JSONDecodeError) as exc:
                row, errors = None, [f"[plan] {exc}"]
            out.verifier_errors.append(errors)
            if not errors:
                out.status = "model_retry" if retry_used else "model"
                return row
            if retry_used:
                out.failure = "model plan failed verification twice"
                return None
            retry_used = pending_retry = True
            messages.append({"role": "tool", "tool_call_id": submitted["id"],
                             "content": RETRY_TEMPLATE.format(errors="\n".join(errors[:25]))})
        elif turn >= max_turns:
            break
        compact_history(messages)
    out.failure = f"no verified plan within {max_turns} turns"
    return None


def run_case(ds: Dataset, req: Request, llm: LLMClient | None, max_turns: int = MAX_TURNS) -> CaseOutcome:
    ctx = CaseContext(ds, req)
    out = CaseOutcome(req.case_id, {}, "fallback")
    row = None
    if llm is None:
        out.failure = "model disabled (--no-llm)"
    else:
        try:
            row = _model_loop(ctx, llm, out, max_turns)
        except (BudgetExceeded, LLMFatal):
            raise
        except LLMUnavailable as exc:
            out.failure = f"model unavailable: {scrub(exc)}"
        except LLMSafetyRefusal as exc:   # confirmed provider refusal: no retry, deterministic fallback
            out.failure = SAFETY_REFUSAL
            out.trace["safety_refusal"] = scrub(exc)
        except Exception as exc:  # a bug in our own code: keep going, but flag it loudly
            out.crashed = True
            out.failure = f"internal error: {type(exc).__name__}: {scrub(exc)}"
            out.trace["crash"] = scrub(traceback.format_exc())[-4000:]
            log.exception("%s: crash in the model loop", req.case_id)
    if row is None:
        try:
            row = fallback_row(ctx, out.failure or "fallback")
            errors = [str(e) for e in verify(row, ctx)]
            out.verifier_errors.append(errors)
            if errors:
                out.failure = (out.failure or "") + "; fallback failed verification"
                row = None
            else:
                out.status = "fallback"
        except Exception as exc:
            out.crashed = True
            out.failure = (out.failure or "") + f"; fallback crashed: {type(exc).__name__}: {scrub(exc)}"
            out.trace["fallback_crash"] = scrub(traceback.format_exc())[-4000:]
            log.exception("%s: crash in the fallback", req.case_id)
            row = None
    if row is None:
        abstain_ctx = CaseContext(ds, req)
        row = abstain_row(abstain_ctx, out.failure or "unknown failure")
        errors = verify(row, abstain_ctx, abstain=True)
        if errors:  # the abstain row is built by us; failing it is a code bug: stop the run
            raise RuntimeError(f"{req.case_id}: abstain row failed verification: {errors}")
        out.status = "abstain"
    out.row = row
    out.trace.update({"case_id": req.case_id, "status": out.status, "failure": out.failure,
                      "verifier_errors": out.verifier_errors, "constraints": ctx.constraints.to_json(),
                      "allocator_runs": ctx.alloc_runs, "ledger": ctx.ledger.to_trace()})
    return out

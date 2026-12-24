"""OpenAI wrapper with a hard USD stop that holds across threads, processes and runs.

* SpendLedger (``runs/spend_ledger.jsonl``): every call first RESERVES its worst-case
  cost; the reservation is then SETTLED with the billed cost or RELEASED when
  nothing was billed. Reservations count towards the cap until closed, so parallel
  workers can never collectively pass the hard stop. A thread lock plus a lock file
  serialise access across processes.
* UsageLog (``runs/<run>/usage.jsonl``): one line per attempt, billed or not.
* The API key is read from ``OPENAI_API_KEY`` when the first real client is built and is
  never logged; error text is scrubbed of key-like strings.
"""
from __future__ import annotations

import json
import logging
import os
import random
import re
import threading
import time
import uuid
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Callable

from .config import REPO_ROOT

log = logging.getLogger(__name__)

# USD per 1M tokens: (input, cached input, output). Source: OpenAI pricing page as read on 2026-12-12
# (see PLAN_orchestrator.md section 8). Re-check before any paid step.
PRICES: dict[str, tuple[float, float, float]] = {
    "gpt-6.2-sol": (2.00, 0.10, 10.00),
    "gpt-6-luna": (0.10, 0.01, 0.50),
}
# Per-model reasoning_effort sent with FUNCTION TOOLS on /v1/chat/completions. Verified 2026-12-12 (step C):
# gpt-6-luna returns HTTP 400 "Function tools with reasoning_effort are not supported for gpt-6-luna in
# /v1/chat/completions ... set reasoning_effort to 'none'" unless it is "none". gpt-6.2-sol is unverified
# (no call made); its entry is added only after a capability check. Checked 2026-12-12 (runs/d1e-sol-check):
# gpt-6.2-sol refuses function tools on chat completions with every setting (no setting: 400; "none": not
# supported; "low": 400) and works on /v1/responses with reasoning effort "low". It needs a Responses adapter.
TOOL_REASONING_EFFORT: dict[str, str] = {"gpt-6-luna": "none"}
HARD_STOP_USD = 13.50            # never raised by configuration; CAMPAIGN_HARD_STOP_USD may only lower it
STALE_RESERVATION_S = 1800       # an unclosed reservation this old (crashed process) counts as fully billed
SPEND_LEDGER = REPO_ROOT / "runs" / "spend_ledger.jsonl"
_KEY_RE = re.compile(r"sk-[A-Za-z0-9_\-]{8,}")


def scrub(text: str) -> str:
    return _KEY_RE.sub("sk-***", str(text))


def hard_stop_usd() -> float:
    try:
        env = float(os.environ.get("CAMPAIGN_HARD_STOP_USD", HARD_STOP_USD))
    except ValueError:
        env = HARD_STOP_USD
    return min(env, HARD_STOP_USD)


class BudgetExceeded(RuntimeError):
    """The next call could take total spend past the hard stop. Stop scheduling work."""


class LLMFatal(RuntimeError):
    """Configuration or account problem (bad model id, auth, bad request schema). Stop the run."""


class LLMSafetyRefusal(RuntimeError):
    """The provider's safety system refused this request. Not billed, never retried or reworded: the case goes to
    the deterministic fallback and the run continues."""


SAFETY_REFUSAL = "model request flagged by safety system"
# Only this confirmed refusal message counts; every other 400 keeps the fatal path.
_SAFETY_RE = re.compile(r"flagged by our safety system", re.I)


class LLMUnavailable(RuntimeError):
    """Retries exhausted for one call; the case falls back, the run continues."""


# ================================================================ spend ledger
class _FileLock:
    def __init__(self, path: Path, timeout: float = 30.0):
        self.path, self.timeout = path, timeout

    def __enter__(self):
        deadline = time.monotonic() + self.timeout
        while True:
            try:
                self.fd = os.open(self.path, os.O_CREAT | os.O_EXCL | os.O_WRONLY)
                os.write(self.fd, str(os.getpid()).encode())
                return self
            except FileExistsError:
                try:
                    if time.time() - self.path.stat().st_mtime > 60:  # stale lock from a dead process
                        self.path.unlink(missing_ok=True)
                        continue
                except FileNotFoundError:
                    continue
                if time.monotonic() > deadline:
                    raise TimeoutError(f"could not lock {self.path}")
                time.sleep(0.01)

    def __exit__(self, *exc):
        os.close(self.fd)
        self.path.unlink(missing_ok=True)


class SpendLedger:
    _thread_lock = threading.Lock()

    def __init__(self, path: Path = SPEND_LEDGER, hard_stop: float | None = None):
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.lock_path = self.path.with_suffix(".lock")
        self.hard_stop = hard_stop_usd() if hard_stop is None else min(hard_stop, HARD_STOP_USD)

    def _read(self) -> tuple[float, dict[str, dict]]:
        settled, open_res = 0.0, {}
        if self.path.exists():
            for line in self.path.read_text(encoding="utf-8").splitlines():
                if not line.strip():
                    continue
                rec = json.loads(line)
                kind = rec["kind"]
                if kind == "reserve":
                    open_res[rec["id"]] = rec
                elif kind in ("settle", "release"):
                    open_res.pop(rec["id"], None)
                    settled += rec.get("usd", 0.0)
        now = time.time()
        for rid, rec in list(open_res.items()):
            if now - rec["ts"] > STALE_RESERVATION_S:
                settled += rec["usd"]          # conservative: assume a crashed call was billed in full
                open_res.pop(rid)
        return settled, open_res

    def _append(self, rec: dict) -> None:
        with self.path.open("a", encoding="utf-8") as fh:
            fh.write(json.dumps(rec) + "\n")
            fh.flush()
            os.fsync(fh.fileno())

    def committed(self) -> float:
        with self._thread_lock, _FileLock(self.lock_path):
            settled, open_res = self._read()
        return settled + sum(r["usd"] for r in open_res.values())

    def reserve(self, usd: float, meta: dict) -> str:
        with self._thread_lock, _FileLock(self.lock_path):
            settled, open_res = self._read()
            committed = settled + sum(r["usd"] for r in open_res.values())
            if committed + usd > self.hard_stop + 1e-9:
                raise BudgetExceeded(f"reserving ${usd:.4f} would exceed the ${self.hard_stop:.2f} hard stop "
                                     f"(committed ${committed:.4f})")
            rid = uuid.uuid4().hex
            self._append({"kind": "reserve", "id": rid, "usd": usd, "ts": time.time(), **meta})
            return rid

    def settle(self, rid: str, usd: float, meta: dict) -> None:
        with self._thread_lock, _FileLock(self.lock_path):
            self._append({"kind": "settle", "id": rid, "usd": usd, "ts": time.time(), **meta})

    def release(self, rid: str, meta: dict) -> None:
        with self._thread_lock, _FileLock(self.lock_path):
            self._append({"kind": "release", "id": rid, "usd": 0.0, "ts": time.time(), **meta})


# ================================================================= usage log
class UsageLog:
    def __init__(self, path: Path):
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self._lock = threading.Lock()

    def write(self, rec: dict) -> None:
        with self._lock, self.path.open("a", encoding="utf-8") as fh:
            fh.write(json.dumps(rec) + "\n")


# ==================================================================== client
@dataclass
class Completion:
    message: dict[str, Any]                 # assistant message to append to the history
    tool_calls: list[dict[str, Any]]        # [{"id", "name", "arguments"}]
    input_tokens: int
    cached_tokens: int
    output_tokens: int
    cost_usd: float
    reasoning_tokens: int = 0
    finish_reason: str | None = None


def cost_usd(model: str, input_tokens: int, cached: int, output: int) -> float:
    p_in, p_cached, p_out = PRICES[model]
    return ((input_tokens - cached) * p_in + cached * p_cached + output * p_out) / 1_000_000


# Planning assumption per case (PLAN_orchestrator.md section 8): ~10k input tokens (~60% cached), ~1.2k output.
# Used for PROJECTIONS only (pre-run checks, the projected section of usage_report.md); never reported as spend.
EST_INPUT, EST_CACHED, EST_OUTPUT = 10_000, 6_000, 1_200


def projected_cost(model: str, n_cases: int) -> float:
    return cost_usd(model, EST_INPUT, EST_CACHED, EST_OUTPUT) * n_cases


def estimate_tokens(obj: Any) -> int:
    return max(1, len(json.dumps(obj, ensure_ascii=False)) // 4 + 50)


def openai_transport() -> Callable[..., Any]:
    """Real transport. Imports openai and reads the key only here."""
    import openai  # noqa: PLC0415

    key = os.environ.get("OPENAI_API_KEY")
    if not key:
        raise LLMFatal("OPENAI_API_KEY is not set")
    client = openai.OpenAI(api_key=key, timeout=90.0, max_retries=0)

    def call(**kwargs):
        return client.chat.completions.create(**kwargs)

    call.errors = openai  # type: ignore[attr-defined]
    return call


def _classify(exc: Exception) -> str:
    """rate_limit | transient | safety | fatal, by exception class name (works for the SDK and test stubs)."""
    name = type(exc).__name__
    if name == "RateLimitError":
        return "rate_limit"
    if name in ("APITimeoutError", "APIConnectionError", "InternalServerError", "TimeoutError"):
        return "transient"
    if name == "BadRequestError" and _SAFETY_RE.search(str(exc)):
        return "safety"
    if name in ("AuthenticationError", "PermissionDeniedError", "NotFoundError", "BadRequestError",
                "UnprocessableEntityError"):
        return "fatal"
    return "transient"


class LLMClient:
    def __init__(self, model: str, usage: UsageLog, spend: SpendLedger | None = None,
                 transport: Callable[..., Any] | None = None, max_output_tokens: int = 1500,
                 max_attempts: int = 5, base_backoff_s: float = 2.0, sleep: Callable[[float], None] = time.sleep):
        if model not in PRICES:
            raise LLMFatal(f"no price configured for model {model!r}; refusing to call it")
        self.model, self.usage = model, usage
        self.spend = spend or SpendLedger()
        self._transport = transport
        self.max_output_tokens = max_output_tokens
        self.max_attempts, self.base_backoff_s, self.sleep = max_attempts, base_backoff_s, sleep
        self._init_lock = threading.Lock()

    @property
    def transport(self) -> Callable[..., Any]:
        with self._init_lock:
            if self._transport is None:
                self._transport = openai_transport()
        return self._transport

    def complete(self, messages: list[dict], tools: list[dict], case_id: str, attempt_tag: str = "",
                 tool_choice: Any = None) -> Completion:
        est_in = estimate_tokens(messages) + estimate_tokens(tools)
        kwargs: dict[str, Any] = {"messages": messages}
        if tools:
            kwargs["tools"] = tools
            kwargs["parallel_tool_calls"] = True
            if tool_choice is not None:
                kwargs["tool_choice"] = tool_choice
            if self.model in TOOL_REASONING_EFFORT:
                kwargs["reasoning_effort"] = TOOL_REASONING_EFFORT[self.model]
        return self._invoke(kwargs, est_in, self.max_output_tokens, case_id, attempt_tag)

    def request(self, messages: list[dict], case_id: str, attempt_tag: str = "", *,
                response_format: dict | None = None, tools: list[dict] | None = None,
                tool_choice: Any = None, max_output_tokens: int | None = None,
                est_input_tokens: int | None = None, reasoning_effort: str | None = None) -> Completion:
        """One metered call for non-agent work (precompute, capability checks): same reservation,
        settlement, usage log and retry rules as complete(). Image parts are allowed in messages;
        pass est_input_tokens so base64 payloads do not inflate the reservation."""
        kwargs: dict[str, Any] = {"messages": messages}
        if response_format is not None:
            kwargs["response_format"] = response_format
        if tools:
            kwargs["tools"] = tools
            if tool_choice is not None:
                kwargs["tool_choice"] = tool_choice
        if reasoning_effort is None and tools and self.model in TOOL_REASONING_EFFORT:
            reasoning_effort = TOOL_REASONING_EFFORT[self.model]
        if reasoning_effort is not None:
            kwargs["reasoning_effort"] = reasoning_effort
        est_in = est_input_tokens if est_input_tokens is not None else estimate_tokens(messages)
        return self._invoke(kwargs, est_in, max_output_tokens or self.max_output_tokens, case_id, attempt_tag)

    def _invoke(self, call_kwargs: dict[str, Any], est_in: int, max_out: int, case_id: str,
                attempt_tag: str) -> Completion:
        reserve_usd = cost_usd(self.model, est_in, 0, max_out) * 1.25  # margin for estimate error
        for attempt in range(1, self.max_attempts + 1):
            rid = self.spend.reserve(reserve_usd, {"model": self.model, "case_id": case_id})
            t0 = time.monotonic()
            base = {"ts": time.time(), "model": self.model, "case_id": case_id, "attempt": attempt,
                    "tag": attempt_tag, "reserved_usd": round(reserve_usd, 6)}
            try:
                resp = self.transport(model=self.model, max_completion_tokens=max_out,
                                      prompt_cache_key=f"campaign-agent-{self.model}", **call_kwargs)
            except Exception as exc:  # classified below; nothing here is swallowed silently
                kind = _classify(exc)
                msg = scrub(f"{type(exc).__name__}: {exc}")[:300]
                if kind == "rate_limit":   # not billed: release the reservation, but log the attempt
                    self.spend.release(rid, {"case_id": case_id, "reason": "rate_limit"})
                    self.usage.write(base | {"status": "rate_limited", "billed": False, "input_tokens": 0,
                                             "cached_tokens": 0, "output_tokens": 0, "cost_usd": 0.0,
                                             "error": msg, "latency_s": round(time.monotonic() - t0, 2)})
                elif kind == "safety":   # not billed; the refused request is not sent again
                    self.spend.release(rid, {"case_id": case_id, "reason": "safety_refusal"})
                    self.usage.write(base | {"status": "safety_refused", "billed": False, "input_tokens": 0,
                                             "cached_tokens": 0, "output_tokens": 0, "cost_usd": 0.0, "error": msg})
                    raise LLMSafetyRefusal(msg) from None
                elif kind == "fatal":
                    self.spend.release(rid, {"case_id": case_id, "reason": "fatal"})
                    self.usage.write(base | {"status": "fatal_error", "billed": False, "input_tokens": 0,
                                             "cached_tokens": 0, "output_tokens": 0, "cost_usd": 0.0, "error": msg})
                    raise LLMFatal(msg) from None
                else:  # may have been billed for input: count the estimated input cost, conservatively
                    est = cost_usd(self.model, est_in, 0, 0)
                    self.spend.settle(rid, est, {"case_id": case_id, "reason": "transient_error_estimated"})
                    self.usage.write(base | {"status": "error", "billed": True, "estimated": True,
                                             "input_tokens": est_in, "cached_tokens": 0, "output_tokens": 0,
                                             "cost_usd": round(est, 6), "error": msg,
                                             "latency_s": round(time.monotonic() - t0, 2)})
                if attempt == self.max_attempts:
                    raise LLMUnavailable(f"{case_id}: {self.max_attempts} attempts failed; last: {msg}") from None
                delay = self.base_backoff_s * (2 ** (attempt - 1)) * (1 + random.random())
                self.sleep(min(delay, 60.0))
                continue
            comp = self._parse(resp)
            self.spend.settle(rid, comp.cost_usd, {"case_id": case_id})
            self.usage.write(base | {"status": "ok", "billed": True, "estimated": False,
                                     "input_tokens": comp.input_tokens, "cached_tokens": comp.cached_tokens,
                                     "output_tokens": comp.output_tokens, "reasoning_tokens": comp.reasoning_tokens,
                                     "finish_reason": comp.finish_reason, "cost_usd": round(comp.cost_usd, 6),
                                     "latency_s": round(time.monotonic() - t0, 2)})
            return comp
        raise LLMUnavailable(f"{case_id}: no attempts made")  # pragma: no cover

    def _parse(self, resp: Any) -> Completion:
        choice = _g(resp, "choices")[0]
        msg = _g(choice, "message")
        calls = []
        for tc in _g(msg, "tool_calls") or []:
            fn = _g(tc, "function")
            calls.append({"id": _g(tc, "id"), "name": _g(fn, "name"), "arguments": _g(fn, "arguments") or "{}"})
        message: dict[str, Any] = {"role": "assistant", "content": _g(msg, "content")}
        if calls:
            message["tool_calls"] = [{"id": c["id"], "type": "function",
                                      "function": {"name": c["name"], "arguments": c["arguments"]}} for c in calls]
        usage = _g(resp, "usage") or {}
        details = _g(usage, "prompt_tokens_details") or {}
        inp, out = int(_g(usage, "prompt_tokens", 0) or 0), int(_g(usage, "completion_tokens", 0) or 0)
        cached = int(_g(details, "cached_tokens", 0) or 0)
        out_details = _g(usage, "completion_tokens_details") or {}
        comp = Completion(message, calls, inp, cached, out, cost_usd(self.model, inp, cached, out))
        comp.reasoning_tokens = int(_g(out_details, "reasoning_tokens", 0) or 0)
        comp.finish_reason = _g(choice, "finish_reason")
        return comp


def _g(obj: Any, key: str, default: Any = None) -> Any:
    """Read a field from an SDK object or a plain dict (test stubs)."""
    if isinstance(obj, dict):
        return obj.get(key, default)
    return getattr(obj, key, default)

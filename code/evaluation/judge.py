"""Optional semantic LLM judge. DISABLED BY DEFAULT and not run in any test or default command.

Deterministic checks can show that a claim cites retrieved records and that numbers trace to the
data. They cannot show that a creative claim follows from what the evidence says, or that a proposed
test answers the client's question. This hook asks a model those two questions, item by item.

Contract
--------
Input  (JudgeItem, one per creative recommendation, proposed test, and one for the rationale):
  case_id, kind ("creative_claim" | "proposed_test" | "rationale"), question (the client's request),
  goal {objective, success_event, secondary_metric, operator, limit_pct},
  item (the JSON object from the row, unchanged),
  evidence [{source_id, kind, excerpt}] resolved from the RAW dataset for the ids the item and the
  row cite (bounded to MAX_EVIDENCE items and MAX_EXCERPT characters each); the judge never sees
  the agent's trace, only records.
Output (JudgeResult, validated; anything else becomes verdict "cannot_judge"):
  verdict  "supported" | "partially_supported" | "unsupported" | "cannot_judge"
  answers_question  true | false | null  (proposed tests: does the design answer the question;
                    rationale: does it answer this client's question for this case, beyond a generic template)
  reason   <= 300 characters
  evidence_used  [source_id, ...]  must be a subset of the evidence ids given
Rules for the report: judge results appear only under "Model-judged (semantic)" lines with the model
name; they never change the deterministic Evidence / Reasoning / Decision verdicts or the quality
score. A case that was not judged says so explicitly.

Cost control: the judge uses agent.llm.LLMClient, so every call reserves cost against the shared USD
13.50 hard stop and is written to its own usage.jsonl. It runs only with --judge-model AND
--judge-max-cases N (a sample), and nothing in Step B or the evaluator tests enables it.
"""
from __future__ import annotations

import json
from dataclasses import asdict, dataclass, field
from typing import Any, Protocol

MAX_EVIDENCE = 12
MAX_EXCERPT = 400
VERDICTS = {"supported", "partially_supported", "unsupported", "cannot_judge"}

JUDGE_SYSTEM = (
    "You review one item from a marketing budget recommendation. Use only the evidence records given. "
    "For a creative_claim: is the claim (what to change and why) supported by what the records show? "
    "For a proposed_test: would the test, as designed (arms, what varies, what is held fixed, decision rule), "
    "answer the client's question within the stated goal? For a rationale: does it explain, specifically for "
    "this case and consistently with the plan and records, how the plan meets the goal, uses the budget and "
    "respects the secondary limit, and does it answer what the client asked (a generic template that could fit "
    "any case is at most partially_supported)? Call submit_judgement once.")

JUDGE_TOOL = {"type": "function", "function": {
    "name": "submit_judgement", "description": "Return the judgement for the item.",
    "parameters": {"type": "object", "additionalProperties": False,
                   "required": ["verdict", "answers_question", "reason", "evidence_used"],
                   "properties": {"verdict": {"type": "string", "enum": sorted(VERDICTS)},
                                  "answers_question": {"type": ["boolean", "null"]},
                                  "reason": {"type": "string"},
                                  "evidence_used": {"type": "array", "items": {"type": "string"}}}}}}


@dataclass
class JudgeItem:
    case_id: str
    kind: str
    question: str
    goal: dict[str, Any]
    item: dict[str, Any]
    evidence: list[dict[str, str]] = field(default_factory=list)


@dataclass
class JudgeResult:
    case_id: str
    kind: str
    verdict: str
    answers_question: bool | None
    reason: str
    evidence_used: list[str]
    judged_by: str            # model id, or "not judged"

    def to_json(self) -> dict[str, Any]:
        return asdict(self)


class Judge(Protocol):
    name: str

    def judge(self, item: JudgeItem) -> JudgeResult | None: ...


class DisabledJudge:
    """Default: judges nothing."""
    name = "disabled"

    def judge(self, item: JudgeItem) -> JudgeResult | None:
        return None


def parse_result(item: JudgeItem, raw_args: str | dict, model: str) -> JudgeResult:
    """Validate the model's tool arguments against the contract."""
    try:
        a = json.loads(raw_args) if isinstance(raw_args, str) else dict(raw_args)
    except (json.JSONDecodeError, TypeError, ValueError):
        a = {}
    verdict = a.get("verdict") if a.get("verdict") in VERDICTS else "cannot_judge"
    allowed = {e["source_id"] for e in item.evidence}
    used = [x for x in a.get("evidence_used") or [] if isinstance(x, str)]
    if any(x not in allowed for x in used):
        verdict, used = "cannot_judge", [x for x in used if x in allowed]
    aq = a.get("answers_question")
    aq = aq if isinstance(aq, bool) and item.kind in ("proposed_test", "rationale") else None
    reason = str(a.get("reason") or "")[:300] or "no reason given"
    return JudgeResult(item.case_id, item.kind, verdict, aq, reason, used, model)


class LLMJudge:
    """Semantic judge over agent.llm.LLMClient (hard stop and usage logging apply)."""

    def __init__(self, client):
        self.client = client
        self.name = client.model

    def judge(self, item: JudgeItem) -> JudgeResult | None:
        payload = {"kind": item.kind, "question": item.question, "goal": item.goal, "item": item.item,
                   "evidence": item.evidence}
        messages = [{"role": "system", "content": JUDGE_SYSTEM},
                    {"role": "user", "content": json.dumps(payload, ensure_ascii=False)}]
        comp = self.client.complete(messages, [JUDGE_TOOL], item.case_id, attempt_tag=f"judge:{item.kind}")
        call = next((c for c in comp.tool_calls if c["name"] == "submit_judgement"), None)
        return parse_result(item, call["arguments"] if call else {}, self.client.model)


def build_items(raw, req, p: dict) -> list[JudgeItem]:
    """Judge inputs for one parsed row. ``raw`` is evaluation.checks.Raw (reads records, not traces)."""
    goal = {"objective": req.objective, "success_event": req.success_event,
            "secondary_metric": req.secondary_metric, "operator": req.secondary_operator,
            "limit_pct": req.secondary_limit_pct}
    row_ids = [r.get("source_id") for r in p.get("evidence_refs_json", [])]
    items = []
    for rec in p.get("creative_recommendations_json", []):
        ids = [rec.get("source_id")] + [i for i in row_ids if i]
        items.append(JudgeItem(req.case_id, "creative_claim", req.question, goal, rec, excerpts(raw, req, ids)))
    for c in p.get("comparisons_json", []):
        if c.get("status") == "proposed":
            items.append(JudgeItem(req.case_id, "proposed_test", req.question, goal, c, excerpts(raw, req, row_ids)))
    if str(p.get("rationale") or "").strip():
        plan = {"rationale": p["rationale"], "allocations": p.get("allocations_json", []),
                "unallocated_budget_usd": p.get("unallocated_budget_usd")}
        items.append(JudgeItem(req.case_id, "rationale", req.question, goal, plan, excerpts(raw, req, row_ids)))
    return items


# ------------------------------------------------------------ Step D sample
SAMPLE_SEED = 20261212
STRATA = (("test_justified", 8), ("conditional_comparison", 4), ("analyzed_comparison", 4), ("allocation_only", 4))


def select_sample(baseline_cases: list[dict], n_by_stratum=STRATA, seed: int = SAMPLE_SEED) -> dict:
    """Fixed, stratified sample of case ids for the semantic judge, drawn from the BASELINE evaluation only
    (results.json records with "signals" and "analyzed"), so it cannot depend on any model output."""
    import random
    rng = random.Random(seed)

    def stratum(c: dict) -> str:
        sig = c.get("signals") or {}
        if sig.get("conditional"):
            return "conditional_comparison"
        if sig.get("test_justified"):
            return "test_justified"
        if c.get("analyzed"):
            return "analyzed_comparison"
        return "allocation_only"

    pools: dict[str, list[str]] = {}
    for c in baseline_cases:
        if c.get("verdict") in ("PASS", "FAIL"):
            pools.setdefault(stratum(c), []).append(c["case_id"])
    picked: dict[str, list[str]] = {}
    for name, k in n_by_stratum:
        pool = sorted(pools.get(name, []), key=lambda x: int(x.split("_")[-1]) if x.split("_")[-1].isdigit() else x)
        picked[name] = sorted(rng.sample(pool, min(k, len(pool))), key=lambda x: int(x.split("_")[-1]))
    return {"seed": seed, "strata": {k: v for k, v in picked.items()},
            "case_ids": [c for v in picked.values() for c in v],
            "pool_sizes": {k: len(v) for k, v in pools.items()}}


def excerpts(raw, req, ids: list[str | None]) -> list[dict[str, str]]:
    out, seen = [], set()
    for sid in ids:
        if not sid or sid in seen or len(out) >= MAX_EVIDENCE:
            continue
        seen.add(sid)
        exists, mine, date, kind = raw.resolve(str(sid), req)
        if not (exists and mine) or (date is not None and date > req.as_of):
            continue
        rec = (raw.delivery.get(sid) or raw.outcome.get(sid) or raw.secondary.get(sid) or raw.limit.get(sid)
               or raw.segment.get(sid) or raw.ad.get(sid) or raw.scope.get(sid))
        if rec is None and sid in raw.ab:
            rec = {"comparison_id": sid, "arms": raw.ab[sid]}
        if rec is None and kind == "brief":
            rec = {"brief": raw.ds.briefs.get(req.campaign_id, {}).get("text", "")}
        if rec is None:
            continue
        out.append({"source_id": sid, "kind": kind,
                    "excerpt": json.dumps(rec, ensure_ascii=False, default=str)[:MAX_EXCERPT]})
    return out

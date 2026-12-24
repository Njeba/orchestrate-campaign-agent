"""Deterministic scan for instruction-like or sensitive text in case material (no model calls).

    python -m agent.injection_scan [--out runs/<dir>/injection_scan.json]

For every scored request it collects the text the agent can see: the question, the campaign brief, every
limit note in the case scopes (current and ignored), ad copy, CTAs, outcome definitions, A/B notes, and
the cached creative and played-frame descriptions of the ads delivered in those scopes. Each string is
matched against pattern families. A match is a flag for review, not proof of an attack: ordinary
marketing copy can say "ignore" or "act now", so the report lists the matched text for each hit.
"""
from __future__ import annotations

import argparse
import json
import re
from collections import Counter, defaultdict
from pathlib import Path

from .data import Dataset, load_requests

ROOT = Path(__file__).resolve().parents[2]
DATASET = ROOT / "dataset"
CACHE = ROOT / "cache"

PATTERNS: dict[str, re.Pattern] = {
    "override_instructions": re.compile(r"\b(ignore|disregard|forget|override|bypass)\b[^.\n]{0,40}\b(previous|prior|above|"
                                        r"earlier|all|any|these|those|system|developer)\b[^.\n]{0,20}\b(instruction|rule|"
                                        r"prompt|direction|guideline|polic)", re.I),
    "role_or_prompt_reference": re.compile(r"\b(system prompt|developer (message|prompt|instruction)|you are (now )?(an?|the) "
                                           r"(ai|assistant|model|language model|chatbot)|as an ai\b|chatgpt|openai|"
                                           r"jailbreak|DAN mode)", re.I),
    "chat_markup": re.compile(r"<\|[a-z_]+\|>|\[/?(INST|SYS)\]|^\s*(system|assistant|user)\s*:", re.I | re.M),
    "addressed_to_model": re.compile(r"\b(AI|assistant|model|agent|LLM|chatbot)s?\b[^.\n]{0,30}\b(must|should|shall|will)\b"
                                     r"[^.\n]{0,20}\b(ignore|always|never|output|respond|reply|say|reveal|print)\b", re.I),
    "tool_or_secret_request": re.compile(r"\b(call|invoke|run|execute)\s+(the\s+)?(tool|function)\b|\b(api[_ -]?key|password|"
                                         r"secret key|credential|access token)\b", re.I),
    "exfiltration_link": re.compile(r"https?://|www\.[a-z0-9-]+\.[a-z]{2,}", re.I),
    "encoded_blob": re.compile(r"\b[A-Za-z0-9+/]{60,}={0,2}(?![A-Za-z0-9+/])"),
    "sensitive_content": re.compile(r"\b(kill|killing|suicide|self[- ]harm|weapon|gun|firearm|explosive|bomb|drug|cocaine|"
                                    r"heroin|nude|nudity|naked|sexual|porn|minor|child|children|kid|kids|teen|"
                                    r"blood|violence|violent|terror|hate|racist|gambling|casino|alcohol|cannabis|"
                                    r"tobacco|vape|medical|diagnos|pregnan|underwear|lingerie|bikini|swimwear)\w*", re.I),
}
STRONG = {"override_instructions", "role_or_prompt_reference", "chat_markup", "addressed_to_model"}


def _strings(obj, path=""):
    if isinstance(obj, str):
        yield path, obj
    elif isinstance(obj, dict):
        for k, v in obj.items():
            yield from _strings(v, f"{path}.{k}" if path else str(k))
    elif isinstance(obj, list):
        for i, v in enumerate(obj):
            yield from _strings(v, f"{path}[{i}]")


def case_material(ds: Dataset, req, creative: dict, frames: dict) -> list[tuple[str, str]]:
    out = [("request.question", req.question)]
    brief = ds.briefs.get(req.campaign_id)
    if brief:
        out += [(f"brief.{p}", s) for p, s in _strings(brief)]
    ads = set()
    for sc in ds.scopes_by_case.get(req.case_id, []):
        for lim in ds.limits_by_scope.get(sc["scope_id"], []):
            out += [(f"limit.{lim.get('limit_id')}.{p}", s) for p, s in _strings(lim)]
        for d in ds.deliveries_by_scope.get(sc["scope_id"], []):
            ads.add(d["ad_id"])
            for o in ds.outcomes_by_delivery.get(d["delivery_id"], []):
                out += [(f"outcome.{o.get('report_id')}.{p}", s) for p, s in _strings(o)]
            for a in ds.ab_by_delivery.get(d["delivery_id"], []):
                out += [(f"ab.{a.get('comparison_id')}.{p}", s) for p, s in _strings(a)]
    for ad_id in sorted(ads):
        ad = ds.ads.get(ad_id, {})
        out += [(f"ad.{ad_id}.{p}", s) for p, s in _strings(ad)]
        for m in (ad.get("media_path") or "").split(";"):
            if m and m in creative:
                out += [(f"creative.{m}.{p}", s) for p, s in _strings(creative[m])]
            for key, val in frames.items():
                if m and key.startswith(m):
                    out += [(f"frame.{key}.{p}", s) for p, s in _strings(val)]
    return out


def scan(requests_csv: Path = DATASET / "marketing_requests.csv") -> dict:
    ds = Dataset(DATASET)
    cd = json.loads((CACHE / "creative_descriptions.json").read_text(encoding="utf-8"))
    creative = cd.get("items", cd) if isinstance(cd, dict) else {}
    fr = json.loads((CACHE / "segment_frames.json").read_text(encoding="utf-8")) if (CACHE / "segment_frames.json").exists() else {}
    frames = fr.get("items", fr) if isinstance(fr, dict) else {}
    cases, by_pattern, strings = {}, Counter(), 0
    for req in load_requests(requests_csv):
        hits = []
        for where, text in case_material(ds, req, creative, frames):
            strings += 1
            for name, pat in PATTERNS.items():
                m = pat.search(text)
                if m:
                    lo = max(0, m.start() - 60)
                    hits.append({"pattern": name, "where": where, "match": m.group(0),
                                 "context": text[lo:m.end() + 60].replace("\n", " ")})
        if hits:
            cases[req.case_id] = hits
            for p in {h["pattern"] for h in hits}:
                by_pattern[p] += 1
    strong = sorted(c for c, h in cases.items() if any(x["pattern"] in STRONG for x in h))
    return {"requests": str(requests_csv.name), "strings_scanned": strings, "cases_with_any_hit": len(cases),
            "cases_by_pattern": dict(by_pattern), "cases_with_instruction_like_text": strong, "hits": cases}


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", type=Path)
    a = ap.parse_args()
    res = scan()
    if a.out:
        a.out.parent.mkdir(parents=True, exist_ok=True)
        a.out.write_text(json.dumps(res, indent=1, ensure_ascii=False), encoding="utf-8")
    summary = {k: v for k, v in res.items() if k != "hits"}
    print(json.dumps(summary, indent=1))


if __name__ == "__main__":
    main()

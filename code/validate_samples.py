"""Compare the deterministic layer against the 37 worked sample plans.

Usage: python code/validate_samples.py [-v] [--via-tools] [case_id ...]

--via-tools builds each row the way the run does without a model: tools fill the
case ledger, the deterministic fallback writes the row, and the verifier gates it.

Checks per sample case:
  * allocations (ad, scope, amount) match exactly
  * unallocated budget matches
  * every expected decision metric value (primary/secondary value, status,
    meets_limit) matches our calculation for the same (ad, scope)
No model calls are made.
"""
from __future__ import annotations

import argparse
import csv
import json
import logging
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from agent.allocator import allocate  # noqa: E402
from agent.config import DATASET_DIR, setup_logging  # noqa: E402
from agent.data import Dataset, load_requests  # noqa: E402

log = logging.getLogger("validate")


def _alloc_set(items):
    return {(a["ad_variant_id"], a["scope"]["scope_id"], round(float(a["allocation_usd"]), 2)) for a in items}


def _close(a, b, tol=0.005):  # exact to the cent: a looser tolerance once hid a rounding-mode bug
    if a is None or b is None:
        return a is None and b is None
    return abs(float(a) - float(b)) <= tol


def compare_case(ds, req, expected) -> dict:
    res = allocate(ds, req)
    got_alloc = _alloc_set([a.to_json() for a in res.allocations])
    exp_alloc = _alloc_set(json.loads(expected["allocations_json"]))
    exp_unalloc = float(expected["unallocated_budget_usd"])
    ours = {(c.ad_id, c.scope_id): c.to_decision_metric() for c in res.candidates()}
    metric_issues = []
    for m in json.loads(expected["decision_metrics_json"]):
        key = (m.get("ad_variant_id"), m.get("scope", {}).get("scope_id"))
        mine = ours.get(key)
        if mine is None:
            metric_issues.append(f"{key}: not computed")
            continue
        for part in ("primary", "secondary"):
            e, g = m.get(part) or {}, mine[part]
            if "value" in e and not _close(e.get("value"), g.get("value")):
                metric_issues.append(f"{key} {part} value exp={e.get('value')} got={g.get('value')}")
            if e.get("status") and e.get("status") != g.get("status"):
                metric_issues.append(f"{key} {part} status exp={e['status']} got={g['status']}")
        es = m.get("secondary") or {}
        if "meets_limit" in es and es["meets_limit"] != mine["secondary"]["meets_limit"]:
            metric_issues.append(f"{key} meets_limit exp={es['meets_limit']} got={mine['secondary']['meets_limit']}")
        if "qualifying_outcomes" in m and m["qualifying_outcomes"] != mine["qualifying_outcomes"]:
            metric_issues.append(f"{key} outcomes exp={m['qualifying_outcomes']} got={mine['qualifying_outcomes']}")
    return {
        "case_id": req.case_id,
        "alloc_ok": got_alloc == exp_alloc,
        "unalloc_ok": _close(res.unallocated, exp_unalloc),
        "metrics_ok": not metric_issues,
        "got": sorted(got_alloc), "exp": sorted(exp_alloc),
        "got_unalloc": res.unallocated, "exp_unalloc": exp_unalloc,
        "metric_issues": metric_issues, "notes": res.notes,
    }


def via_tools_case(ds, req, expected) -> dict:
    from agent.fallback import fallback_row
    from agent.tools import CaseContext
    from agent.verifier import verify
    ctx = CaseContext(ds, req)
    row = fallback_row(ctx, "sample validation")
    errors = verify(row, ctx)
    got = _alloc_set(json.loads(row["allocations_json"]))
    exp = _alloc_set(json.loads(expected["allocations_json"]))
    return {"case_id": req.case_id, "alloc_ok": got == exp,
            "unalloc_ok": _close(float(row["unallocated_budget_usd"]), float(expected["unallocated_budget_usd"])),
            "verifier_ok": not errors, "errors": [str(e) for e in errors], "got": sorted(got), "exp": sorted(exp)}


def main_via_tools(ds, reqs, expected, ids) -> int:
    totals = {"alloc_ok": 0, "unalloc_ok": 0, "verifier_ok": 0}
    for cid in ids:
        try:
            out = via_tools_case(ds, reqs[cid], expected[cid])
        except Exception:
            log.exception("%s: via-tools validation crashed", cid)
            continue
        for k in totals:
            totals[k] += out[k]
        ok = all(out[k] for k in totals)
        print(f"{'OK ' if ok else 'DIFF'} {cid} alloc={out['alloc_ok']} unalloc={out['unalloc_ok']} verifier={out['verifier_ok']}")
        if not out["alloc_ok"]:
            print(f"     exp {out['exp']}\n     got {out['got']}")
        for e in out["errors"][:6]:
            print(f"     verifier: {e}")
    n = len(ids)
    print(f"\nvia tools: allocations {totals['alloc_ok']}/{n}  unallocated {totals['unalloc_ok']}/{n}  "
          f"verifier pass {totals['verifier_ok']}/{n}")
    return 0 if all(v == n for v in totals.values()) else 1


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("cases", nargs="*")
    ap.add_argument("-v", "--verbose", action="store_true")
    ap.add_argument("--via-tools", action="store_true", help="build rows through tools + fallback + verifier")
    args = ap.parse_args(argv)
    setup_logging("DEBUG" if args.verbose else "WARNING")
    ds = Dataset(DATASET_DIR)
    reqs = {r.case_id: r for r in load_requests(DATASET_DIR / "sample_marketing_requests.csv")}
    with (DATASET_DIR / "sample_output.csv").open(encoding="utf-8", newline="") as fh:
        expected = {r["case_id"]: r for r in csv.DictReader(fh)}
    ids = args.cases or list(reqs)
    if args.via_tools:
        return main_via_tools(ds, reqs, expected, ids)
    totals = {"alloc_ok": 0, "unalloc_ok": 0, "metrics_ok": 0}
    for cid in ids:
        try:
            out = compare_case(ds, reqs[cid], expected[cid])
        except Exception:  # keep validating other cases
            log.exception("%s: validation crashed", cid)
            continue
        for k in totals:
            totals[k] += out[k]
        flag = "OK " if out["alloc_ok"] and out["unalloc_ok"] and out["metrics_ok"] else "DIFF"
        print(f"{flag} {cid} alloc={out['alloc_ok']} unalloc={out['unalloc_ok']} metrics={out['metrics_ok']}")
        if flag == "DIFF" or args.verbose:
            if not out["alloc_ok"] or not out["unalloc_ok"]:
                print(f"     exp {out['exp']} unalloc={out['exp_unalloc']}")
                print(f"     got {out['got']} unalloc={out['got_unalloc']}")
            for issue in out["metric_issues"][:8]:
                print(f"     metric: {issue}")
            for note in out["notes"]:
                print(f"     note: {note}")
    n = len(ids)
    print(f"\nallocations {totals['alloc_ok']}/{n}  unallocated {totals['unalloc_ok']}/{n}  "
          f"metrics {totals['metrics_ok']}/{n}")
    return 0 if all(v == n for v in totals.values()) else 1


if __name__ == "__main__":
    sys.exit(main())

"""Run the Z3 verifier on the same 500 IRs under each tolerance policy and record every verdict change.

Policies (scripts/verify_ir_with_z3 (Updated).py):
  ir                  tolerance written in the IR by the model (original behaviour)
  precision           half a unit in the claim's last displayed digit (default)
  precision_truncate  one unit in the last digit (also accepts truncated claims)

Usage
  python -m src.experiments.run_tolerance_policy [--irs results/finqa500_ir_inputs.jsonl]
Writes results/tolerance_policy/{per_case.csv, transitions.csv, summary.json, TOLERANCE_POLICY.md}.
"""
from __future__ import annotations

import argparse, csv, importlib.util, json
from collections import Counter
from decimal import Decimal
from pathlib import Path

VERIFIER = "scripts/verify_ir_with_z3 (Updated).py"
POLICIES = ("ir", "precision", "precision_truncate")
OUT = Path("results/tolerance_policy")


def load_verifier(path=VERIFIER):
    spec = importlib.util.spec_from_file_location("z3_verifier", path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--irs", default="results/finqa500_ir_inputs.jsonl")
    ap.add_argument("--executor", default="results/ir_grounding/same500_cases.csv")
    ap.add_argument("--correctness", default="results/z3_review/per_case.csv")
    a = ap.parse_args()
    zv = load_verifier()
    OUT.mkdir(parents=True, exist_ok=True)
    recs = [json.loads(l, parse_float=Decimal) for l in open(a.irs, encoding="utf-8") if l.strip()]
    ex = {r["case_id"]: r for r in csv.DictReader(open(a.executor, encoding="utf-8"))} if Path(a.executor).exists() else {}
    corr = {r["case_id"]: r for r in csv.DictReader(open(a.correctness, encoding="utf-8"))} if Path(a.correctness).exists() else {}

    rows = []
    for r in recs:
        cid, ir = r["case_id"], r.get("ir")
        res = {p: zv.verify_ir_entry(ir, tolerance_policy=p) for p in POLICIES}
        ca = (ir or {}).get("claimed_answer") or {}
        rows.append({"case_id": cid, "claimed": str(ca.get("predicted_value", "")),
                     "ir_tolerance": str(ca.get("tolerance", "")),
                     "precision_tolerance": res["precision"].get("tolerance", ""),
                     **{f"z3_{p}": res[p]["status"] for p in POLICIES},
                     "executor": ex.get(cid, {}).get("execution", ""),
                     "computed": ex.get(cid, {}).get("computed", ""),
                     "ir_value_correct": corr.get(cid, {}).get("computed_correct", ""),
                     "claim_correct": corr.get(cid, {}).get("claim_correct", "")})
    with open(OUT / "per_case.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)

    counts = {p: dict(Counter(r[f"z3_{p}"] for r in rows)) for p in POLICIES}
    trans = [r for r in rows if len({r[f"z3_{p}"] for p in POLICIES}) > 1]
    with open(OUT / "transitions.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0])); w.writeheader(); w.writerows(trans)

    def moves(a_, b_):
        return dict(Counter(f"{r[f'z3_{a_}']} -> {r[f'z3_{b_}']}" for r in rows if r[f"z3_{a_}"] != r[f"z3_{b_}"]))

    def agree(p):   # Z3 vs Python executor (executor accepts rounded and truncated claims)
        ok = {"OK", "OK_ROUNDED_CLAIM"}
        return sum((r[f"z3_{p}"] == "PASS" and r["executor"] in ok) or (r[f"z3_{p}"] == "FAIL" and r["executor"] == "MISMATCH")
                   for r in rows)

    summary = {"n": len(rows), "counts": counts,
               "ir_to_precision": moves("ir", "precision"), "ir_to_precision_truncate": moves("ir", "precision_truncate"),
               "matching_verdicts_with_executor": {p: agree(p) for p in POLICIES},
               "ir_tolerance_values": dict(Counter(r["ir_tolerance"] for r in rows)),
               "changed_cases": {k: [r["case_id"] for r in rows if f"{r['z3_ir']} -> {r['z3_precision']}" == k]
                                 for k in moves("ir", "precision")}}
    (OUT / "summary.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    print(json.dumps({k: v for k, v in summary.items() if k != "ir_tolerance_values"}, indent=1))


if __name__ == "__main__":
    main()

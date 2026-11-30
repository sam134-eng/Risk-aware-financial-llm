"""Independent review of the Z3 IR verifier against the Python IR executor + evidence grounding.

Both tools see the same IRs (results/finqa500_ir_inputs.jsonl). For every case this records the Z3 verdict,
the executor's verdict, the grounding verdict, the claimed and computed values, and whether the IR's computed
value and the model's claimed value are correct against the adjudicated reference (30-case gold audit).
It also runs the verifier under three controlled variants that isolate mathematical issues:
  precision-aware tolerance, the adjudicated-reference mode, and IRs with no equations.

Usage
  python -m src.experiments.compare_z3_executor --z3 "scripts/verify_ir_with_z3 (Updated).py" \
      --irs results/finqa500_ir_inputs.jsonl --cases results/ir_grounding/same500_cases.csv \
      [--evidence-inputs manual_inputs.jsonl] --out results/z3_review
Writes per_case.csv, summary.json and REVIEW_TABLES.md under --out.
"""
from __future__ import annotations

import argparse, copy, csv, importlib.util, json
from collections import Counter
from decimal import Decimal
from pathlib import Path

from src.evaluation.answer_evaluator import evaluate
from src.experiments.report_pilot import text_gold_match

ADJ = "results/gold_audit/gold_adjudication_30.csv"


def load_verifier(path):
    spec = importlib.util.spec_from_file_location("z3_verifier_under_review", path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def decimals_of(v):
    s = repr(v) if isinstance(v, float) else str(v)
    if "e" in s.lower():
        return None
    return len(s.split(".")[1]) if "." in s else 0


def num(x):
    try:
        return Decimal(str(x))
    except Exception:
        return None


def reference(cid, case, adj):
    """(reference answer, excluded?) after the 30-case adjudication."""
    if cid in adj:
        v = adj[cid]["verdict"]
        if v in ("BOTH_WRONG", "AMBIGUOUS"):
            return None, True
        if v == "ANSWER_WRONG":
            return adj[cid]["value_from_evidence"], False
    return case.get("gold_answer"), False


def correct(value, ref, case):
    if value in (None, "") or ref in (None, ""):
        return None
    if "source_dataset" not in case:   # manual cases: free-text gold with several values
        return text_gold_match({"computed": str(value), "gold_answer": ref})
    r = evaluate(str(value), ref, question=case.get("question"))
    return None if r.outcome == "NOT_EVALUATED" else bool(r.lenient_correct)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--z3", required=True); ap.add_argument("--irs", required=True)
    ap.add_argument("--cases", required=True); ap.add_argument("--bench", default="data/combined_benchmark_500.json")
    ap.add_argument("--adjudication", default=ADJ); ap.add_argument("--out", default="results/z3_review")
    a = ap.parse_args()
    out = Path(a.out); out.mkdir(parents=True, exist_ok=True)
    zv = load_verifier(a.z3)
    # E5 compares the tools under the tolerance the model wrote into each IR; the deterministic policy is
    # evaluated separately (src/experiments/run_tolerance_policy.py).
    pol = {"tolerance_policy": "ir"} if "tolerance_policy" in zv.verify_ir_entry.__code__.co_varnames else {}
    irs = {json.loads(l)["case_id"]: json.loads(l)["ir"] for l in open(a.irs, encoding="utf-8") if l.strip()}
    ex = {r["case_id"]: r for r in csv.DictReader(open(a.cases, encoding="utf-8"))}
    bench = {c["case_id"]: c for c in json.loads(Path(a.bench).read_text(encoding="utf-8"))}
    adj = {r["case_id"]: r for r in csv.DictReader(open(a.adjudication, encoding="utf-8-sig"))}

    rows = []
    for cid, ir in irs.items():
        z = zv.verify_ir_entry(ir, **pol)
        e = ex[cid]
        ca = (ir or {}).get("claimed_answer") or {}
        claim, tol = ca.get("predicted_value"), ca.get("tolerance")
        comp = num(e["computed"]) if e["computed"] else None
        cl = num(claim) if claim is not None else None
        absd = abs(comp - cl) if comp is not None and cl is not None else None
        reld = (absd / abs(comp)) if absd is not None and comp != 0 else None
        ref, excluded = reference(cid, bench[cid], adj)
        # precision-aware tolerance: at least half a unit in the claim's last displayed digit
        d = decimals_of(claim) if claim is not None else None
        z_prec = None
        if z["status"] == "FAIL" and d is not None:
            ir2 = copy.deepcopy(ir)
            t = Decimal(str(tol if tol is not None else "0.01"))
            ir2["claimed_answer"]["tolerance"] = str(max(t, Decimal(1).scaleb(-d) / 2))
            z_prec = zv.verify_ir_entry(ir2, **pol)["status"]
        rows.append({
            "case_id": cid, "z3_status": z["status"], "z3_reason": z.get("reason", "")[:90],
            "executor": e["execution"], "grounding": e["grounding"], "grounding_errors": e["grounding_errors"],
            "claimed": claim, "computed": e["computed"], "ir_tolerance": tol, "claim_decimals": d,
            "abs_diff": f"{absd:.6g}" if absd is not None else "", "rel_diff": f"{reld:.6g}" if reld is not None else "",
            "z3_precision_aware": z_prec or "",
            "reference": ref or "", "excluded_by_adjudication": excluded,
            "computed_correct": "" if excluded else correct(e["computed"], ref, bench[cid]),
            "claim_correct": "" if excluded else correct(claim, ref, bench[cid]),
            "n_equations": len((ir or {}).get("equations") or []),
        })
    with open(out / "per_case.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)

    # ---- controlled variants of the verifier
    # (1) adjudicated-reference mode: reference values replace the model's claim
    refs_mode = {}
    excl, refs = zv.load_adjudicated_overrides(a.adjudication)
    for cid, val in refs.items():
        if cid in irs and irs[cid] and irs[cid].get("equations"):
            refs_mode[cid] = {"override": val, "status": zv.verify_ir_entry(irs[cid], override_claimed_val=val, **pol)["status"],
                              "computed": ex[cid]["computed"]}
    # (2) IRs with no equations but a target that is an input variable
    no_eq = [r["case_id"] for r in rows if r["n_equations"] == 0 and r["executor"] == "OK"]

    def ct(rs, key):
        return dict(Counter(r[key] for r in rs))
    fail = [r for r in rows if r["z3_status"] == "FAIL"]
    passed = [r for r in rows if r["z3_status"] == "PASS"]
    loose = [r for r in passed if r["rel_diff"] and Decimal(r["rel_diff"]) > Decimal("0.005")]
    scored = lambda rs, k: [r for r in rs if r[k] in (True, False)]
    summary = {
        "n": len(rows),
        "z3": ct(rows, "z3_status"), "executor": ct(rows, "executor"), "grounding": ct(rows, "grounding"),
        "z3_x_executor": {f"{k[0]} | {k[1]}": v for k, v in Counter((r["z3_status"], r["executor"]) for r in rows).items()},
        "fail_precision_aware": ct(fail, "z3_precision_aware"),
        "fail_by_reldiff": {
            "rounding_only (executor OK_ROUNDED_CLAIM)": sum(r["executor"] == "OK_ROUNDED_CLAIM" for r in fail),
            "<1% other": sum(r["executor"] != "OK_ROUNDED_CLAIM" and r["rel_diff"] != "" and Decimal(r["rel_diff"]) < Decimal("0.01") for r in fail),
            ">=1%": sum(r["executor"] != "OK_ROUNDED_CLAIM" and r["rel_diff"] != "" and Decimal(r["rel_diff"]) >= Decimal("0.01") for r in fail),
        },
        "correct_by_z3": {s: {"scored": len(scored([r for r in rows if r["z3_status"] == s], "computed_correct")),
                              "ir_value_correct": sum(r["computed_correct"] is True for r in rows if r["z3_status"] == s),
                              "claim_correct": sum(r["claim_correct"] is True for r in rows if r["z3_status"] == s)}
                          for s in ("PASS", "FAIL")},
        "pass_grounding_fail": [r["case_id"] for r in passed if r["grounding"] == "FAIL"],
        "pass_loose_tolerance_gt_0.5pct": [(r["case_id"], r["claimed"], r["computed"], r["ir_tolerance"]) for r in loose],
        "adjudicated_mode": {"n": len(refs_mode), "status": dict(Counter(v["status"] for v in refs_mode.values())),
                             "cases": refs_mode},
        "no_equation_irs": no_eq,
        "ir_tolerance_values": dict(Counter(str(r["ir_tolerance"]) for r in rows)),
    }
    (out / "summary.json").write_text(json.dumps(summary, indent=2, default=str), encoding="utf-8")
    print(json.dumps({k: v for k, v in summary.items() if k not in ("adjudicated_mode",)}, indent=1, default=str)[:4000])
    print("adjudicated mode:", summary["adjudicated_mode"]["status"])


if __name__ == "__main__":
    main()

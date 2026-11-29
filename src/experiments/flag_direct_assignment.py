"""Flag IRs whose target is assigned directly rather than derived (see src/evaluation/ir_structure.py).

Usage
  python -m src.experiments.flag_direct_assignment --irs results/finqa500_ir_inputs.jsonl --label same500
  python -m src.experiments.flag_direct_assignment --irs results/pilot_16/final/pilot_8shot_final.jsonl --label pilot8
Writes results/ir_structure/<label>_flags.csv and <label>_summary.json. Records may hold the IR under 'ir'
(case_id or question_id as id); when a reference-correctness column exists in results/z3_review/per_case.csv
it is joined in, to show how often flagged IRs are wrong.
"""
from __future__ import annotations

import argparse, csv, json
from collections import Counter
from pathlib import Path

from src.evaluation.ir_structure import flag_direct_assignment


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--irs", required=True); ap.add_argument("--label", required=True)
    ap.add_argument("--bench", default="data/combined_benchmark_500.json")
    ap.add_argument("--correctness", default="results/z3_review/per_case.csv")
    a = ap.parse_args()
    bench = {c["case_id"]: c for c in json.loads(Path(a.bench).read_text(encoding="utf-8"))}
    corr = {}
    if Path(a.correctness).exists():
        corr = {r["case_id"]: r for r in csv.DictReader(open(a.correctness, encoding="utf-8"))}
    rows = []
    for line in open(a.irs, encoding="utf-8"):
        if not line.strip():
            continue
        rec = json.loads(line)
        cid = rec.get("case_id") or rec.get("question_id")
        ir = rec.get("ir", rec)
        if not ir or not ir.get("variables") and not ir.get("equations"):
            continue   # abstained / empty IR: nothing to flag
        f = flag_direct_assignment(ir, bench.get(cid, {}).get("question", ""))
        c = corr.get(cid, {})
        rows.append({"case_id": cid, "status": f["status"], "target": f["target"],
                     "question_needs_calculation": f["question_needs_calculation"], "review": f["review"],
                     "n_equations": len(ir.get("equations") or []),
                     "ir_value_correct": c.get("computed_correct", ""), "z3_status": c.get("z3_status", ""),
                     "question": bench.get(cid, {}).get("question", "").strip()[:160]})
    out = Path("results/ir_structure"); out.mkdir(parents=True, exist_ok=True)
    with open(out / f"{a.label}_flags.csv", "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)
    flagged = [r for r in rows if r["status"] in ("DIRECT_INPUT", "ALIAS_EQUATION")]
    summary = {"irs_checked": len(rows), "status": dict(Counter(r["status"] for r in rows)),
               "flagged": [{k: r[k] for k in ("case_id", "status", "review", "ir_value_correct", "z3_status")} for r in flagged]}
    (out / f"{a.label}_summary.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    print(json.dumps(summary, indent=1))


if __name__ == "__main__":
    main()

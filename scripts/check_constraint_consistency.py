"""Compare Z3 verification and Python execution on contradictory constraints."""

import json
import runpy
import subprocess
from pathlib import Path

import z3
from src.evaluation.ir_executor import execute_ir


def main():
    root = Path(__file__).resolve().parents[1]
    verifier = runpy.run_path(
        str(root / "scripts" / "verify_ir_with_z3 (Updated).py")
    )

    ir = {
        "variables": [{"name": "x", "value": 10}],
        "equations": [
            {"id": "eq_1", "lhs": "y", "rhs": "x + 5"},
            {"id": "eq_2", "lhs": "y", "rhs": "x + 10"}
        ],
        "claimed_answer": {
            "target_variable": "y",
            "predicted_value": 20,
            "tolerance": 0.01
        }
    }

    z3_result = verifier["verify_ir_entry"](ir)
    _, python_result = execute_ir(ir)

    solver, _ = verifier["build_solver"](ir, track=True)
    status = solver.check()
    core = (
        sorted(str(c) for c in solver.unsat_core())
        if status == z3.unsat else []
    )

    assert z3_result["status"] == "INCONSISTENT_IR"
    assert python_result["status"] == "OK"
    assert python_result["computed"] == "20"
    assert status == z3.unsat
    assert {"eq:1:eq_1:y", "eq:2:eq_2:y"}.issubset(core)

    results = {
        "experiment": "contradictory_constraint_comparison",
        "case_type": "synthetic_diagnostic",
        "repository_commit": subprocess.check_output(
            ["git", "rev-parse", "HEAD"],
            cwd=root,
            text=True
        ).strip(),
        "z3_version": z3.get_version_string(),
        "input_ir": ir,
        "z3_verifier": z3_result,
        "python_executor": python_result,
        "tracked_solver": {
            "status": str(status),
            "unsat_core": core
        },
        "core_extraction": "Separate tracked solver invocation",
        "validation_passed": True
    }

    output = root / "results" / "constraint_consistency_check.json"
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(
        json.dumps(results, indent=2) + "\n",
        encoding="utf-8"
    )

    print(json.dumps(results, indent=2))
    print("\nSaved:", output)


if __name__ == "__main__":
    main()

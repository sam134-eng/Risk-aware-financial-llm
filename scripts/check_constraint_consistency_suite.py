"""Compare constraint verification and sequential IR execution."""

import json
import runpy
import subprocess
from collections import Counter
from pathlib import Path

import z3
from src.evaluation.ir_executor import execute_ir


ROOT = Path(__file__).resolve().parents[1]


def make_case(name, category, variables, equations, claim,
              expected_z3, expected_python, target="y"):
    return {
        "case_id": name,
        "category": category,
        "expected_z3": expected_z3,
        "expected_python": expected_python,
        "ir": {
            "variables": [
                {"name": k, "value": v}
                for k, v in variables.items()
            ],
            "equations": [
                {"id": f"eq_{i}", "lhs": lhs, "rhs": rhs}
                for i, (lhs, rhs) in enumerate(equations, 1)
            ],
            "claimed_answer": {
                "target_variable": target,
                "predicted_value": claim,
                "tolerance": 0.01
            }
        }
    }


def build_cases():
    return [
        make_case(
            "C01_duplicate_assignment", "contradictory",
            {"x": 10},
            [("y", "x + 5"), ("y", "x + 10")],
            20, "INCONSISTENT_IR", "OK"
        ),
        make_case(
            "C02_reversed_assignment", "contradictory",
            {"x": 10},
            [("y", "x + 10"), ("y", "x + 5")],
            15, "INCONSISTENT_IR", "OK"
        ),
        make_case(
            "C03_input_equation_conflict", "contradictory",
            {"x": 10, "y": 15},
            [("y", "x + 10")],
            20, "INCONSISTENT_IR", "OK"
        ),
        make_case(
            "C04_multistep_conflict", "contradictory",
            {"x": 10},
            [("a", "x * 2"), ("y", "a + 5"),
             ("y", "x + 10")],
            20, "INCONSISTENT_IR", "OK"
        ),
        make_case(
            "C05_off_target_conflict", "contradictory",
            {"x": 10},
            [("a", "x + 1"), ("a", "x + 2"),
             ("y", "x * 2")],
            20, "INCONSISTENT_IR", "OK"
        ),
        make_case(
            "C06_revenue_cost_conflict", "contradictory",
            {"revenue": 100, "cost": 60},
            [("y", "revenue - cost"),
             ("y", "revenue - cost + 10")],
            50, "INCONSISTENT_IR", "OK"
        ),
        make_case(
            "C07_simple_control", "consistent",
            {"x": 10},
            [("y", "x + 5")],
            15, "PASS", "OK"
        ),
        make_case(
            "C08_redundant_control", "consistent",
            {"x": 10},
            [("y", "x + 5"), ("y", "x * 1.5")],
            15, "PASS", "OK"
        ),
        make_case(
            "C09_multistep_control", "consistent",
            {"x": 10},
            [("a", "x * 2"), ("y", "a + 5")],
            25, "PASS", "OK"
        ),
        make_case(
            "C10_ratio_control", "consistent",
            {"revenue": 100, "cost": 50},
            [("y", "revenue / cost")],
            2, "PASS", "OK"
        ),
        make_case(
            "C11_division_by_zero", "invalid_arithmetic",
            {"x": 10, "d": 0},
            [("y", "x / d")],
            0, "INCONSISTENT_IR", "ERROR"
        ),
        make_case(
            "C12_incorrect_claim", "incorrect_claim",
            {"x": 10},
            [("y", "x + 5")],
            20, "FAIL", "MISMATCH"
        ),
        make_case(
            "C13_reversed_dependency_order", "equation_order",
            {"x": 10},
            [("y", "a + 5"), ("a", "x * 2")],
            25, "PASS", "ERROR"
        ),
        make_case(
            "C14_unconstrained_target", "underdetermined",
            {"x": 10},
            [("y", "y")],
            15, "UNDERDETERMINED", "ERROR"
        ),
        make_case(
            "C15_multiple_feasible_values", "underdetermined",
            {"x": 10},
            [("y", "4 / y")],
            2, "UNDERDETERMINED", "ERROR"
        )
    ]


def main():
    verifier = runpy.run_path(
        str(ROOT / "scripts" / "verify_ir_with_z3 (Updated).py")
    )

    results = []

    for case in build_cases():
        ir = case["ir"]

        z3_result = verifier["verify_ir_entry"](ir)
        _, python_result = execute_ir(ir)

        solver, _ = verifier["build_solver"](ir, track=True)
        status = solver.check()

        core = []
        core_sufficient = None

        if status == z3.unsat:
            literals = list(solver.unsat_core())
            core = sorted(str(c) for c in literals)

            replay = z3.Solver()
            replay.add(*solver.assertions())
            core_sufficient = (
                replay.check(*literals) == z3.unsat
            )

        expected_base = (
            z3.unsat
            if case["expected_z3"] == "INCONSISTENT_IR"
            else z3.sat
        )

        passed = (
            z3_result["status"] == case["expected_z3"]
            and python_result["status"] == case["expected_python"]
            and status == expected_base
            and (
                status != z3.unsat
                or (bool(core) and core_sufficient is True)
            )
        )

        record = {
            **case,
            "z3_verifier": z3_result,
            "python_executor": python_result,
            "tracked_solver": {
                "status": str(status),
                "unsat_core": core,
                "core_sufficient": core_sufficient
            },
            "validation_passed": passed
        }

        results.append(record)

        print(
            f'{case["case_id"]:30s} '
            f'Z3={z3_result["status"]:17s} '
            f'Python={python_result["status"]:8s} '
            f'Check={"PASS" if passed else "FAIL"}'
        )

    summary = {
        "experiment": "constraint_consistency_suite",
        "case_type": "synthetic_diagnostic",
        "repository_commit": subprocess.check_output(
            ["git", "rev-parse", "HEAD"],
            cwd=ROOT,
            text=True
        ).strip(),
        "z3_version": z3.get_version_string(),
        "total_cases": len(results),
        "category_counts": dict(Counter(
            r["category"] for r in results
        )),
        "z3_status_counts": dict(Counter(
            r["z3_verifier"]["status"] for r in results
        )),
        "python_status_counts": dict(Counter(
            r["python_executor"]["status"] for r in results
        )),
        "sufficient_cores": sum(
            r["tracked_solver"]["core_sufficient"] is True
            for r in results
        ),
        "passed_checks": sum(
            r["validation_passed"] for r in results
        ),
        "validation_passed": all(
            r["validation_passed"] for r in results
        ),
        "core_extraction": "Separate tracked solver invocation",
        "case_results": results
    }

    output = ROOT / "results" / "constraint_consistency_suite.json"

    output.write_text(
        json.dumps(summary, indent=2) + "\n",
        encoding="utf-8"
    )

    print("\nSummary:")
    print(json.dumps(
        {k: v for k, v in summary.items() if k != "case_results"},
        indent=2
    ))
    print("\nSaved:", output)

    if not summary["validation_passed"]:
        raise SystemExit(1)


if __name__ == "__main__":
    main()

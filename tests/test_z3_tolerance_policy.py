"""Tolerance policy of the Z3 verifier: tolerance from the claim's displayed precision."""
import importlib.util
import json
from decimal import Decimal

import pytest

_spec = importlib.util.spec_from_file_location("z3v", "scripts/verify_ir_with_z3 (Updated).py")
z3v = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(z3v)


def ir(claim, tol=None, value="0.1803"):
    return {"variables": [{"name": "a", "value": value}],
            "equations": [{"id": "e1", "lhs": "y", "rhs": "a * 1"}],
            "claimed_answer": {"target_variable": "y", "predicted_value": claim, "tolerance": tol}}


@pytest.mark.parametrize("claim,expected", [
    (Decimal("0.18"), Decimal("0.005")), (Decimal("13.0"), Decimal("0.05")), (Decimal("13.00"), Decimal("0.005")),
    (Decimal("251375"), Decimal("0.5")), ("15%", Decimal("0.005")), ("15.5%", Decimal("0.0005")),
    (0.0265, Decimal("0.00005")), (Decimal("5.66808E+7"), Decimal("50")),
])
def test_precision_tolerance(claim, expected):
    assert z3v.precision_tolerance(claim) == expected


def test_truncate_mode_is_one_unit():
    assert z3v.precision_tolerance(Decimal("0.407"), "precision_truncate") == Decimal("0.001")


def test_rounded_claim_passes_despite_tight_model_tolerance():    # F_278: 0.18 for 0.1803, model tol 5e-05
    assert z3v.verify_ir_entry(ir(Decimal("0.18"), "0.00005"), tolerance_policy="ir")["status"] == "FAIL"
    assert z3v.verify_ir_entry(ir(Decimal("0.18"), "0.00005"))["status"] == "PASS"


def test_truncated_claim_fails_by_default_passes_when_truncation_accepted():   # F_044: 0.407 for 0.40796
    case = ir(Decimal("0.407"), "0.0005", value="0.40796")
    assert z3v.verify_ir_entry(case)["status"] == "FAIL"
    assert z3v.verify_ir_entry(case, tolerance_policy="precision_truncate")["status"] == "PASS"


def test_wrong_claim_still_fails():
    assert z3v.verify_ir_entry(ir(Decimal("0.25"), "0.5"))["status"] == "FAIL"
    assert z3v.verify_ir_entry(ir(Decimal("0.25"), "0.5"), tolerance_policy="ir")["status"] == "PASS"   # loose model tol


def test_trailing_zeros_kept_when_reading_jsonl():
    rec = json.loads('{"predicted_value": 13.00}', parse_float=Decimal)
    assert z3v.precision_tolerance(rec["predicted_value"]) == Decimal("0.005")


def test_unknown_policy_is_rejected():
    assert z3v.verify_ir_entry(ir(Decimal("0.18")), tolerance_policy="bogus")["status"] == "NOT_APPLICABLE"

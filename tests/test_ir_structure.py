from src.evaluation.ir_structure import flag_direct_assignment


def ir(vars_, eqs, target):
    return {"variables": [{"name": k, "value": v} for k, v in vars_.items()],
            "equations": [{"id": f"e{i}", "lhs": l, "rhs": r} for i, (l, r) in enumerate(eqs)],
            "claimed_answer": {"target_variable": target, "predicted_value": 1}}


def test_derived():
    f = flag_direct_assignment(ir({"a": 1, "b": 2}, [("s", "a + b")], "s"), "what is the total?")
    assert f["status"] == "DERIVED" and f["review"] == ""


def test_direct_input_needs_calculation():
    f = flag_direct_assignment(ir({"x": 750}, [], "x"), "what is the total value of issuable securities?")
    assert f["status"] == "DIRECT_INPUT" and f["review"] == "needs calculation"


def test_direct_input_possible_lookup():
    f = flag_direct_assignment(ir({"x": 7.66}, [], "x"), "what were market making revenues in 2017?")
    assert f["status"] == "DIRECT_INPUT" and f["review"] == "possible lookup"


def test_alias_equation():
    f = flag_direct_assignment(ir({"x": 5}, [("y", "x")], "y"), "what portion of debt is due?")
    assert f["status"] == "ALIAS_EQUATION" and f["review"] == "needs calculation"
    assert flag_direct_assignment(ir({"x": 5}, [("y", "x * 1.0")], "y"), "")["status"] == "DERIVED"


def test_target_not_defined_but_equations_exist():
    f = flag_direct_assignment(ir({"x": 5, "z": 2}, [("w", "x / z")], "x"), "what is the ratio?")
    assert f["status"] == "DIRECT_INPUT"


def test_no_target():
    assert flag_direct_assignment({"variables": [], "equations": []}, "q")["status"] == "NO_TARGET"


def test_alias_for_largest_is_flagged_as_calculation():
    f = flag_direct_assignment(ir({"p2018": 674, "p2017": 500}, [("largest", "p2018")], "largest"),
                               "what was the largest provision for credit losses?")
    assert f["status"] == "ALIAS_EQUATION" and f["review"] == "needs calculation"

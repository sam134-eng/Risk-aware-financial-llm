"""Structural flag for IRs that assign the target directly instead of deriving it.

flag_direct_assignment(ir, question) -> dict
  status  DERIVED              target is the LHS of an equation that combines >= 2 operands
          DIRECT_INPUT         target is an input variable (no equation defines it)
          ALIAS_EQUATION       target's equation only copies one variable or constant (e.g. y = x)
          NO_TARGET            no claimed target in the IR
  question_needs_calculation   True when the question asks for a total, share, change, ratio, ... (wording cue)
  review                       'needs calculation' | 'possible lookup' | ''  (only for DIRECT_INPUT / ALIAS_EQUATION)

Comparison words (largest, lowest, ...) count as calculation: an IR that answers 'what was the largest X' by
aliasing one year's value (F_218, F_487) never checks the comparison, so Z3 passes it whichever year is chosen.
The cue only prioritises review: a question can say 'total' and still ask for a figure stated in the filing
(F_336), so a flagged IR is a candidate, not a verdict. Deterministic; no LLM calls.
"""
from __future__ import annotations

import ast
import re
from typing import Any, Dict, Optional

CALC_CUES = re.compile(
    r"\b(total|sum|combined|aggregate|percent(age)?|portion|share|proportion|ratio|rate|change|changed|increase[ds]?|"
    r"decrease[ds]?|decline[ds]?|growth|grew|difference|differ|average|mean|net of|without|excluding|compared?|"
    r"how much (more|less)|times|cagr|return|largest|greatest|highest|biggest|maximum|max|smallest|lowest|least|minimum|min)\b|%", re.I)


def _operands(rhs: str) -> Optional[int]:
    """Number of distinct names and numeric literals in an expression; None if it does not parse."""
    try:
        tree = ast.parse(str(rhs).replace("^", "**").strip(), mode="eval")
    except SyntaxError:
        return None
    names = {n.id for n in ast.walk(tree) if isinstance(n, ast.Name)}
    consts = [n for n in ast.walk(tree) if isinstance(n, ast.Constant) and isinstance(n.value, (int, float))]
    return len(names) + len(consts)


def flag_direct_assignment(ir: Dict[str, Any], question: str = "") -> Dict[str, Any]:
    ca = (ir or {}).get("claimed_answer") or {}
    target = ca.get("target_variable")
    needs_calc = bool(CALC_CUES.search(question or ""))
    out = {"status": "NO_TARGET", "target": target, "question_needs_calculation": needs_calc, "review": ""}
    if not target:
        return out
    eqs = [e for e in (ir.get("equations") or []) if isinstance(e, dict)]
    defining = [e for e in eqs if str(e.get("lhs", "")).strip() == str(target).strip()]
    if not defining:
        out["status"] = "DIRECT_INPUT"
    else:
        n = _operands(defining[-1].get("rhs", ""))
        out["status"] = "ALIAS_EQUATION" if n is not None and n <= 1 else "DERIVED"
    if out["status"] != "DERIVED":
        out["review"] = "needs calculation" if needs_calc else "possible lookup"
    return out

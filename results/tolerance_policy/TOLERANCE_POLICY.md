# Deterministic tolerance policy for the IR / Z3 pipeline

**Rule.** The claim's tolerance is half a unit in its last displayed digit, read from the claim as written (`json.loads(..., parse_float=Decimal)` keeps trailing zeros): 0.18 -> ±0.005, 13.00 -> ±0.005, 251375 -> ±0.5, 15% -> ±0.005 on the fraction scale. A correctly rounded claim passes; a truncated claim does not. It replaces the tolerance the model wrote into the IR (10 distinct numerical values, 0 to 0.5; 53 abstained IRs give none). Implemented in `scripts/verify_ir_with_z3 (Updated).py` as `tolerance_policy="precision"` (the default); `"ir"` reproduces the earlier verdicts, and `"precision_truncate"` (±1 unit) also accepts truncation.

**Why half a unit.** It is exactly the interval a correctly rounded number guarantees, so it neither rejects valid rounding (the 6 model tolerances that were tighter than the claim's own rounding) nor depends on the model. Truncation is treated as a presentation error and stays strict.

| Policy | PASS | FAIL | NOT_APPLICABLE | Verdicts matching the executor |
|---|---|---|---|---|
| ir | 302 | 140 | 58 | 417 |
| precision | 308 | 134 | 58 | 423 |
| precision_truncate | 346 | 96 | 58 | 423 |

Model tolerance -> precision: {'FAIL -> PASS': 6} (F_049, F_099, F_107, F_237, F_278, F_379); no PASS becomes FAIL. No IR is INCONSISTENT_IR, UNDERDETERMINED or UNKNOWN under any policy.

## What the 134 FAILs are (precision policy, adjudicated reference)

| Category | Cases | Examples |
|---|---|---|
| Claim truncated (presentation) | 19 | F_044, F_083, F_084, F_115 |
| Claim within 1% of the IR value (the model's intermediate rounding) | 76 | F_022, F_027, F_030, F_039 |
| Real arithmetic error in the model's answer, exposed by the IR | 14 | F_089, F_092, F_134, F_227 |
| IR value wrong (formalization error) | 23 | F_021, F_034, F_056, F_062 |
| IR value unscored (free-text gold) | 1 | F_037 |
| Gold unreliable (excluded) | 1 | F_156 |

IR value correct: PASS 244/306, FAIL 109/132.
Per-case verdicts under all three policies: `per_case.csv`; changed cases: `transitions.csv`.

Reproduce: `python -m src.experiments.run_tolerance_policy && python -m src.reporting.tolerance_policy_report`

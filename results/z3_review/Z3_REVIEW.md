# Z3 verifier vs Python IR executor: same-IR comparison and verifier review

Inputs: `results/finqa500_ir_inputs.jsonl` (500 IRs, gpt-6.2-sol, PR #3); verifier `scripts/verify_ir_with_z3 (Updated).py` (PR #4 version); executor and grounding `src/experiments/run_ir_grounding.py`. The Z3 verdicts reproduce PR #3 exactly (302 PASS, 140 FAIL, 58 NOT_APPLICABLE).

## Agreement

| Z3 | Executor | Cases |
|---|---|---|
| PASS | OK | 302 |
| FAIL | MISMATCH | 115 |
| NOT_APPLICABLE | NO_TARGET | 53 |
| FAIL | OK_ROUNDED_CLAIM | 25 |
| NOT_APPLICABLE | OK | 4 |
| NOT_APPLICABLE | ERROR | 1 |

Agreement: **471/500**. All 442 cases where both tools compute a value agree on the arithmetic (exact rationals in Z3 vs floats in Python), so the disagreements come from policy and IR structure, not numerics.

## The 29 disagreements

### A1 truncated claim (19)

| Case | Claim | IR value | IR tol. | Source | Claim correct vs gold | Explanation |
|---|---|---|---|---|---|---|
| F_044 | 0.407 | 0.40796 | 0.0005 | Evaluation policy | True | IR computes 0.40796; the claim 0.407 truncates it to 3 d.p. (gap 0.00096 > IR tolerance 0.0005). Z3 enforces the stated tolerance; the executor accepts truncation to the displayed digits. |
| F_083 | 81.5 | 81.5717 | 0.05 | Evaluation policy | True | IR computes 81.5717; the claim 81.5 truncates it to 1 d.p. (gap 0.072 > IR tolerance 0.05). Z3 enforces the stated tolerance; the executor accepts truncation to the displayed digits. |
| F_084 | 8.63 | 8.6391 | 0.005 | Evaluation policy | True | IR computes 8.6391; the claim 8.63 truncates it to 2 d.p. (gap 0.0091 > IR tolerance 0.005). Z3 enforces the stated tolerance; the executor accepts truncation to the displayed digits. |
| F_115 | 51.8 | 51.89 | 0.05 | Evaluation policy | True | IR computes 51.89; the claim 51.8 truncates it to 1 d.p. (gap 0.090 > IR tolerance 0.05). Z3 enforces the stated tolerance; the executor accepts truncation to the displayed digits. |
| F_127 | 0.2068 | 0.206866 | 0.00005 | Evaluation policy | True | IR computes 0.206866; the claim 0.2068 truncates it to 4 d.p. (gap 0.000066 > IR tolerance 0.00005). Z3 enforces the stated tolerance; the executor accepts truncation to the displayed digits. |
| F_129 | 0.872 | 0.872693 | 0.0005 | Evaluation policy | True | IR computes 0.872693; the claim 0.872 truncates it to 3 d.p. (gap 0.00069 > IR tolerance 0.0005). Z3 enforces the stated tolerance; the executor accepts truncation to the displayed digits. |
| F_131 | 0.765 | 0.765957 | 0.0005 | Evaluation policy | True | IR computes 0.765957; the claim 0.765 truncates it to 3 d.p. (gap 0.00096 > IR tolerance 0.0005). Z3 enforces the stated tolerance; the executor accepts truncation to the displayed digits. |
| F_164 | 10.38 | 10.3858 | 0.005 | Evaluation policy | True | IR computes 10.3858; the claim 10.38 truncates it to 2 d.p. (gap 0.0058 > IR tolerance 0.005). Z3 enforces the stated tolerance; the executor accepts truncation to the displayed digits. |
| F_217 | 0.2685 | 0.268559 | 0.00005 | Evaluation policy | True | IR computes 0.268559; the claim 0.2685 truncates it to 4 d.p. (gap 0.000059 > IR tolerance 0.00005). Z3 enforces the stated tolerance; the executor accepts truncation to the displayed digits. |
| F_290 | 35.7 | 35.7793 | 0.05 | Evaluation policy | True | IR computes 35.7793; the claim 35.7 truncates it to 1 d.p. (gap 0.079 > IR tolerance 0.05). Z3 enforces the stated tolerance; the executor accepts truncation to the displayed digits. |
| F_299 | 0.1003 | 0.10039 | 0.00005 | Evaluation policy | True | IR computes 0.10039; the claim 0.1003 truncates it to 4 d.p. (gap 0.000090 > IR tolerance 0.00005). Z3 enforces the stated tolerance; the executor accepts truncation to the displayed digits. |
| F_302 | 5.67 | 5.67707 | 0.005 | Evaluation policy | True | IR computes 5.67707; the claim 5.67 truncates it to 2 d.p. (gap 0.0071 > IR tolerance 0.005). Z3 enforces the stated tolerance; the executor accepts truncation to the displayed digits. |
| F_315 | -0.5301 | -0.53018 | 0.00005 | Evaluation policy | True | IR computes -0.53018; the claim -0.5301 truncates it to 4 d.p. (gap 0.000080 > IR tolerance 0.00005). Z3 enforces the stated tolerance; the executor accepts truncation to the displayed digits. |
| F_342 | -5.95 | -5.95853 | 0.005 | Evaluation policy | True | IR computes -5.95853; the claim -5.95 truncates it to 2 d.p. (gap 0.0085 > IR tolerance 0.005). Z3 enforces the stated tolerance; the executor accepts truncation to the displayed digits. |
| F_359 | 16.12 | 16.1268 | 0.005 | Evaluation policy | True | IR computes 16.1268; the claim 16.12 truncates it to 2 d.p. (gap 0.0068 > IR tolerance 0.005). Z3 enforces the stated tolerance; the executor accepts truncation to the displayed digits. |
| F_414 | 0.344 | 0.344612 | 0.0005 | Evaluation policy | True | IR computes 0.344612; the claim 0.344 truncates it to 3 d.p. (gap 0.00061 > IR tolerance 0.0005). Z3 enforces the stated tolerance; the executor accepts truncation to the displayed digits. |
| F_435 | 7.75 | 7.75561 | 0.005 | Evaluation policy | True | IR computes 7.75561; the claim 7.75 truncates it to 2 d.p. (gap 0.0056 > IR tolerance 0.005). Z3 enforces the stated tolerance; the executor accepts truncation to the displayed digits. |
| F_445 | 0.815 | 0.815717 | 0.0005 | Evaluation policy | True | IR computes 0.815717; the claim 0.815 truncates it to 3 d.p. (gap 0.00072 > IR tolerance 0.0005). Z3 enforces the stated tolerance; the executor accepts truncation to the displayed digits. |
| F_446 | 0.794 | 0.794575 | 0.0005 | Evaluation policy | True | IR computes 0.794575; the claim 0.794 truncates it to 3 d.p. (gap 0.00058 > IR tolerance 0.0005). Z3 enforces the stated tolerance; the executor accepts truncation to the displayed digits. |

### A2 tolerance tighter than claim precision (6)

| Case | Claim | IR value | IR tol. | Source | Claim correct vs gold | Explanation |
|---|---|---|---|---|---|---|
| F_049 | 13.0 | 13.0156 | 0.005 | IR specification | True | IR computes 13.0156; the claim 13.0 is correctly rounded to 1 d.p., but the IR's own tolerance 0.005 is below half a unit (0.05), so Z3 rejects it. |
| F_099 | 0.22 | 0.219813 | 0.00005 | IR specification | True | IR computes 0.219813; the claim 0.22 is correctly rounded to 2 d.p., but the IR's own tolerance 0.00005 is below half a unit (0.005), so Z3 rejects it. |
| F_107 | 0.45 | 0.45082 | 0.0005 | IR specification | True | IR computes 0.45082; the claim 0.45 is correctly rounded to 2 d.p., but the IR's own tolerance 0.0005 is below half a unit (0.005), so Z3 rejects it. |
| F_237 | 9.3 | 9.29457 | 0.005 | IR specification | False | IR computes 9.29457; the claim 9.3 is correctly rounded to 1 d.p., but the IR's own tolerance 0.005 is below half a unit (0.05), so Z3 rejects it. |
| F_278 | 0.18 | 0.180312 | 0.00005 | IR specification | True | IR computes 0.180312; the claim 0.18 is correctly rounded to 2 d.p., but the IR's own tolerance 0.00005 is below half a unit (0.005), so Z3 rejects it. |
| F_379 | 50.0 | 50.0341 | 0.005 | IR specification | True | IR computes 50.0341; the claim 50.0 is correctly rounded to 1 d.p., but the IR's own tolerance 0.005 is below half a unit (0.05), so Z3 rejects it. |

### B direct target assignment (4)

| Case | Claim | IR value | IR tol. | Source | Claim correct vs gold | Explanation |
|---|---|---|---|---|---|---|
| F_167 | 750 | 750 | 0.01 | IR structure (degenerate IR) | False | No equations: the target is the input authorized_other_long_term_securities = 750 read from pre_text_7. Z3 requires at least one equation (NOT_APPLICABLE); the executor compares the claim with the input (OK). Question: "what is the total value , in millions of dollars , of issuable long-term securities"; reference 1450. The question needs a calculation, so the IR is a degenerate formalization. |
| F_224 | 332 | 332 | 0.01 | IR structure (degenerate IR) | False | No equations: the target is the input fis_long_term_debt_due_within_12_months_at_2016_year_end = 332 read from table_row_1_col_2. Z3 requires at least one equation (NOT_APPLICABLE); the executor compares the claim with the input (OK). Question: "what portion of the long-term debt is due in the next 12 months"; reference 3.1%. The question needs a calculation, so the IR is a degenerate formalization. |
| F_333 | -61.1 | -61.1 | 0.05 | IR structure (degenerate IR) | False | No equations: the target is the input cdw_accumulated_other_comprehensive_loss_2015 = -61.1 read from table_row_2_col_1. Z3 requires at least one equation (NOT_APPLICABLE); the executor compares the claim with the input (OK). Question: "what was total in millions of accumulated other comprehensive loss"; reference -84. The question needs a calculation, so the IR is a degenerate formalization. |
| F_336 | 7.66 | 7.66 | 0.005 | IR structure | True | No equations: the target is the input consolidated_market_making_revenues_2017 = 7.66 read from pre_text_19. Z3 requires at least one equation (NOT_APPLICABLE); the executor compares the claim with the input (OK). Question: "what are the total market making revenues in the consolidated statements of earnings of 2017 , in billions"; reference 7.7. A direct lookup is a valid answer here. |

## Verifier review (mathematical correctness)

Sound: the encoding uses exact rational arithmetic, guards every denominator, checks constraint consistency before entailment, separates PASS / FAIL / UNDERDETERMINED correctly and only reports an expected value when Z3 proves the target unique. Fractional and variable exponents verify correctly (CAGR, compounding).

Issues found (none change the 442 agreeing verdicts):

1. **Tolerance comes from the IR.** The model sets `claimed_answer.tolerance` itself (11 distinct values from 0 to 0.5, absolute). Z3 therefore checks the claim against a tolerance the model chose: 25 FAILs are truncated or correctly rounded claims, and 4 PASSes accept a claim more than 0.5% from the IR value: F_260 (3.1 vs 3.135, tol 0.05), F_425 (0.33 vs 0.326056, tol 0.005), F_437 (0.39 vs 0.385366, tol 0.005), F_442 (0.69 vs 0.685714, tol 0.005). Recommendation: set the tolerance from the claim's displayed precision (one unit of the last digit if truncation is accepted, half a unit otherwise), not from the model.
2. **No-equation IRs abstain.** A target that is an input variable (direct lookup) is checkable but returns NOT_APPLICABLE (F_167, F_224, F_333, F_336). Three of these are degenerate formalizations, so abstaining is the safer verdict; the executor should flag them as 'no computation' rather than OK.
3. **Adjudicated-reference mode needs scale handling.** With `use_adjudicated_refs=True`, 13 of 20 overridden cases FAIL, but 11 of these are artefacts: 7 compare a percent string (e.g. `13.0%` -> 0.13) with an IR computed in percent units (13.0156): F_049, F_183, F_379, F_394, F_415, F_442, F_488. And 4 compare a reference rounded to 1 d.p. under a tighter IR tolerance: F_155, F_316, F_332, F_410. Only F_021 and F_151 are genuine IR errors. Recommendation: try the reference at x1, x100 and /100 and use the reference's precision as the tolerance.
4. **Percent strings in claims are converted to fractions** (`15%` -> 0.15), which FAILs against an IR in percent units.
5. **Identifiers starting with a digit** (e.g. `2011_term_loan`) raise a parse error -> NOT_APPLICABLE (F_270; the executor rejects it too). Recommendation: sanitize names before parsing.
6. **Division by zero is labelled INCONSISTENT_IR** (the guard makes the system unsatisfiable); 'undefined' would be clearer. A negative base with a fractional exponent uses the real root ((-8)^(1/3) = -2), unlike Python. Neither occurs in the 500 IRs.

## What a Z3 verdict means for correctness

Against the adjudicated reference, the IR value is correct for 239/300 (79.7%) PASS cases and 114/138 (82.6%) FAIL cases; the model's claim is correct in 107/138 FAIL cases. So FAIL mainly measures how precisely the claim was stated, and PASS does not imply a correct answer: the 61 PASS cases with a wrong value are mostly wrong-metric or wrong-denominator formalizations, which neither Z3 nor grounding can detect. Evidence grounding flags 10 PASS cases whose inputs are not found in the cited source (mostly the right value cited to the wrong sentence): F_051, F_105, F_124, F_142, F_195, F_275, F_296, F_378, F_381, F_012.
## Reproduce

```bash
# 1. executor + grounding on the same IRs (manual cases grounded against their prepared evidence lines)
python -m src.experiments.run_ir_grounding --input results/finqa500_ir_inputs.jsonl --label same500 \
    --id-field case_id --ir-field ir --evidence-from results/z3_review/manual_case_inputs.jsonl
# 2. Z3 vs executor per case, controlled verifier variants
python -m src.experiments.compare_z3_executor --z3 "scripts/verify_ir_with_z3 (Updated).py" \
    --irs results/finqa500_ir_inputs.jsonl --cases results/ir_grounding/same500_cases.csv --out results/z3_review
# 3. tables, figures, this report
python -m src.reporting.z3_comparison_report
```

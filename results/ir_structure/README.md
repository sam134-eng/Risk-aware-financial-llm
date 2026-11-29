# Direct-assignment flag (IR structure check)

`src/evaluation/ir_structure.py` flags IRs whose claimed target is not derived by an equation:
- **DIRECT_INPUT**: the target is an input variable (no equation defines it).
- **ALIAS_EQUATION**: the target's equation only copies one variable or constant (e.g. `largest = provision_2018`).

Each flag also records whether the question's wording asks for a calculation (total, share, change, ratio,
largest, ...). This only prioritises review: a question can say "total" and still ask for a figure stated in the
filing.

## Results on the 500 IRs (gpt-6.2-sol, 8-shot; 447 non-empty IRs)

| Case | Flag | Question needs | IR value correct | Z3 | Note |
|---|---|---|---|---|---|
| F_167 | DIRECT_INPUT | calculation (sum) | no (750 vs 1450) | NOT_APPLICABLE | degenerate lookup |
| F_224 | DIRECT_INPUT | calculation (ratio) | no (332 vs 3.1%) | NOT_APPLICABLE | degenerate lookup |
| F_333 | DIRECT_INPUT | calculation (total) | no (-61.1 vs -84) | NOT_APPLICABLE | degenerate lookup |
| F_336 | DIRECT_INPUT | wording says "total" | yes (7.66 ~ 7.7) | NOT_APPLICABLE | valid lookup: the figure is stated in the filing |
| F_218 | ALIAS_EQUATION | comparison (largest) | yes | PASS | the max over years is never formalized |
| F_487 | ALIAS_EQUATION | comparison (greatest) | yes | PASS | the max over years is never formalized |

The two alias cases are a second kind of shortcut. The answer is right, but the IR assigns one year's value
instead of encoding the comparison, so Z3 passes them whichever year the model picked. A schema rule
should therefore require the target to come from an equation over at least two operands, or from an explicit
max/min, unless the question asks for a value stated directly in the evidence. The Z3 verifier currently supports
+ - * / ** only; max/min would need encoding (e.g. `t >= x_i` for all i and `t == x_1 or ... or t == x_n`).

The 16-case pilot (3-shot and 8-shot) has no flagged IRs.

Reproduce: `python -m src.experiments.flag_direct_assignment --irs results/finqa500_ir_inputs.jsonl --label same500`

from decimal import Decimal as D
from src.evaluation.answer_evaluator import evaluate, extract_final_answer, parse_gold
from src.evaluation.gold_audit import gold_consistency, program_value


def test_extract_bold_percent():
    a = extract_final_answer("calc...\n\nThus it is **57.66%**.")
    assert a.value == D("57.66") and a.is_percent and a.method == "bold"


def test_extract_skips_bold_years_and_ratio():
    a = extract_final_answer("- **2013**: x\n\nThe ratio is **1:1**.")
    assert a.value == 1
    assert extract_final_answer("**2012**: $5\n\nNo calculations are needed.").value != D(2012)


def test_refusal():
    a = extract_final_answer("The evidence is insufficient to calculate the value.")
    assert a.refused


def test_outcomes():
    assert evaluate("**57.66%**", "57.65%").outcome == "ROUNDING_ONLY"
    assert evaluate("**57.66%**", "57.7%").outcome == "CORRECT"
    assert evaluate("**0.5766**", "57.7%").outcome == "CORRECT"           # fraction for percent
    assert evaluate("**22%**", "-22%").outcome == "SIGN_MISMATCH"
    assert evaluate("a decrease of **$17 million**", "-17").outcome == "SIGN_CONVENTION"
    assert evaluate("**7.0**", "7000").outcome == "SCALE_MISMATCH"
    assert evaluate("**12**", "15").outcome == "INCORRECT"
    assert evaluate("I cannot determine this; insufficient information.", "15").outcome == "REFUSED"
    assert evaluate("**0.39**", ".385").outcome == "ROUNDING_ONLY"        # model rounded coarser
    assert evaluate("x", "Average = $40,000. Turnover = 9 times.").outcome == "NOT_EVALUATED"


def test_yes_no():
    assert evaluate("**Yes, it was greater.**", "yes").outcome == "CORRECT"
    assert evaluate("Thus the B series did **not** outperform the A series.", "no").outcome == "CORRECT"
    assert evaluate("No further calculation needed.\n\nIt was greater than the other.", "yes").outcome == "CORRECT"


def test_parse_gold():
    g = parse_gold("$ 9015431")
    assert g.kind == "number" and g.value == 9015431
    assert parse_gold("1.371:1").value == D("1.371")
    assert parse_gold("yes").kind == "yes_no"


def test_gold_audit_real(bench):
    c = bench["F_151"]
    assert program_value(c["gold_reasoning"]) == 38290
    assert gold_consistency(c["gold_answer"], c["gold_reasoning"]) == "INCONSISTENT"
    c = bench["F_026"]                       # 997 / 7000 = 14.24% -> "14.2%"
    assert gold_consistency(c["gold_answer"], c["gold_reasoning"]) == "CONSISTENT"
    c = bench["F_017"]                       # 57.656% stored as "57.65%" (truncated, not rounded)
    assert gold_consistency(c["gold_answer"], c["gold_reasoning"]) == "ROUNDING_DIFFERENCE"


# ---- regressions reported on the 500-case review (F_118, F_182, F_479)
def test_year_in_bold_sentence_is_not_the_answer():
    t = "Thus, **approximately 54.1% of total smokeless products shipments in 2013 were related to Copenhagen**."
    assert evaluate(t, "54.1%").outcome == "CORRECT"


def test_bare_year_still_extracted_when_it_is_the_only_number():
    assert evaluate("The highest year was **2018**.", "2018").outcome == "CORRECT"


def test_yes_no_in_opening_sentence():
    t = ("Yes, the percentage in 2013 was higher than in 2012.\n\nIn 2013 it was **76%**, compared to **63%**.\n\n"
         "Thus, the increase was **13 percentage points**.")
    assert evaluate(t, "yes").outcome == "CORRECT"


def test_refusal_in_conclusion_overrides_intermediate_value():
    t = ("The ratio for 2008 is approximately **10.24**.\n\n"
         "Since we do not have the specific figures for 2009, we cannot provide a definitive ratio for that year.")
    assert evaluate(t, "10").outcome == "REFUSED"


def test_long_bold_conclusion_and_year_labels():
    t = ("- **Total smokeless products shipment volume in 2013**: 787.5 million\n\n"
         "Thus, **approximately 54.1% of total smokeless products shipments in 2013 were related to the Copenhagen segment**.")
    assert evaluate(t, "54.1%").outcome == "CORRECT"


def test_dates_are_not_values():
    t = "Thus, **approximately 40.54% of securities borrowed were at fair value on December 31, 2015**."
    assert evaluate(t, "40.6%").lenient_correct
    t2 = "**Balance at December 31, 2015:** see table.\n\nThe net change is -$3,833,000."
    assert evaluate(t2, "-3833000").outcome == "CORRECT"

"""Tests for the rules engine. All dates are fixed; nothing reads the real clock."""

from datetime import date

import pytest

from app.rules import (
    DUE_SOON,
    MET,
    MET_LATE,
    PASSED,
    RULES_PATH,
    UNKNOWN,
    UPCOMING,
    add_months,
    evaluate,
    load_rules,
)

ARREST = "2026-01-10"  # custody deadline 2026-03-10, bail deadline 2026-04-10


def by_rule(results):
    return {r.rule_id: r for r in results}


def _custody(facts, today):
    """Only the custody rule's result, so tests do not depend on other rules that also apply."""
    return [by_rule(evaluate(facts, today=today))["const_s35_custody_court"]]


# --- calendar maths -------------------------------------------------------

def test_add_months_simple():
    assert add_months(date(2026, 1, 10), 2) == date(2026, 3, 10)


def test_add_months_clamps_to_end_of_short_month():
    assert add_months(date(2026, 1, 31), 1) == date(2026, 2, 28)


def test_add_months_clamps_to_leap_day():
    assert add_months(date(2028, 1, 31), 1) == date(2028, 2, 29)


def test_add_months_wraps_year():
    assert add_months(date(2026, 11, 15), 3) == date(2027, 2, 15)


# --- statuses for the custody rule (2 months) -------------------------------

def test_custody_upcoming_when_far_from_deadline():
    facts = {"arrest_date": ARREST, "custody_status": "custody"}
    [r] = _custody(facts, date(2026, 2, 1))
    assert r.rule_id == "const_s35_custody_court"
    assert r.deadline_date == date(2026, 3, 10)
    assert r.status == UPCOMING
    assert r.days_left == 37


def test_custody_due_soon_seven_days_before_deadline():
    facts = {"arrest_date": ARREST, "custody_status": "custody"}
    [r] = _custody(facts, date(2026, 3, 3))
    assert r.status == DUE_SOON
    assert r.days_left == 7


def test_custody_upcoming_eight_days_before_deadline():
    facts = {"arrest_date": ARREST, "custody_status": "custody"}
    [r] = _custody(facts, date(2026, 3, 2))
    assert r.status == UPCOMING
    assert r.days_left == 8


def test_custody_due_soon_on_deadline_day():
    facts = {"arrest_date": ARREST, "custody_status": "custody"}
    [r] = _custody(facts, date(2026, 3, 10))
    assert r.status == DUE_SOON
    assert r.days_left == 0


def test_custody_passed_day_after_deadline_without_court_date():
    facts = {"arrest_date": ARREST, "custody_status": "custody"}
    [r] = _custody(facts, date(2026, 3, 11))
    assert r.status == PASSED
    assert r.days_left == -1


# --- met / met late ------------------------------------------------------

def test_met_when_court_date_is_on_deadline_day():
    facts = {"arrest_date": ARREST, "custody_status": "custody",
             "court_appearance_date": "2026-03-10"}
    [r] = _custody(facts, date(2026, 6, 1))
    assert r.status == MET
    assert r.completed_on == date(2026, 3, 10)
    assert r.days_left is None


def test_met_late_when_court_date_is_after_deadline():
    facts = {"arrest_date": ARREST, "custody_status": "custody",
             "court_appearance_date": "2026-03-11"}
    [r] = _custody(facts, date(2026, 6, 1))
    assert r.status == MET_LATE
    assert r.deadline_date == date(2026, 3, 10)
    assert r.completed_on == date(2026, 3, 11)


def test_completion_overrides_passed_status():
    facts = {"arrest_date": ARREST, "custody_status": "custody",
             "court_appearance_date": "2026-03-05"}
    [r] = _custody(facts, date(2026, 3, 20))
    assert r.status == MET


def test_date_objects_are_accepted_as_well_as_iso_strings():
    facts = {"arrest_date": date(2026, 1, 10), "custody_status": "custody"}
    [r] = _custody(facts, date(2026, 2, 1))
    assert r.deadline_date == date(2026, 3, 10)


# --- bail rule and applicability ----------------------------------------

def test_bail_uses_three_months_and_custody_rule_is_skipped():
    facts = {"arrest_date": ARREST, "custody_status": "bail"}
    results = by_rule(evaluate(facts, today=date(2026, 3, 11)))
    assert "const_s35_custody_court" not in results
    bail = results["const_s35_bail_court"]
    assert bail.deadline_date == date(2026, 4, 10)
    assert bail.status == UPCOMING
    assert bail.days_left == 30


def test_no_custody_status_means_no_custody_or_bail_rule():
    facts = {"arrest_date": ARREST}
    assert set(by_rule(evaluate(facts, today=date(2026, 2, 1)))) == {"acja_s15_2_arrest_recorded"}


# --- ACJA s.296 remand rule (14 days) --------------------------------------

def test_remand_deadline_is_14_days_after_order():
    facts = {"remand_order_date": "2026-03-01"}
    [r] = evaluate(facts, today=date(2026, 3, 10))
    assert r.rule_id == "acja_s296_remand_14_days"
    assert r.deadline_date == date(2026, 3, 15)
    assert r.status == DUE_SOON
    assert r.days_left == 5


def test_remand_met_when_reviewed_in_time():
    facts = {"remand_order_date": "2026-03-01", "remand_review_date": "2026-03-14"}
    [r] = evaluate(facts, today=date(2026, 4, 1))
    assert r.status == MET


def test_remand_met_late_when_reviewed_after_14_days():
    facts = {"remand_order_date": "2026-03-01", "remand_review_date": "2026-03-16"}
    [r] = evaluate(facts, today=date(2026, 4, 1))
    assert r.status == MET_LATE


# --- unknown and error cases ---------------------------------------------

def test_missing_anchor_gives_unknown_with_no_date():
    facts = {"custody_status": "custody"}  # no arrest_date
    [r] = _custody(facts, date(2026, 2, 1))
    assert r.status == UNKNOWN
    assert r.deadline_date is None
    assert r.days_left is None


def test_completion_before_anchor_raises():
    facts = {"arrest_date": ARREST, "custody_status": "custody",
             "court_appearance_date": "2026-01-09"}
    with pytest.raises(ValueError):
        evaluate(facts, today=date(2026, 2, 1))


def test_rule_with_two_deadline_units_is_rejected(tmp_path):
    bad = tmp_path / "rules.json"
    bad.write_text(
        '{"rules": [{"id": "x", "title": "x", "source": "x", "verified": false,'
        ' "anchor": "arrest_date", "deadline": {"months": 1, "days": 2}}]}',
        encoding="utf-8",
    )
    with pytest.raises(ValueError):
        load_rules(bad)


def test_rule_missing_a_required_key_is_rejected(tmp_path):
    bad = tmp_path / "rules.json"
    bad.write_text('{"rules": [{"id": "x", "title": "x", "source": "x", "anchor": "a", "deadline": {"days": 1}}]}',
                   encoding="utf-8")
    with pytest.raises(ValueError):
        load_rules(bad)


# --- the real rules.json ---------------------------------------------------

def test_real_rules_file_loads_and_every_rule_is_unverified():
    rules = load_rules(RULES_PATH)
    ids = {r["id"] for r in rules}
    assert ids == {
        "const_s35_custody_court",
        "const_s35_bail_court",
        "acja_s15_2_arrest_recorded",
        "acja_s30_1_police_bail",
        "acja_s296_remand_14_days",
        "acja_s296_2_extension",
        "acja_s296_4_show_cause_after_first_order",
        "acja_s296_4_show_cause_after_extension",
        "acja_s296_5_final_extension",
        "acja_s296_6_release",
    }
    assert all(r["verified"] is False for r in rules)


def test_unverified_flag_is_reported_in_results():
    facts = {"arrest_date": ARREST, "custody_status": "custody"}
    [r] = _custody(facts, date(2026, 2, 1))
    assert r.verified is False
    assert r.source.startswith("Constitution")


# --- the remaining s.296 steps (chained) -----------------------------------
# Remand order 2026-03-01: first order ends 2026-03-15 (14 days).
# Extension (s.296(2)) ends 2026-03-29 (14 days after the first order ends).
# Show-cause after extension (s.296(4)): 14 days after 2026-03-29 = 2026-04-12.
# Show-cause after first order (s.296(4)): 14 days after 2026-03-15 = 2026-03-29.

CHAIN_BASE = {"remand_order_date": "2026-03-01", "custody_status": "custody"}


def test_chain_not_extended_uses_first_order_end_for_show_cause():
    facts = {**CHAIN_BASE, "still_on_remand": True, "remand_extended": False}
    results = by_rule(evaluate(facts, today=date(2026, 3, 20)))
    assert results["acja_s296_remand_14_days"].deadline_date == date(2026, 3, 15)
    assert results["acja_s296_remand_14_days"].status == PASSED
    assert results["acja_s296_2_extension"].deadline_date == date(2026, 3, 29)
    assert results["acja_s296_4_show_cause_after_first_order"].deadline_date == date(2026, 3, 29)
    assert "acja_s296_4_show_cause_after_extension" not in results


def test_chain_extended_met_and_show_cause_runs_from_extension_end():
    facts = {**CHAIN_BASE, "still_on_remand": True, "remand_extended": True,
             "second_review_date": "2026-03-25"}
    results = by_rule(evaluate(facts, today=date(2026, 3, 30)))
    assert results["acja_s296_2_extension"].status == MET
    show_cause = results["acja_s296_4_show_cause_after_extension"]
    assert show_cause.deadline_date == date(2026, 4, 12)
    assert show_cause.status == UPCOMING
    assert show_cause.days_left == 13
    assert "acja_s296_4_show_cause_after_first_order" not in results


def test_extension_not_back_in_court_in_time_is_met_late():
    facts = {**CHAIN_BASE, "still_on_remand": True, "remand_extended": True,
             "second_review_date": "2026-03-30"}
    results = by_rule(evaluate(facts, today=date(2026, 4, 1)))
    assert results["acja_s296_2_extension"].status == MET_LATE


def test_final_extension_runs_from_show_cause_hearing_date():
    facts = {**CHAIN_BASE, "still_on_remand": True, "remand_extended": True,
             "second_review_date": "2026-03-25", "show_cause_hearing_date": "2026-04-01"}
    results = by_rule(evaluate(facts, today=date(2026, 4, 10)))
    final = results["acja_s296_5_final_extension"]
    assert final.deadline_date == date(2026, 4, 15)
    assert final.status == DUE_SOON
    assert final.days_left == 5


def test_final_extension_unknown_until_show_cause_hearing_is_recorded():
    facts = {**CHAIN_BASE, "still_on_remand": True, "remand_extended": True,
             "second_review_date": "2026-03-25"}
    results = by_rule(evaluate(facts, today=date(2026, 4, 10)))
    assert results["acja_s296_5_final_extension"].status == UNKNOWN


def test_release_deadline_is_end_of_final_extension_and_passes_without_release():
    facts = {**CHAIN_BASE, "still_on_remand": True, "remand_extended": True,
             "second_review_date": "2026-03-25", "show_cause_hearing_date": "2026-04-01"}
    results = by_rule(evaluate(facts, today=date(2026, 4, 16)))
    release = results["acja_s296_6_release"]
    assert release.deadline_date == date(2026, 4, 15)
    assert release.status == PASSED


def test_release_recorded_on_time_is_met():
    facts = {**CHAIN_BASE, "still_on_remand": True, "remand_extended": True,
             "second_review_date": "2026-03-25", "show_cause_hearing_date": "2026-04-01",
             "release_date": "2026-04-15"}
    results = by_rule(evaluate(facts, today=date(2026, 4, 20)))
    assert results["acja_s296_6_release"].status == MET


def test_arraignment_ends_the_show_cause_and_release_steps():
    facts = {**CHAIN_BASE, "still_on_remand": True, "remand_extended": True,
             "second_review_date": "2026-03-25", "show_cause_hearing_date": "2026-04-01",
             "arraignment_date": "2026-04-10"}
    results = by_rule(evaluate(facts, today=date(2026, 4, 20)))
    assert results["acja_s296_5_final_extension"].status == MET
    assert "acja_s296_6_release" not in results
    assert "acja_s296_4_show_cause_after_extension" not in results


def test_no_chain_rules_when_no_longer_on_remand():
    facts = {**CHAIN_BASE, "still_on_remand": False}
    ids = set(by_rule(evaluate(facts, today=date(2026, 3, 20))))
    chain = {"acja_s296_2_extension", "acja_s296_4_show_cause_after_first_order",
             "acja_s296_4_show_cause_after_extension", "acja_s296_5_final_extension",
             "acja_s296_6_release"}
    assert "acja_s296_remand_14_days" in ids  # the first-order rule still applies
    assert ids & chain == set()


# --- s.15(2) arrest recorded and s.30(1) police bail -----------------------

def test_s15_arrest_record_met_within_two_days():
    facts = {"arrest_date": "2026-03-01", "arrest_recorded_date": "2026-03-02"}
    results = by_rule(evaluate(facts, today=date(2026, 3, 5)))
    assert results["acja_s15_2_arrest_recorded"].deadline_date == date(2026, 3, 3)
    assert results["acja_s15_2_arrest_recorded"].status == MET


def test_s15_arrest_record_unknown_when_no_record_date_after_two_days():
    # The family may not be able to know the record date, so this is unknown, not passed.
    facts = {"arrest_date": "2026-03-01"}
    result = by_rule(evaluate(facts, today=date(2026, 3, 4)))["acja_s15_2_arrest_recorded"]
    assert result.status == UNKNOWN
    assert result.message == "Ask the police station"


def test_s30_police_bail_only_applies_to_non_capital_offences():
    base = {"arrest_date": "2026-03-01"}
    capital = by_rule(evaluate({**base, "capital_offence": True}, today=date(2026, 3, 2)))
    assert "acja_s30_1_police_bail" not in capital
    non_capital = by_rule(evaluate({**base, "capital_offence": False}, today=date(2026, 3, 2)))
    assert non_capital["acja_s30_1_police_bail"].deadline_date == date(2026, 3, 2)


def test_s30_police_bail_met_when_taken_to_court_or_bailed():
    facts = {"arrest_date": "2026-03-01", "capital_offence": False,
             "police_bail_or_court_date": "2026-03-02"}
    results = by_rule(evaluate(facts, today=date(2026, 3, 5)))
    assert results["acja_s30_1_police_bail"].status == MET


def test_every_acja_rule_quotes_its_section_with_a_pdf_page():
    acja = [r for r in load_rules(RULES_PATH) if r["source"].startswith("Administration of Criminal Justice Act")]
    assert len(acja) == 8  # s.15(2), s.30(1) and six s.296 steps
    for rule in acja:
        assert rule["quote"].strip(), rule["id"]
        assert "PDF page" in rule["quote_source"], rule["id"]

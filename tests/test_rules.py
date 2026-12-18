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
    [r] = evaluate(facts, today=date(2026, 2, 1))
    assert r.rule_id == "const_s35_custody_court"
    assert r.deadline_date == date(2026, 3, 10)
    assert r.status == UPCOMING
    assert r.days_left == 37


def test_custody_due_soon_seven_days_before_deadline():
    facts = {"arrest_date": ARREST, "custody_status": "custody"}
    [r] = evaluate(facts, today=date(2026, 3, 3))
    assert r.status == DUE_SOON
    assert r.days_left == 7


def test_custody_upcoming_eight_days_before_deadline():
    facts = {"arrest_date": ARREST, "custody_status": "custody"}
    [r] = evaluate(facts, today=date(2026, 3, 2))
    assert r.status == UPCOMING
    assert r.days_left == 8


def test_custody_due_soon_on_deadline_day():
    facts = {"arrest_date": ARREST, "custody_status": "custody"}
    [r] = evaluate(facts, today=date(2026, 3, 10))
    assert r.status == DUE_SOON
    assert r.days_left == 0


def test_custody_passed_day_after_deadline_without_court_date():
    facts = {"arrest_date": ARREST, "custody_status": "custody"}
    [r] = evaluate(facts, today=date(2026, 3, 11))
    assert r.status == PASSED
    assert r.days_left == -1


# --- met / met late ------------------------------------------------------

def test_met_when_court_date_is_on_deadline_day():
    facts = {"arrest_date": ARREST, "custody_status": "custody",
             "court_appearance_date": "2026-03-10"}
    [r] = evaluate(facts, today=date(2026, 6, 1))
    assert r.status == MET
    assert r.completed_on == date(2026, 3, 10)
    assert r.days_left is None


def test_met_late_when_court_date_is_after_deadline():
    facts = {"arrest_date": ARREST, "custody_status": "custody",
             "court_appearance_date": "2026-03-11"}
    [r] = evaluate(facts, today=date(2026, 6, 1))
    assert r.status == MET_LATE
    assert r.deadline_date == date(2026, 3, 10)
    assert r.completed_on == date(2026, 3, 11)


def test_completion_overrides_passed_status():
    facts = {"arrest_date": ARREST, "custody_status": "custody",
             "court_appearance_date": "2026-03-05"}
    [r] = evaluate(facts, today=date(2026, 3, 20))
    assert r.status == MET


def test_date_objects_are_accepted_as_well_as_iso_strings():
    facts = {"arrest_date": date(2026, 1, 10), "custody_status": "custody"}
    [r] = evaluate(facts, today=date(2026, 2, 1))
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
    assert by_rule(evaluate(facts, today=date(2026, 2, 1))).keys() == set()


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
    [r] = evaluate(facts, today=date(2026, 2, 1))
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
    assert ids == {"const_s35_custody_court", "const_s35_bail_court", "acja_s296_remand_14_days"}
    assert all(r["verified"] is False for r in rules)


def test_unverified_flag_is_reported_in_results():
    facts = {"arrest_date": ARREST, "custody_status": "custody"}
    [r] = evaluate(facts, today=date(2026, 2, 1))
    assert r.verified is False
    assert r.source.startswith("Constitution")

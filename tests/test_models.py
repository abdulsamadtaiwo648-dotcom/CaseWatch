"""Tests for the Case model, SQLite storage and the sample seed. Fixed dates, temporary databases."""

import sqlite3
from datetime import date

import pytest

from app.models import Case, connect, get_case, init_db, insert_case, list_cases
from app.rules import DUE_SOON, MET, PASSED, UNKNOWN, evaluate
from app.seed import SAMPLE_PATH, load_sample_cases, seed


@pytest.fixture
def conn(tmp_path):
    connection = connect(tmp_path / "test.db")
    init_db(connection)
    yield connection
    connection.close()


def make_case(code="SAMPLE-100", **overrides):
    fields = dict(case_code=code, custody_status="custody", arrest_date=date(2026, 1, 10))
    fields.update(overrides)
    return Case(**fields)


def test_insert_and_read_back_round_trips_dates(conn):
    case = make_case(court_appearance_date=date(2026, 3, 1))
    assert insert_case(conn, case) is True
    stored = get_case(conn, "SAMPLE-100")
    assert stored.arrest_date == date(2026, 1, 10)
    assert stored.court_appearance_date == date(2026, 3, 1)
    assert stored.remand_order_date is None
    assert stored.custody_status == "custody"


def test_duplicate_case_code_is_ignored(conn):
    assert insert_case(conn, make_case()) is True
    assert insert_case(conn, make_case(custody_status="bail")) is False
    assert len(list_cases(conn)) == 1
    assert get_case(conn, "SAMPLE-100").custody_status == "custody"


def test_custody_status_must_be_custody_or_bail(conn):
    # SQLite raises sqlite3.IntegrityError; Postgres raises a psycopg error. Both are database errors.
    errors = [sqlite3.IntegrityError]
    try:
        import psycopg
        errors.append(psycopg.Error)
    except ImportError:
        pass
    with pytest.raises(tuple(errors)):
        conn.execute(
            "INSERT INTO cases (case_code, custody_status) VALUES ('SAMPLE-BAD', 'released')"
        )


def test_invalid_date_string_is_rejected(conn):
    with pytest.raises(ValueError):
        insert_case(conn, make_case(arrest_date="10/01/2026"))


def test_facts_feed_the_rules_engine_with_iso_dates():
    case = make_case(court_appearance_date=date(2026, 3, 1))
    facts = case.facts()
    assert facts["arrest_date"] == "2026-01-10"
    assert facts["court_appearance_date"] == "2026-03-01"
    assert facts["custody_status"] == "custody"
    result = {r.rule_id: r for r in evaluate(facts, today=date(2026, 2, 1))}["const_s35_custody_court"]
    assert result.status == MET


def test_sample_file_has_three_made_up_cases_with_sample_codes():
    cases = load_sample_cases(SAMPLE_PATH)
    assert len(cases) == 3
    assert all(c.case_code.startswith("SAMPLE-") for c in cases)
    assert all(c.is_sample for c in cases)


def test_seed_inserts_three_cases_and_is_safe_to_rerun(tmp_path):
    db = tmp_path / "seed.db"
    assert seed(db_path=db) == 3
    assert seed(db_path=db) == 0  # second run adds nothing
    conn = connect(db)
    try:
        assert len(list_cases(conn)) == 3
    finally:
        conn.close()


def test_seeded_cases_give_expected_deadline_statuses(tmp_path):
    db = tmp_path / "seed.db"
    seed(db_path=db)
    conn = connect(db)
    try:
        today = date(2026, 12, 18)  # fixed "today" for the check

        def statuses(code):
            return {r.rule_id: r.status for r in evaluate(get_case(conn, code).facts(), today=today)}

        # Court date 2026-10-15 is before the 2-month deadline 2026-11-01: met.
        # The record-of-arrest rule (s.15(2)) applies to any case with an arrest date.
        # With no record date the family may not know it, so it is unknown ("ask the police station").
        assert statuses("SAMPLE-001") == {
            "const_s35_custody_court": MET,
            "acja_s15_2_arrest_recorded": UNKNOWN,
            "acja_s296_remand_14_days": DUE_SOON,  # remand 2026-12-07: the 14-day review is due 2026-12-21
        }
        # Custody from 2026-10-20: deadline 2026-12-20, two days after `today`: due soon.
        assert statuses("SAMPLE-002") == {
            "const_s35_custody_court": DUE_SOON,
            "acja_s15_2_arrest_recorded": UNKNOWN,
        }
        # Bail from 2026-06-05: 3-month deadline 2026-09-05 has passed with no court date.
        assert statuses("SAMPLE-003") == {
            "const_s35_bail_court": PASSED,
            "acja_s15_2_arrest_recorded": UNKNOWN,
        }
    finally:
        conn.close()

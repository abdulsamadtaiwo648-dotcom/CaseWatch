"""Tests for the extra facts a case can hold, and the list of saved cases. Every name and date is made up."""

import os
import sqlite3

import pytest
from fastapi.testclient import TestClient

from app import models
from app.main import app

client = TestClient(app, headers={"X-Device-Key": "test-device-key-0001"})


@pytest.fixture(autouse=True)
def temp_db(tmp_path, monkeypatch):
    monkeypatch.setattr(models, "DB_PATH", tmp_path / "facts.db")
    yield tmp_path / "facts.db"


def _case(code, **overrides):
    body = {"case_code": code, "custody_status": "custody", "pin": "1234", "arrest_date": "2026-03-03"}
    body.update(overrides)
    return client.post("/cases", json=body)


def _rule_ids(case_id, today="2026-03-10"):
    data = client.get(f"/cases/{case_id}/clock", params={"today": today}).json()
    return {d["rule_id"] for d in data["deadlines"]}


def test_police_bail_rule_only_appears_once_capital_offence_is_answered():
    unknown = _case("SAMPLE-FACT-1").json()["id"]
    answered = _case("SAMPLE-FACT-2", capital_offence=False).json()["id"]
    assert "acja_s30_1_police_bail" not in _rule_ids(unknown)
    assert "acja_s30_1_police_bail" in _rule_ids(answered)


def test_remand_rules_need_the_remand_order_and_the_still_on_remand_answer():
    case_id = _case("SAMPLE-FACT-3", remand_order_date="2026-03-06", still_on_remand=True).json()["id"]
    ids = _rule_ids(case_id)
    assert "acja_s296_remand_14_days" in ids
    assert "acja_s296_2_extension" in ids


def test_extra_facts_round_trip_through_the_api():
    response = _case("SAMPLE-FACT-4", capital_offence=False, still_on_remand=True,
                     remand_extended=False, release_date="2026-04-01")
    data = response.json()
    assert data["capital_offence"] is False
    assert data["still_on_remand"] is True
    assert data["remand_extended"] is False
    assert data["release_date"] == "2026-04-01"


def test_unanswered_facts_come_back_as_null():
    data = _case("SAMPLE-FACT-5").json()
    assert data["capital_offence"] is None
    assert data["arraignment_date"] is None


def test_list_returns_saved_cases_and_the_samples():
    _case("SAMPLE-LIST-A")
    _case("SAMPLE-LIST-B")
    codes = [c["case_code"] for c in client.get("/cases").json()["cases"]]
    # Sample cases are shared with every device, so only this test's own cases are compared.
    assert [c for c in codes if c.startswith("SAMPLE-LIST")] == ["SAMPLE-LIST-A", "SAMPLE-LIST-B"]


@pytest.mark.skipif(bool(os.getenv("POSTGRES_URL") or os.getenv("DATABASE_URL")),
                    reason="builds an old SQLite file; the SQLite path is tested without POSTGRES_URL")
def test_a_database_from_before_the_new_columns_is_migrated(temp_db):
    old = sqlite3.connect(temp_db)
    old.executescript(
        "CREATE TABLE cases (id INTEGER PRIMARY KEY AUTOINCREMENT, case_code TEXT NOT NULL UNIQUE,"
        " custody_status TEXT NOT NULL, arrest_date TEXT, court_appearance_date TEXT,"
        " remand_order_date TEXT, remand_review_date TEXT, is_sample INTEGER NOT NULL DEFAULT 1);"
        " INSERT INTO cases (case_code, custody_status, arrest_date, is_sample)"
        " VALUES ('SAMPLE-OLD-2', 'custody', '2026-03-03', 1);"
    )
    old.commit()
    old.close()
    conn = models.connect(temp_db)
    models.init_db(conn)
    columns = {row["name"] for row in conn.execute("PRAGMA table_info(cases)")}
    assert {"capital_offence", "still_on_remand", "release_date", "helper_relation"} <= columns
    assert models.get_case(conn, "SAMPLE-OLD-2").capital_offence is None
    conn.close()


def test_arrest_time_is_stored_and_does_not_change_the_deadlines():
    with_time = _case("SAMPLE-TIME-1", arrest_time="14:30").json()
    without = _case("SAMPLE-TIME-2").json()
    assert with_time["arrest_time"] == "14:30"
    assert without["arrest_time"] is None
    assert _rule_ids(with_time["id"]) == _rule_ids(without["id"])


def test_a_bad_arrest_time_is_refused():
    assert _case("SAMPLE-TIME-3", arrest_time="25:99").status_code == 422


def test_list_is_never_empty_on_a_fresh_database():
    codes = [c["case_code"] for c in client.get("/cases").json()["cases"]]
    assert {"SAMPLE-001", "SAMPLE-002", "SAMPLE-003"} <= set(codes)


def test_a_saved_case_is_listed_after_the_samples_are_added():
    saved = _case("SAMPLE-LIST-C").json()
    cases = client.get("/cases").json()["cases"]
    assert any(c["id"] == saved["id"] for c in cases)

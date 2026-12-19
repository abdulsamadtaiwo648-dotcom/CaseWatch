"""Tests for POST /cases and GET /cases/{id}/clock, and rules.days_overdue.
Each test uses its own temporary database. Every name, code and date here is made up."""

from datetime import date

import pytest
from fastapi.testclient import TestClient

from app import models, rules
from app.main import app

client = TestClient(app, headers={"X-Device-Key": "test-device-key-0001"})


@pytest.fixture(autouse=True)
def temp_db(tmp_path, monkeypatch):
    db = tmp_path / "cases.db"
    monkeypatch.setattr(models, "DB_PATH", db)
    yield db


def _body(**overrides):
    body = {
        "case_code": "SAMPLE-API-1",
        "custody_status": "custody", "pin": "1234",
        "arrest_date": "2026-03-03",
    }
    body.update(overrides)
    return body


def _clock(case_id, today):
    return client.get(f"/cases/{case_id}/clock", params={"today": today})


def _deadline(clock_json, rule_id):
    return next(d for d in clock_json["deadlines"] if d["rule_id"] == rule_id)


# --- POST /cases -------------------------------------------------------------

def test_post_saves_a_sample_case_and_returns_201():
    response = client.post("/cases", json=_body())
    assert response.status_code == 201
    data = response.json()
    assert data["id"] >= 1
    assert data["case_code"] == "SAMPLE-API-1"
    assert data["arrest_date"] == "2026-03-03"
    assert data["court_appearance_date"] is None
    assert data["is_sample"] is True


def test_post_duplicate_case_code_is_409():
    assert client.post("/cases", json=_body()).status_code == 201
    response = client.post("/cases", json=_body())
    assert response.status_code == 409


def test_post_refuses_a_real_case():
    response = client.post("/cases", json=_body(is_sample=False))
    assert response.status_code == 422


def test_post_rejects_an_invalid_date():
    response = client.post("/cases", json=_body(arrest_date="3 March 2026"))
    assert response.status_code == 422


def test_post_rejects_an_unknown_custody_status():
    response = client.post("/cases", json=_body(custody_status="released"))
    assert response.status_code == 422


# --- GET /cases/{id}/clock ----------------------------------------------------

def test_clock_for_missing_case_is_404():
    response = _clock(999, "2026-03-10")
    assert response.status_code == 404


def test_clock_lists_deadlines_with_status_and_days_overdue():
    case_id = client.post("/cases", json=_body()).json()["id"]
    response = _clock(case_id, "2026-03-10")
    assert response.status_code == 200
    data = response.json()
    assert data["case_id"] == case_id
    assert data["today"] == "2026-03-10"
    assert data["notice"] == "This is guidance, not legal advice."

    # Arrest recorded within 48 hours: with no record date the family may not know it, so it is unknown.
    recorded = _deadline(data, "acja_s15_2_arrest_recorded")
    assert recorded["status"] == "unknown"
    assert recorded["message"] == "Ask the police station"
    assert recorded["deadline_date"] == "2026-03-05"
    assert recorded["days_left"] == -5
    assert recorded["days_overdue"] == 0  # unknown is not counted as overdue

    # Court within 2 months of arrest (custody): due 3 May, still ahead on 10 March.
    court = _deadline(data, "const_s35_custody_court")
    assert court["status"] == "upcoming"
    assert court["deadline_date"] == "2026-05-03"
    assert court["days_overdue"] == 0


def test_clock_omits_rules_that_do_not_apply():
    case_id = client.post("/cases", json=_body()).json()["id"]
    data = _clock(case_id, "2026-03-10").json()
    rule_ids = {d["rule_id"] for d in data["deadlines"]}
    assert "const_s35_bail_court" not in rule_ids          # custody, not bail
    assert "acja_s296_remand_14_days" not in rule_ids      # no remand order yet


def test_clock_defaults_today_to_the_lagos_date(monkeypatch):
    monkeypatch.setattr(rules, "lagos_today", lambda now=None: date(2026, 12, 18))
    case_id = client.post("/cases", json=_body()).json()["id"]
    data = client.get(f"/cases/{case_id}/clock").json()
    assert data["today"] == "2026-12-18"


def test_clock_with_no_arrest_date_reports_unknown():
    case_id = client.post("/cases", json=_body(arrest_date=None)).json()["id"]
    data = _clock(case_id, "2026-03-10").json()
    assert data["deadlines"], "rules that apply should still be listed"
    assert {d["status"] for d in data["deadlines"]} == {"unknown"}
    assert all(d["deadline_date"] is None and d["days_overdue"] == 0 for d in data["deadlines"])


# --- rules.days_overdue ------------------------------------------------------

def _result(status, days_left):
    return rules.DeadlineResult(
        rule_id="r", title="t", source="s", verified=False,
        deadline_date=date(2026, 3, 5), status=status,
        completed_on=None, days_left=days_left,
    )


def test_days_overdue_counts_days_since_a_passed_deadline():
    assert rules.days_overdue(_result(rules.PASSED, -5)) == 5


def test_days_overdue_is_zero_for_anything_not_passed():
    assert rules.days_overdue(_result(rules.UPCOMING, 20)) == 0
    assert rules.days_overdue(_result(rules.DUE_SOON, 3)) == 0
    assert rules.days_overdue(_result(rules.MET, None)) == 0
    assert rules.days_overdue(_result(rules.MET_LATE, None)) == 0
    assert rules.days_overdue(_result(rules.UNKNOWN, None)) == 0

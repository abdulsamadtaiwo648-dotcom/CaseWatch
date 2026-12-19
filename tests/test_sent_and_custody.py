"""Tests for days in custody and for recording a request as sent. Every name, code and date is made up."""

from datetime import date

import pytest
from fastapi.testclient import TestClient

from app import models, rules
from app.main import app

client = TestClient(app, headers={"X-Device-Key": "test-device-key-0001"})


@pytest.fixture(autouse=True)
def temp_db(tmp_path, monkeypatch):
    monkeypatch.setattr(models, "DB_PATH", tmp_path / "sent.db")
    yield


def _case_id(code="SAMPLE-SENT-1", **overrides):
    body = {"case_code": code, "custody_status": "custody", "pin": "1234", "arrest_date": "2026-03-03"}
    body.update(overrides)
    return client.post("/cases", json=body).json()["id"]


def test_days_in_custody_counts_from_arrest():
    assert rules.days_in_custody(date(2026, 3, 3), "custody", date(2026, 3, 10)) == 7


def test_days_in_custody_is_none_on_bail_or_without_an_arrest_date():
    assert rules.days_in_custody(date(2026, 3, 3), "bail", date(2026, 3, 10)) is None
    assert rules.days_in_custody(None, "custody", date(2026, 3, 10)) is None


def test_days_in_custody_never_goes_negative():
    assert rules.days_in_custody(date(2026, 3, 10), "custody", date(2026, 3, 3)) == 0


def test_clock_returns_days_in_custody():
    case_id = _case_id()
    data = client.get(f"/cases/{case_id}/clock", params={"today": "2026-03-10"}).json()
    assert data["days_in_custody"] == 7


def test_mark_sent_records_office_text_and_time():
    case_id = _case_id()
    response = client.post(f"/cases/{case_id}/actions/sent", json={
        "rule_id": "acja_s15_2_arrest_recorded", "office": "human_rights", "draft_text": "Dear sir, ...",
    })
    assert response.status_code == 201
    data = response.json()
    assert data["office"] == "human_rights"
    assert data["draft_text"] == "Dear sir, ..."
    assert data["sent_at"].endswith("+00:00")
    listed = client.get(f"/cases/{case_id}/sent").json()["sent"]
    assert [s["id"] for s in listed] == [data["id"]]


def test_mark_sent_refuses_an_unknown_office_and_an_empty_text():
    case_id = _case_id()
    bad_office = client.post(f"/cases/{case_id}/actions/sent", json={
        "rule_id": "x", "office": "the ministry", "draft_text": "text"})
    empty = client.post(f"/cases/{case_id}/actions/sent", json={
        "rule_id": "x", "office": "court", "draft_text": ""})
    assert bad_office.status_code == 422
    assert empty.status_code == 422


def test_mark_sent_for_unknown_case_is_404():
    response = client.post("/cases/999/actions/sent", json={
        "rule_id": "x", "office": "court", "draft_text": "text"})
    assert response.status_code == 404

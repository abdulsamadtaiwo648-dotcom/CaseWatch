"""Per-device case access: a case belongs to the device that created it, and another device can open it
only with the case code and its PIN. Device keys are made up for these tests and never reach the AI.
Every name, code and date here is made up."""

import pytest
from fastapi.testclient import TestClient

from app import models
from app.main import app

DEVICE_A = {"X-Device-Key": "test-device-key-AAAA-0001"}
DEVICE_B = {"X-Device-Key": "test-device-key-BBBB-0002"}


@pytest.fixture(autouse=True)
def temp_db(tmp_path, monkeypatch):
    monkeypatch.setattr(models, "DB_PATH", tmp_path / "devices.db")
    yield


def _client(headers=None):
    return TestClient(app, headers=headers or {})


def _new_case(client, code="DEV-TEST-1", pin="4821"):
    return client.post("/cases", json={"case_code": code, "custody_status": "custody",
                                       "pin": pin, "arrest_date": "2026-03-03"})


def _codes(client):
    return [c["case_code"] for c in client.get("/cases").json()["cases"]]


def test_a_device_sees_its_own_case_and_not_another_devices_case():
    a, b = _client(DEVICE_A), _client(DEVICE_B)
    assert _new_case(a, "DEV-TEST-1").status_code == 201
    assert "DEV-TEST-1" in _codes(a)
    assert "DEV-TEST-1" not in _codes(b)


def test_another_device_cannot_read_a_case_by_id():
    a, b = _client(DEVICE_A), _client(DEVICE_B)
    case_id = _new_case(a, "DEV-TEST-2").json()["id"]
    assert a.get(f"/cases/{case_id}/clock", params={"today": "2026-03-10"}).status_code == 200
    assert b.get(f"/cases/{case_id}/clock", params={"today": "2026-03-10"}).status_code == 404


def test_samples_are_visible_to_every_device():
    b = _client(DEVICE_B)
    cases = b.get("/cases").json()["cases"]
    assert any(c["is_sample"] for c in cases)


def test_the_list_and_case_routes_refuse_a_request_without_a_device_key():
    anonymous = _client()
    assert anonymous.get("/cases").status_code == 401
    assert anonymous.post("/cases", json={"case_code": "DEV-NOKEY", "custody_status": "custody",
                                          "pin": "4821"}).status_code == 401


def test_a_short_device_key_is_refused():
    assert _client({"X-Device-Key": "short"}).get("/cases").status_code == 401


def test_open_case_with_the_right_code_and_pin_grants_access():
    a = _client(DEVICE_A)
    _new_case(a, "DEV-TEST-3", pin="4821")
    b = _client(DEVICE_B)
    response = b.post("/cases/open", json={"case_code": "DEV-TEST-3", "pin": "4821"})
    assert response.status_code == 200
    assert "DEV-TEST-3" in _codes(b)


def test_open_case_with_the_wrong_pin_is_404_and_grants_nothing():
    a = _client(DEVICE_A)
    _new_case(a, "DEV-TEST-4", pin="4821")
    b = _client(DEVICE_B)
    response = b.post("/cases/open", json={"case_code": "DEV-TEST-4", "pin": "0000"})
    assert response.status_code == 404
    assert "DEV-TEST-4" not in _codes(b)


def test_open_case_with_an_unknown_code_is_404():
    response = _client(DEVICE_B).post("/cases/open", json={"case_code": "DEV-NONE-9", "pin": "4821"})
    assert response.status_code == 404


def test_open_case_refuses_a_pin_that_is_not_4_to_6_digits():
    a = _client(DEVICE_A)
    _new_case(a, "DEV-TEST-5", pin="4821")
    response = _client(DEVICE_B).post("/cases/open", json={"case_code": "DEV-TEST-5", "pin": "abc"})
    assert response.status_code == 422


def test_creating_a_case_without_a_pin_is_refused():
    response = _client(DEVICE_A).post("/cases", json={"case_code": "DEV-TEST-6", "custody_status": "custody"})
    assert response.status_code == 422


def test_the_pin_is_stored_as_a_salted_hash_and_the_device_key_is_stored_as_a_hash():
    a = _client(DEVICE_A)
    _new_case(a, "DEV-TEST-7", pin="4821")
    conn = models.connect(models.DB_PATH)
    case = models.get_case(conn, "DEV-TEST-7")
    conn.close()
    assert case.pin_hash.startswith("pbkdf2_sha256$")
    assert "4821" not in case.pin_hash
    assert DEVICE_A["X-Device-Key"] not in (case.owner_hash or "")
    assert case.owner_hash
    # The PIN and hashes never come back in the JSON.
    body = a.get("/cases").json()["cases"]
    mine = next(c for c in body if c["case_code"] == "DEV-TEST-7")
    assert "pin_hash" not in mine and "owner_hash" not in mine and "pin" not in mine

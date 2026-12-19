"""After 5 wrong PIN tries a case refuses every PIN for 15 minutes. Made-up codes, PINs and devices."""

from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app import access, models
from app.main import app

OWNER = TestClient(app, headers={"X-Device-Key": "owner-device-key-LOCK-0001"})
OTHER = TestClient(app, headers={"X-Device-Key": "other-device-key-LOCK-0002"})


@pytest.fixture(autouse=True)
def temp_db(tmp_path, monkeypatch):
    monkeypatch.setattr(models, "DB_PATH", tmp_path / "lock.db")
    OWNER.post("/cases", json={"case_code": "LOCK-0001", "custody_status": "custody", "pin": "4821"})
    yield


def _open(pin, code="LOCK-0001", client=OTHER):
    return client.post("/cases/open", json={"case_code": code, "pin": pin})


def _expire_lock():
    conn = models.connect(models.DB_PATH)
    past = (datetime.now(timezone.utc) - timedelta(minutes=1)).isoformat(timespec="seconds")
    conn.execute("UPDATE cases SET locked_until = ? WHERE case_code = ?", (past, "LOCK-0001"))
    conn.commit()
    conn.close()


def test_five_wrong_pins_lock_the_case_even_for_the_right_pin():
    for i in range(access.PIN_MAX_FAILURES):
        assert _open(f"{i:04d}").status_code == 404
    locked = _open("4821")
    assert locked.status_code == 423
    assert "try again in" in locked.json()["detail"]


def test_a_locked_case_refuses_wrong_pins_too_and_says_so_only_in_the_same_way():
    for i in range(access.PIN_MAX_FAILURES):
        _open(f"{i:04d}")
    assert _open("9999").status_code == 423


def test_four_wrong_pins_do_not_lock_the_case():
    for i in range(access.PIN_MAX_FAILURES - 1):
        _open(f"{i:04d}")
    assert _open("4821").status_code == 200


def test_a_right_pin_clears_the_count_so_wrong_tries_start_again():
    for i in range(access.PIN_MAX_FAILURES - 1):
        _open(f"{i:04d}")
    assert _open("4821").status_code == 200
    for i in range(access.PIN_MAX_FAILURES - 1):
        assert _open(f"{i:04d}", client=OWNER).status_code == 404
    assert _open("4821", client=OWNER).status_code == 200


def test_the_case_opens_again_after_the_lock_time_has_passed():
    for i in range(access.PIN_MAX_FAILURES):
        _open(f"{i:04d}")
    _expire_lock()
    assert _open("4821").status_code == 200


def test_the_lock_is_per_case_so_another_case_is_not_affected():
    OWNER.post("/cases", json={"case_code": "LOCK-0002", "custody_status": "custody", "pin": "1357"})
    for i in range(access.PIN_MAX_FAILURES):
        _open(f"{i:04d}")
    assert _open("1357", code="LOCK-0002").status_code == 200


def test_the_wrong_tries_and_lock_are_stored_on_the_case_not_in_the_response():
    for i in range(access.PIN_MAX_FAILURES):
        _open(f"{i:04d}")
    conn = models.connect(models.DB_PATH)
    case = models.get_case(conn, "LOCK-0001")
    conn.close()
    assert case.failed_pin_attempts == access.PIN_MAX_FAILURES
    assert case.locked_until is not None
    assert "locked_until" not in OWNER.get("/cases").text

"""Case codes: the server gives KW-0001, KW-0002, ... when none is sent. Every name and date is made up."""

import pytest
from fastapi.testclient import TestClient

from app import models
from app.main import app

client = TestClient(app, headers={"X-Device-Key": "test-device-key-0001"})


@pytest.fixture(autouse=True)
def temp_db(tmp_path, monkeypatch):
    monkeypatch.setattr(models, "DB_PATH", tmp_path / "codes.db")
    yield


def _new_case(**overrides):
    body = {"custody_status": "custody", "pin": "1234", "arrest_date": "2026-03-03"}
    body.update(overrides)
    return client.post("/cases", json=body)


def test_the_first_case_without_a_code_is_kw_0001():
    response = _new_case()
    assert response.status_code == 201
    assert response.json()["case_code"] == "KW-0001"


def test_codes_count_up_from_the_last_one():
    _new_case()
    assert _new_case().json()["case_code"] == "KW-0002"
    assert _new_case().json()["case_code"] == "KW-0003"


def test_sample_codes_do_not_affect_the_sequence():
    client.post("/cases", json={"case_code": "SAMPLE-DEMO-9", "custody_status": "custody", "pin": "1234", "arrest_date": "2026-03-03"})
    assert _new_case().json()["case_code"] == "KW-0001"


def test_a_code_sent_by_the_client_is_kept():
    response = client.post("/cases", json={"case_code": "KW-0042", "custody_status": "custody", "pin": "1234", "arrest_date": "2026-03-03"})
    assert response.json()["case_code"] == "KW-0042"


def test_codes_go_past_9999_without_breaking_the_format():
    conn = models.connect(models.DB_PATH)
    models.init_db(conn)
    conn.execute("INSERT INTO cases (case_code, custody_status, is_sample) VALUES ('KW-9999', 'custody', 1)")
    conn.commit()
    assert models.next_case_code(conn) == "KW-10000"
    conn.close()

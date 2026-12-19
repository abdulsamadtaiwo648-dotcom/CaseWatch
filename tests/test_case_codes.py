"""Case codes: random, non-sequential, format KW-XXXX-XX, with no O, 0, I or 1. Every name and date is made up."""

import re

import pytest
from fastapi.testclient import TestClient

from app import models
from app.main import app

client = TestClient(app, headers={"X-Device-Key": "test-device-key-0001"})
FORMAT = re.compile(r"^KW-[A-HJ-NP-Z2-9]{4}-[A-HJ-NP-Z2-9]{2}$")


@pytest.fixture(autouse=True)
def temp_db(tmp_path, monkeypatch):
    monkeypatch.setattr(models, "DB_PATH", tmp_path / "codes.db")
    yield


def _new_case(**overrides):
    body = {"custody_status": "custody", "pin": "1234", "arrest_date": "2026-03-03"}
    body.update(overrides)
    return client.post("/cases", json=body)


def test_a_new_case_gets_a_code_in_the_random_format():
    response = _new_case()
    assert response.status_code == 201
    assert FORMAT.match(response.json()["case_code"])


def test_codes_are_not_sequential():
    codes = [_new_case().json()["case_code"] for _ in range(5)]
    assert len(set(codes)) == 5
    assert codes != sorted(codes)
    assert not any(re.fullmatch(r"KW-\d{4}", code) for code in codes)


def test_the_alphabet_has_no_look_alike_characters():
    for ch in "O0I1":
        assert ch not in models.CASE_CODE_ALPHABET
    assert all(FORMAT.match(models.random_case_code()) for _ in range(200))


def test_a_collision_is_retried_until_a_free_code_is_found(monkeypatch):
    taken = "KW-AAAA-22"
    conn = models.connect(models.DB_PATH)
    models.init_db(conn)
    conn.execute("INSERT INTO cases (case_code, custody_status, is_sample) VALUES (?, 'custody', 0)", (taken,))
    conn.commit()
    sequence = iter([taken, taken, "KW-BBBB-33"])
    monkeypatch.setattr(models, "random_case_code", lambda: next(sequence))
    assert models.next_case_code(conn) == "KW-BBBB-33"
    conn.close()


def test_the_server_gives_up_rather_than_reuse_a_code(monkeypatch):
    conn = models.connect(models.DB_PATH)
    models.init_db(conn)
    conn.execute("INSERT INTO cases (case_code, custody_status, is_sample) VALUES ('KW-AAAA-22', 'custody', 0)")
    conn.commit()
    monkeypatch.setattr(models, "random_case_code", lambda: "KW-AAAA-22")
    with pytest.raises(RuntimeError):
        models.next_case_code(conn, attempts=3)
    conn.close()


def test_an_older_sequential_code_still_opens_its_case():
    conn = models.connect(models.DB_PATH)
    models.init_db(conn)
    conn.execute("INSERT INTO cases (case_code, custody_status, is_sample, owner_hash, pin_hash) "
                 "VALUES ('KW-0001', 'custody', 0, NULL, ?)", (__import__("app.access", fromlist=["hash_pin"]).hash_pin("4821"),))
    conn.commit()
    conn.close()
    other = TestClient(app, headers={"X-Device-Key": "other-device-key-CODE-0001"})
    response = other.post("/cases/open", json={"case_code": "KW-0001", "pin": "4821"})
    assert response.status_code == 200


def test_a_code_sent_by_the_client_is_kept():
    response = client.post("/cases", json={"case_code": "KW-0042", "custody_status": "custody", "pin": "1234", "arrest_date": "2026-03-03"})
    assert response.json()["case_code"] == "KW-0042"


def test_twenty_new_cases_never_get_sequential_codes():
    codes = [_new_case().json()["case_code"] for _ in range(20)]
    assert len(set(codes)) == 20
    assert all(FORMAT.match(code) for code in codes)
    numbers = [int(code.replace("-", "")[2:], 36) for code in codes]
    consecutive = sum(1 for a, b in zip(numbers, numbers[1:]) if abs(a - b) <= 1)
    assert consecutive == 0
    assert codes != sorted(codes)


def test_the_code_is_made_with_the_secrets_module(monkeypatch):
    original_choice = models.secrets.choice
    used = []

    def recording_choice(seq):
        used.append(seq)
        return original_choice(seq)

    monkeypatch.setattr(models.secrets, "choice", recording_choice)
    models.random_case_code()
    assert used and set(used[0]) == set(models.CASE_CODE_ALPHABET)

"""The place of arrest is saved on its own, and is not the place held. Every place here is made up."""

import pytest
from fastapi.testclient import TestClient

from app import models
from app.main import app

client = TestClient(app, headers={"X-Device-Key": "test-device-key-PLACE-0001"})


@pytest.fixture(autouse=True)
def temp_db(tmp_path, monkeypatch):
    monkeypatch.setattr(models, "DB_PATH", tmp_path / "place.db")
    yield


def _case(code, **extra):
    body = {"case_code": code, "custody_status": "custody", "pin": "1234", "arrest_date": "2026-03-03"}
    body.update(extra)
    return client.post("/cases", json=body)


def test_place_of_arrest_is_saved_and_returned():
    data = _case("PLACE-1", place_of_arrest="Tanke, Ilorin").json()
    assert data["place_of_arrest"] == "Tanke, Ilorin"


def test_place_held_is_kept_separate_from_place_of_arrest():
    data = _case("PLACE-2", place_of_arrest="Tanke", place_held="Ilorin Division station").json()
    assert data["place_of_arrest"] == "Tanke"
    assert data["place_held"] == "Ilorin Division station"


def test_place_of_arrest_is_not_copied_into_place_held():
    data = _case("PLACE-3", place_of_arrest="Tanke").json()
    assert data["place_of_arrest"] == "Tanke"
    assert data["place_held"] in (None, "")


def test_place_of_arrest_is_optional():
    assert _case("PLACE-4").json()["place_of_arrest"] is None


def test_place_of_arrest_is_limited_in_length():
    assert _case("PLACE-5", place_of_arrest="x" * 201).status_code == 422

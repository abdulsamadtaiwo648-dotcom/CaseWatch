import os
"""Tests for the helper relation on cases, the database migration, and the served screens.
Every name, code and date here is made up."""

import sqlite3
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app import models
from app.main import app

client = TestClient(app, headers={"X-Device-Key": "test-device-key-0001"})


@pytest.fixture(autouse=True)
def temp_db(tmp_path, monkeypatch):
    monkeypatch.setattr(models, "DB_PATH", tmp_path / "frontend.db")
    yield tmp_path / "frontend.db"


def _body(code="SAMPLE-UI-1", **overrides):
    body = {"case_code": code, "custody_status": "custody", "pin": "1234", "arrest_date": "2026-03-03", "helper_relation": "parent"}
    body.update(overrides)
    return body


def test_relation_is_saved_and_returned():
    data = client.post("/cases", json=_body()).json()
    assert data["helper_relation"] == "parent"
    again = client.get(f"/cases/{data['id']}/clock").status_code
    assert again == 200


def test_relation_is_optional():
    data = client.post("/cases", json=_body(helper_relation=None)).json()
    assert data["helper_relation"] is None


def test_unknown_relation_is_422():
    assert client.post("/cases", json=_body(helper_relation="cousin")).status_code == 422


def test_every_relation_on_the_form_is_accepted():
    for index, relation in enumerate(["parent", "child", "sibling", "spouse", "friend", "lawyer", "other"]):
        response = client.post("/cases", json=_body(code=f"SAMPLE-REL-{index}", helper_relation=relation))
        assert response.status_code == 201, relation


@pytest.mark.skipif(bool(os.getenv("POSTGRES_URL") or os.getenv("DATABASE_URL")),
                    reason="builds an old SQLite file; the SQLite path is tested without POSTGRES_URL")
def test_database_made_before_the_column_is_migrated(temp_db):
    old = sqlite3.connect(temp_db)
    old.executescript(
        "CREATE TABLE cases (id INTEGER PRIMARY KEY AUTOINCREMENT, case_code TEXT NOT NULL UNIQUE,"
        " custody_status TEXT NOT NULL, arrest_date TEXT, court_appearance_date TEXT,"
        " remand_order_date TEXT, remand_review_date TEXT, is_sample INTEGER NOT NULL DEFAULT 1);"
        " INSERT INTO cases (case_code, custody_status, arrest_date, is_sample)"
        " VALUES ('SAMPLE-OLD-1', 'custody', '2026-03-03', 1);"
    )
    old.commit()
    old.close()
    conn = models.connect(temp_db)
    models.init_db(conn)
    columns = {row["name"] for row in conn.execute("PRAGMA table_info(cases)")}
    assert "helper_relation" in columns
    old_case = models.get_case(conn, "SAMPLE-OLD-1")
    assert old_case is not None and old_case.helper_relation is None
    conn.close()


def test_the_home_page_serves_the_react_build_when_it_exists():
    # With frontend/dist built, the backend serves it at "/". Without it, the older page in static/.
    root = Path(__file__).resolve().parent.parent
    served_dir = root / "frontend" / "dist" if (root / "frontend" / "dist" / "index.html").exists() else root / "static"
    response = client.get("/")
    assert response.status_code == 200
    assert response.text == (served_dir / "index.html").read_text(encoding="utf-8")
    assert "width=device-width" in response.text

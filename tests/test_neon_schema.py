"""db/schema.sql (Neon Postgres) must match app/models.py: the same tables and columns, and no SQLite-only syntax."""

import os
import re
from pathlib import Path

import pytest

from app import models

SCHEMA_FILE = Path(__file__).resolve().parent.parent / "db" / "schema.sql"


def _schema_text():
    return SCHEMA_FILE.read_text(encoding="utf-8")


def _tables_and_columns(sql):
    tables = {}
    for name, body in re.findall(r"CREATE TABLE IF NOT EXISTS (\w+) \((.*?)\n\);", sql, flags=re.S):
        columns = set()
        for line in body.splitlines():
            word = line.strip().split(" ")[0]
            if word and word not in ("PRIMARY", "UNIQUE", "CHECK", "--") and not word.startswith("--"):
                columns.add(word.rstrip(","))
        tables[name] = columns
    for table, column in re.findall(r"ALTER TABLE (\w+) ADD COLUMN IF NOT EXISTS (\w+)", sql):
        tables.setdefault(table, set()).add(column)
    return tables


def test_the_file_has_the_same_tables_as_the_app():
    tables = _tables_and_columns(_schema_text())
    assert set(tables) == {"cases", "case_access", "sent_requests"}


def test_the_cases_columns_match_the_app():
    cases = _tables_and_columns(_schema_text())["cases"]
    app_columns = {
        "id", "case_code", "custody_status", "is_sample", "helper_relation",
        *models.DATE_FIELDS, *models.BOOL_FIELDS, models.ARREST_TIME_FIELD,
        "place_of_arrest", "place_held", "owner_hash", "pin_hash",
        "failed_pin_attempts", "locked_until",
    }
    assert cases == app_columns


def test_every_column_the_app_adds_is_in_the_file():
    cases = _tables_and_columns(_schema_text())["cases"]
    assert set(models.EXTRA_COLUMNS) <= cases


def test_the_file_uses_postgres_syntax_not_sqlite():
    sql = _schema_text()
    for sqlite_only in ("AUTOINCREMENT", "PRAGMA", "datetime('now')", "IF NOT EXISTS (SELECT"):
        assert sqlite_only not in sql, sqlite_only
    assert "SERIAL PRIMARY KEY" in sql


def test_the_file_stores_no_phone_numbers_and_no_complaint_text():
    tables = _tables_and_columns(_schema_text())
    assert not any("phone" in t or "complaint" in t for t in tables)
    assert not any("phone" in c or "complaint" in c for cols in tables.values() for c in cols)


@pytest.mark.skipif(not (os.getenv("POSTGRES_URL") or os.getenv("DATABASE_URL")),
                    reason="runs the file on a Postgres database when one is configured")
def test_the_file_runs_on_postgres_and_can_run_twice():
    import psycopg

    url = os.getenv("POSTGRES_URL") or os.getenv("DATABASE_URL")
    with psycopg.connect(url) as conn:
        conn.execute(_schema_text())
        conn.execute(_schema_text())  # safe to run again
        conn.commit()

"""Shared test setup. When POSTGRES_URL is set, the tests run against that Postgres database and
each test starts with empty tables, so tests cannot see each other's cases."""

import os

import pytest

from app import models


@pytest.fixture(autouse=True)
def clean_postgres_tables():
    if os.getenv("POSTGRES_URL") or os.getenv("DATABASE_URL"):
        conn = models.connect()
        models.init_db(conn)
        conn.execute("TRUNCATE sent_requests, case_access, cases RESTART IDENTITY")
        conn.commit()
        conn.close()
    yield

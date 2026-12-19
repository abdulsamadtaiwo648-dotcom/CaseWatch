"""Case model and SQLite storage.

Only made-up sample data is stored here (see data/sample_cases.json).
Field names match the facts that app/rules.py reads, so a Case can be passed
straight to rules.evaluate() through Case.facts().

Uses SQLite locally and in tests. On Vercel, set POSTGRES_URL (Vercel Postgres
sets it) and the same code uses that Postgres database, which keeps the data
between requests.
"""

from __future__ import annotations

import os
import secrets
import re
import sqlite3
from typing import Any
from dataclasses import dataclass
from datetime import date
from pathlib import Path
from typing import Optional

DB_PATH = Path(__file__).resolve().parent.parent / "data" / "casewatch.db"
# On Vercel the project folder is read-only; the database lives in /tmp there (it is not kept between deploys).
if os.getenv("VERCEL"):
    DB_PATH = Path("/tmp") / "casewatch.db"

CUSTODY_STATUSES = ("custody", "bail")
# "Who are you to this person?" The helper's relation to the detained person.
RELATIONS = ("parent", "child", "sibling", "spouse", "family", "friend", "lawyer", "ngo", "myself", "other")

SCHEMA = """
CREATE TABLE IF NOT EXISTS cases (
    id                    INTEGER PRIMARY KEY AUTOINCREMENT,
    case_code             TEXT NOT NULL UNIQUE,
    custody_status        TEXT NOT NULL CHECK (custody_status IN ('custody', 'bail')),
    arrest_date           TEXT,
    court_appearance_date TEXT,
    remand_order_date     TEXT,
    remand_review_date    TEXT,
    is_sample             INTEGER NOT NULL DEFAULT 1,
    helper_relation       TEXT
);
CREATE TABLE IF NOT EXISTS case_access (
    case_id     INTEGER NOT NULL REFERENCES cases(id),
    device_hash TEXT NOT NULL,
    added_at    TEXT NOT NULL,
    PRIMARY KEY (case_id, device_hash)
);
CREATE TABLE IF NOT EXISTS sent_requests (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    case_id     INTEGER NOT NULL REFERENCES cases(id),
    rule_id     TEXT NOT NULL,
    office      TEXT NOT NULL,
    draft_text  TEXT NOT NULL,
    sent_at     TEXT NOT NULL
);
"""

# Dates the rules read. Every one is an ISO date or empty.
DATE_FIELDS = (
    "arrest_date",
    "court_appearance_date",
    "remand_order_date",
    "remand_review_date",
    "arrest_recorded_date",
    "police_bail_or_court_date",
    "second_review_date",
    "show_cause_hearing_date",
    "arraignment_date",
    "release_date",
)
# Time of arrest, HH:MM, for the family's record. The rules work in dates, so this does not change a deadline.
ARREST_TIME_FIELD = "arrest_time"
# Yes/no facts the rules read. None means not yet known, so a rule that needs it does not apply.
BOOL_FIELDS = ("capital_offence", "still_on_remand", "remand_extended")
# Columns added to databases made before they existed.
EXTRA_COLUMNS = {"helper_relation": "TEXT", "owner_hash": "TEXT", "pin_hash": "TEXT", "failed_pin_attempts": "INTEGER NOT NULL DEFAULT 0", "locked_until": "TEXT", ARREST_TIME_FIELD: "TEXT", "place_of_arrest": "TEXT", "place_held": "TEXT", **{name: "TEXT" for name in DATE_FIELDS if name not in (
    "arrest_date", "court_appearance_date", "remand_order_date", "remand_review_date")},
    **{name: "INTEGER" for name in BOOL_FIELDS}}


@dataclass(frozen=True)
class Case:
    case_code: str
    custody_status: str
    arrest_date: Optional[date] = None
    court_appearance_date: Optional[date] = None
    remand_order_date: Optional[date] = None
    remand_review_date: Optional[date] = None
    arrest_recorded_date: Optional[date] = None
    police_bail_or_court_date: Optional[date] = None
    second_review_date: Optional[date] = None
    show_cause_hearing_date: Optional[date] = None
    arraignment_date: Optional[date] = None
    release_date: Optional[date] = None
    capital_offence: Optional[bool] = None
    still_on_remand: Optional[bool] = None
    remand_extended: Optional[bool] = None
    is_sample: bool = True
    helper_relation: Optional[str] = None
    failed_pin_attempts: int = 0  # wrong PIN tries since the last right one
    locked_until: Optional[str] = None  # ISO time (UTC) until which this case refuses every PIN
    arrest_time: Optional[str] = None
    place_of_arrest: Optional[str] = None  # where the person was arrested; not the place held
    place_held: Optional[str] = None  # the police station or custodial centre where the person is held now
    owner_hash: Optional[str] = None  # hash of the creating device's key; never sent to the browser
    pin_hash: Optional[str] = None  # salted hash of the case PIN; never sent to the browser
    id: Optional[int] = None

    def facts(self) -> dict:
        """The facts the rules engine reads, with dates as ISO strings."""
        return {
            "custody_status": self.custody_status,
            **{name: getattr(self, name).isoformat() if getattr(self, name) else None
               for name in DATE_FIELDS},
            **{name: getattr(self, name) for name in BOOL_FIELDS},
        }


# Postgres connection string. Vercel Postgres sets POSTGRES_URL; DATABASE_URL also works.
POSTGRES_URL = os.getenv("POSTGRES_URL") or os.getenv("DATABASE_URL") or ""


class _PostgresConnection:
    """A thin wrapper so the code below can use one style of SQL for both databases.
    It turns '?' and ':name' placeholders into Postgres form and runs the schema statement by statement."""

    def __init__(self, raw: Any):
        self._raw = raw

    def execute(self, sql: str, params: Any = None):
        cursor = self._raw.cursor()
        cursor.execute(_to_postgres(sql), params if params else None)
        return cursor

    def executescript(self, script: str) -> None:
        for statement in script.split(";"):
            if statement.strip():
                self.execute(statement.replace("INTEGER PRIMARY KEY AUTOINCREMENT", "SERIAL PRIMARY KEY"))

    def commit(self) -> None:
        self._raw.commit()

    def close(self) -> None:
        self._raw.close()


def _to_postgres(sql: str) -> str:
    sql = re.sub(r"(?<![\w:]):([A-Za-z_]\w*)", r"%(\1)s", sql)  # :name -> %(name)s
    return sql.replace("?", "%s")  # ? -> %s


def connect(db_path: Path = DB_PATH):
    if POSTGRES_URL:
        import psycopg
        from psycopg.rows import dict_row

        return _PostgresConnection(psycopg.connect(POSTGRES_URL, row_factory=dict_row))
    Path(db_path).parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def init_db(conn) -> None:
    conn.executescript(SCHEMA)
    # Databases made before a column existed get it added.
    if isinstance(conn, _PostgresConnection):
        rows = conn.execute("SELECT column_name AS name FROM information_schema.columns WHERE table_name = 'cases'")
    else:
        rows = conn.execute("PRAGMA table_info(cases)")
    columns = {row["name"] for row in rows}
    for name, column_type in EXTRA_COLUMNS.items():
        if name not in columns:
            conn.execute(f"ALTER TABLE cases ADD COLUMN {name} {column_type}")
    conn.commit()


def _parse_optional_date(value) -> Optional[str]:
    if value is None or value == "":
        return None
    if isinstance(value, date):
        return value.isoformat()
    return date.fromisoformat(value).isoformat()  # raises ValueError if not an ISO date


def _parse_optional_time(value) -> Optional[str]:
    if value is None or value == "":
        return None
    if not re.fullmatch(r"([01]\d|2[0-3]):[0-5]\d", str(value)):
        raise ValueError("arrest_time must be a time as HH:MM")
    return str(value)


def _bool_to_db(value: Optional[bool]) -> Optional[int]:
    return None if value is None else (1 if value else 0)


CASE_CODE_PREFIX = "KW-"


# Letters and digits without the look-alikes O, 0, I and 1, so a code can be read aloud or written down.
CASE_CODE_ALPHABET = "ABCDEFGHJKLMNPQRSTUVWXYZ23456789"
CASE_CODE_PATTERN = re.compile(r"^KW-[A-Z2-9]{4}-[A-Z2-9]{2}$")


def random_case_code() -> str:
    """A random, non-sequential code such as KW-7FQ3-X2. Not guessable from other codes."""
    part = lambda n: "".join(secrets.choice(CASE_CODE_ALPHABET) for _ in range(n))  # noqa: E731
    return f"{CASE_CODE_PREFIX}{part(4)}-{part(2)}"


def next_case_code(conn, attempts: int = 10) -> str:
    """A new random case code that no stored case uses. Older KW-NNNN codes keep working as they are."""
    for _ in range(attempts):
        code = random_case_code()
        if conn.execute("SELECT 1 AS found FROM cases WHERE case_code = ?", (code,)).fetchone() is None:
            return code
    raise RuntimeError("could not find a free case code")


def insert_case(conn, case: Case) -> bool:
    """Insert a case. Returns False (and changes nothing) if its case_code already exists."""
    if case.helper_relation is not None and case.helper_relation not in RELATIONS:
        raise ValueError(f"helper_relation must be one of {RELATIONS}")
    values = {
        "case_code": case.case_code,
        "custody_status": case.custody_status,
        "is_sample": 1 if case.is_sample else 0,
        "helper_relation": case.helper_relation,
        **{name: _parse_optional_date(getattr(case, name)) for name in DATE_FIELDS},
        **{name: _bool_to_db(getattr(case, name)) for name in BOOL_FIELDS},
        ARREST_TIME_FIELD: _parse_optional_time(case.arrest_time),
        "place_of_arrest": case.place_of_arrest,
        "place_held": case.place_held,
        "owner_hash": case.owner_hash,
        "pin_hash": case.pin_hash,
    }
    names = ["case_code", "custody_status", "is_sample", "helper_relation", *DATE_FIELDS, *BOOL_FIELDS, ARREST_TIME_FIELD, "place_of_arrest", "place_held", "owner_hash", "pin_hash"]
    placeholders = ", ".join(f":{name}" for name in names)
    cursor = conn.execute(
        f"INSERT INTO cases ({', '.join(names)}) VALUES ({placeholders}) ON CONFLICT (case_code) DO NOTHING",
        values,
    )
    conn.commit()
    return cursor.rowcount == 1


def _row_to_case(row: sqlite3.Row) -> Case:
    return Case(
        id=row["id"],
        case_code=row["case_code"],
        custody_status=row["custody_status"],
        is_sample=bool(row["is_sample"]),
        helper_relation=row["helper_relation"],
        failed_pin_attempts=row["failed_pin_attempts"] or 0,
        locked_until=row["locked_until"],
        **{name: date.fromisoformat(row[name]) if row[name] else None for name in DATE_FIELDS},
        **{name: None if row[name] is None else bool(row[name]) for name in BOOL_FIELDS},
        arrest_time=row[ARREST_TIME_FIELD],
        place_of_arrest=row["place_of_arrest"],
        place_held=row["place_held"],
        owner_hash=row["owner_hash"],
        pin_hash=row["pin_hash"],
    )


def get_case(conn, case_code: str) -> Optional[Case]:
    row = conn.execute("SELECT * FROM cases WHERE case_code = ?", (case_code,)).fetchone()
    return _row_to_case(row) if row else None


def record_pin_failure(conn, case_id: int, locked_until: Optional[str]) -> None:
    """One more wrong PIN for this case. When the limit is reached, `locked_until` is set."""
    conn.execute(
        "UPDATE cases SET failed_pin_attempts = failed_pin_attempts + 1, locked_until = ? WHERE id = ?",
        (locked_until, case_id),
    )
    conn.commit()


def clear_pin_failures(conn, case_id: int) -> None:
    """A right PIN: the count and any lock are cleared."""
    conn.execute("UPDATE cases SET failed_pin_attempts = 0, locked_until = NULL WHERE id = ?", (case_id,))
    conn.commit()


def get_case_by_id(conn, case_id: int) -> Optional[Case]:
    row = conn.execute("SELECT * FROM cases WHERE id = ?", (case_id,)).fetchone()
    return _row_to_case(row) if row else None


def list_cases(conn) -> list[Case]:
    rows = conn.execute("SELECT * FROM cases ORDER BY id").fetchall()
    return [_row_to_case(row) for row in rows]


def insert_sent(conn, case_id: int, rule_id: str, office: str,
                draft_text: str, sent_at: str) -> int:
    """Record a request the helper has marked as sent. Returns its id."""
    cursor = conn.execute(
        "INSERT INTO sent_requests (case_id, rule_id, office, draft_text, sent_at)"
        " VALUES (?, ?, ?, ?, ?) RETURNING id",
        (case_id, rule_id, office, draft_text, sent_at),
    )
    new_id = cursor.fetchone()["id"]
    conn.commit()
    return new_id


def list_sent(conn, case_id: int) -> list[dict]:
    rows = conn.execute(
        "SELECT id, case_id, rule_id, office, draft_text, sent_at FROM sent_requests"
        " WHERE case_id = ? ORDER BY id", (case_id,),
    ).fetchall()
    return [dict(row) for row in rows]


def list_cases_for_device(conn, device: str) -> list[Case]:
    """The sample cases, plus the cases this device created or was given access to."""
    rows = conn.execute(
        "SELECT * FROM cases WHERE (is_sample = 1 AND owner_hash IS NULL)"
        " OR id IN (SELECT case_id FROM case_access WHERE device_hash = ?) ORDER BY id",
        (device,),
    ).fetchall()
    return [_row_to_case(row) for row in rows]


def device_can_access(conn, case: Case, device: str) -> bool:
    if case.owner_hash is None and case.is_sample:
        return True
    row = conn.execute(
        "SELECT 1 AS ok FROM case_access WHERE case_id = ? AND device_hash = ?", (case.id, device)
    ).fetchone()
    return row is not None


def grant_access(conn, case_id: int, device: str, added_at: str) -> None:
    conn.execute(
        "INSERT INTO case_access (case_id, device_hash, added_at) VALUES (?, ?, ?)"
        " ON CONFLICT (case_id, device_hash) DO NOTHING",
        (case_id, device, added_at),
    )
    conn.commit()

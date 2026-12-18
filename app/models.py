"""Case model and SQLite storage.

Only made-up sample data is stored here (see data/sample_cases.json).
Field names match the facts that app/rules.py reads, so a Case can be passed
straight to rules.evaluate() through Case.facts().

Uses the standard library sqlite3 module, so no extra dependency is needed.
"""

from __future__ import annotations

import sqlite3
from dataclasses import dataclass
from datetime import date
from pathlib import Path
from typing import Optional

DB_PATH = Path(__file__).resolve().parent.parent / "data" / "casewatch.db"

CUSTODY_STATUSES = ("custody", "bail")
# "Who are you to this person?" The helper's relation to the detained person.
RELATIONS = ("parent", "child", "sibling", "spouse", "friend", "lawyer", "other")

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
CREATE TABLE IF NOT EXISTS sent_requests (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    case_id     INTEGER NOT NULL REFERENCES cases(id),
    rule_id     TEXT NOT NULL,
    office      TEXT NOT NULL,
    draft_text  TEXT NOT NULL,
    sent_at     TEXT NOT NULL
);
"""

DATE_FIELDS = ("arrest_date", "court_appearance_date", "remand_order_date", "remand_review_date")


@dataclass(frozen=True)
class Case:
    case_code: str
    custody_status: str
    arrest_date: Optional[date] = None
    court_appearance_date: Optional[date] = None
    remand_order_date: Optional[date] = None
    remand_review_date: Optional[date] = None
    is_sample: bool = True
    helper_relation: Optional[str] = None
    id: Optional[int] = None

    def facts(self) -> dict:
        """The facts the rules engine reads, with dates as ISO strings."""
        return {
            "custody_status": self.custody_status,
            **{name: getattr(self, name).isoformat() if getattr(self, name) else None
               for name in DATE_FIELDS},
        }


def connect(db_path: Path = DB_PATH) -> sqlite3.Connection:
    Path(db_path).parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def init_db(conn: sqlite3.Connection) -> None:
    conn.executescript(SCHEMA)
    # Databases made before helper_relation existed get the column added.
    columns = {row["name"] for row in conn.execute("PRAGMA table_info(cases)")}
    if "helper_relation" not in columns:
        conn.execute("ALTER TABLE cases ADD COLUMN helper_relation TEXT")
    conn.commit()


def _parse_optional_date(value) -> Optional[str]:
    if value is None or value == "":
        return None
    if isinstance(value, date):
        return value.isoformat()
    return date.fromisoformat(value).isoformat()  # raises ValueError if not an ISO date


def insert_case(conn: sqlite3.Connection, case: Case) -> bool:
    """Insert a case. Returns False (and changes nothing) if its case_code already exists."""
    if case.helper_relation is not None and case.helper_relation not in RELATIONS:
        raise ValueError(f"helper_relation must be one of {RELATIONS}")
    values = {
        "case_code": case.case_code,
        "custody_status": case.custody_status,
        "is_sample": 1 if case.is_sample else 0,
        "helper_relation": case.helper_relation,
        **{name: _parse_optional_date(getattr(case, name)) for name in DATE_FIELDS},
    }
    cursor = conn.execute(
        """
        INSERT OR IGNORE INTO cases
            (case_code, custody_status, arrest_date, court_appearance_date,
             remand_order_date, remand_review_date, is_sample, helper_relation)
        VALUES
            (:case_code, :custody_status, :arrest_date, :court_appearance_date,
             :remand_order_date, :remand_review_date, :is_sample, :helper_relation)
        """,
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
        **{name: date.fromisoformat(row[name]) if row[name] else None for name in DATE_FIELDS},
    )


def get_case(conn: sqlite3.Connection, case_code: str) -> Optional[Case]:
    row = conn.execute("SELECT * FROM cases WHERE case_code = ?", (case_code,)).fetchone()
    return _row_to_case(row) if row else None


def get_case_by_id(conn: sqlite3.Connection, case_id: int) -> Optional[Case]:
    row = conn.execute("SELECT * FROM cases WHERE id = ?", (case_id,)).fetchone()
    return _row_to_case(row) if row else None


def list_cases(conn: sqlite3.Connection) -> list[Case]:
    rows = conn.execute("SELECT * FROM cases ORDER BY case_code").fetchall()
    return [_row_to_case(row) for row in rows]


def insert_sent(conn: sqlite3.Connection, case_id: int, rule_id: str, office: str,
                draft_text: str, sent_at: str) -> int:
    """Record a request the helper has marked as sent. Returns its id."""
    cursor = conn.execute(
        "INSERT INTO sent_requests (case_id, rule_id, office, draft_text, sent_at)"
        " VALUES (?, ?, ?, ?, ?)",
        (case_id, rule_id, office, draft_text, sent_at),
    )
    conn.commit()
    return cursor.lastrowid


def list_sent(conn: sqlite3.Connection, case_id: int) -> list[dict]:
    rows = conn.execute(
        "SELECT id, case_id, rule_id, office, draft_text, sent_at FROM sent_requests"
        " WHERE case_id = ? ORDER BY id", (case_id,),
    ).fetchall()
    return [dict(row) for row in rows]

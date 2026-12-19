"""Load the made-up sample cases from data/sample_cases.json into the local database.

Run with:  python -m app.seed
Safe to re-run: a case code that already exists is skipped, not duplicated.
"""

from __future__ import annotations

import json
from pathlib import Path

from app.models import DB_PATH, Case, connect, init_db, insert_case

SAMPLE_PATH = Path(__file__).resolve().parent.parent / "data" / "sample_cases.json"


def load_sample_cases(path: Path = SAMPLE_PATH) -> list[Case]:
    rows = json.loads(Path(path).read_text(encoding="utf-8"))
    return [Case(**row) for row in rows]


def seed(db_path: Path = DB_PATH, sample_path: Path = SAMPLE_PATH) -> int:
    """Insert the sample cases. Returns how many were newly inserted."""
    cases = load_sample_cases(sample_path)
    conn = connect(db_path)
    try:
        init_db(conn)
        inserted = sum(1 for case in cases if insert_case(conn, case))
        # The demo dates in the sample file are kept up to date for cases that already exist (only the
        # demo's own sample rows, not cases a family saved).
        for case in cases:
            conn.execute(
                "UPDATE cases SET remand_order_date = ? WHERE case_code = ? AND is_sample = 1 AND owner_hash IS NULL",
                (case.remand_order_date, case.case_code),
            )
        conn.commit()
        return inserted
    finally:
        conn.close()


if __name__ == "__main__":
    inserted = seed()
    print(f"Seeded {inserted} sample case(s) into {DB_PATH}")

"""Rules engine: legal deadlines and their status.

All date maths lives here, never in the AI. Deadlines are read from
rules.json so a lawyer can check them without touching code. Every
function that needs "today" takes it as a parameter, so tests use fixed dates.

Statuses:
- met:       completed on or before the deadline
- met late:  completed after the deadline
- due soon:  not completed, deadline is within DUE_SOON_DAYS days (or today)
- upcoming:  not completed, deadline is further away
- passed:    not completed, deadline is in the past
- unknown:   the anchor date (e.g. arrest date) is not known, so no deadline can be worked out
"""

from __future__ import annotations

import calendar
import json
from dataclasses import dataclass
from datetime import date, timedelta
from pathlib import Path
from typing import Any, Optional

RULES_PATH = Path(__file__).resolve().parent.parent / "rules.json"
DUE_SOON_DAYS = 7

MET = "met"
MET_LATE = "met late"
DUE_SOON = "due soon"
UPCOMING = "upcoming"
PASSED = "passed"
UNKNOWN = "unknown"


@dataclass(frozen=True)
class DeadlineResult:
    rule_id: str
    title: str
    source: str
    verified: bool
    deadline_date: Optional[date]
    status: str
    completed_on: Optional[date]
    days_left: Optional[int]  # negative once passed; None when met or unknown
    message: Optional[str] = None  # what the family should do, for an unknown status


def add_months(start: date, months: int) -> date:
    """Add calendar months, clamping to the last day of the target month."""
    month_index = start.month - 1 + months
    year = start.year + month_index // 12
    month = month_index % 12 + 1
    last_day = calendar.monthrange(year, month)[1]
    return date(year, month, min(start.day, last_day))


def _parse_date(value: Any) -> Optional[date]:
    if value is None or value == "":
        return None
    if isinstance(value, date):
        return value
    return date.fromisoformat(value)


def _deadline_date(anchor: date, spec: dict) -> date:
    if set(spec) == {"months"}:
        return add_months(anchor, spec["months"])
    if set(spec) == {"days"}:
        return anchor + timedelta(days=spec["days"])
    raise ValueError(f"deadline must have exactly one of 'months' or 'days': {spec}")


def _check_rule(rule: dict) -> None:
    for key in ("id", "title", "source", "verified", "anchor", "deadline"):
        if key not in rule:
            raise ValueError(f"rule {rule.get('id', '?')} is missing '{key}'")
    _deadline_date(date(2000, 1, 1), rule["deadline"])  # validates the spec


def load_rules(path: Path = RULES_PATH) -> list[dict]:
    """Read and check the rules from rules.json."""
    data = json.loads(Path(path).read_text(encoding="utf-8"))
    rules = data["rules"]
    for rule in rules:
        _check_rule(rule)
    return rules


def _applies(rule: dict, facts: dict) -> bool:
    """A condition value of "*" means the fact must be present; otherwise it must equal the value."""
    for key, value in rule.get("applies_when", {}).items():
        present = facts.get(key) not in (None, "")
        if value == "*":
            if not present:
                return False
        elif facts.get(key) != value:
            return False
    return True


def _anchor_date(rule: dict, facts: dict, resolved: dict[str, date]) -> Optional[date]:
    """The anchor is either a fact name (e.g. "arrest_date") or {"rule": id}, meaning
    the deadline of an earlier rule. A chained step is unknown until its earlier step has a date."""
    anchor = rule["anchor"]
    if isinstance(anchor, dict):
        return resolved.get(anchor["rule"])
    return _parse_date(facts.get(anchor))


def _evaluate_rule(rule: dict, facts: dict, today: date, resolved: dict[str, date]) -> DeadlineResult:
    base = dict(
        rule_id=rule["id"],
        title=rule["title"],
        source=rule["source"],
        verified=bool(rule["verified"]),
    )

    anchor = _anchor_date(rule, facts, resolved)
    if anchor is None:
        return DeadlineResult(**base, deadline_date=None, status=UNKNOWN,
                              completed_on=None, days_left=None)

    due = _deadline_date(anchor, rule["deadline"])
    completed = _parse_date(facts.get(rule["completed_by"])) if rule.get("completed_by") else None

    # A date the family may not be able to know (for example, the police record date):
    # with no date, the status is unknown and the message says who to ask.
    if completed is None and rule.get("if_not_recorded") == "unknown":
        return DeadlineResult(**base, deadline_date=due, status=UNKNOWN, completed_on=None,
                              days_left=(due - today).days, message=rule.get("unknown_message"))

    if completed is not None:
        if completed < anchor:
            raise ValueError(f"{rule['completed_by']} is before the anchor for rule {rule['id']}")
        status = MET if completed <= due else MET_LATE
        return DeadlineResult(**base, deadline_date=due, status=status,
                              completed_on=completed, days_left=None)

    days_left = (due - today).days
    if days_left < 0:
        status = PASSED
    elif days_left <= DUE_SOON_DAYS:
        status = DUE_SOON
    else:
        status = UPCOMING
    return DeadlineResult(**base, deadline_date=due, status=status,
                          completed_on=None, days_left=days_left)


def evaluate(facts: dict, today: date, rules: Optional[list[dict]] = None) -> list[DeadlineResult]:
    """Work out every applicable deadline for a case's facts as of `today`.

    `facts` holds ISO dates (or date objects) under the names the rules use,
    e.g. arrest_date, court_appearance_date, remand_order_date, and
    custody_status ("custody" or "bail").
    """
    if rules is None:
        rules = load_rules()
    results: list[DeadlineResult] = []
    resolved: dict[str, date] = {}  # deadline of each applicable rule, for chained anchors
    for rule in rules:  # in file order, so an anchored rule must come after the rule it uses
        if not _applies(rule, facts):
            continue
        result = _evaluate_rule(rule, facts, today, resolved)
        if result.deadline_date is not None:
            resolved[rule["id"]] = result.deadline_date
        results.append(result)
    return results


def days_in_custody(arrest_date: Optional[date], custody_status: str, today: date) -> Optional[int]:
    """Whole days since the arrest while the person is in custody. None on bail or when the arrest date is unknown."""
    if custody_status != "custody" or arrest_date is None:
        return None
    return max(0, (today - arrest_date).days)


def days_overdue(result: DeadlineResult) -> int:
    """Whole days since a deadline passed without being met. 0 for every other status."""
    if result.status == PASSED and result.days_left is not None:
        return -result.days_left
    return 0

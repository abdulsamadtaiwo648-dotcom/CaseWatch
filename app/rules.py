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
import re
from dataclasses import dataclass
from datetime import date, datetime, timedelta
from pathlib import Path
from typing import Any, Optional
from zoneinfo import ZoneInfo

NIGERIA = ZoneInfo("Africa/Lagos")


def lagos_today(now: Optional[datetime] = None) -> date:
    """Today's date in Nigeria (Africa/Lagos, UTC+1).

    Vercel runs in UTC, so the server's own date is a day behind for the hours
    after midnight in Lagos. `now` is for tests; it must be timezone-aware."""
    moment = now if now is not None else datetime.now(NIGERIA)
    return moment.astimezone(NIGERIA).date()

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


# --- day phrases in a story: "yesterday", "last week Monday", "Monday night" -------------
# The AI never works out dates. It leaves these phrases as they are, and this code turns them
# into dates from today's date (Africa/Lagos), so every date can be checked.

WEEKDAYS = ("monday", "tuesday", "wednesday", "thursday", "friday", "saturday", "sunday")
_WEEKDAY = "(" + "|".join(WEEKDAYS) + ")"
_NUMBER_WORDS = {"a": 1, "an": 1, "one": 1, "two": 2, "three": 3, "four": 4, "five": 5,
                 "six": 6, "seven": 7, "eight": 8, "nine": 9, "ten": 10}
_PART_OF_DAY = r"(?: (?:night|morning|afternoon|evening))?"
_PASSED = r"(?: (?:wey pass|pass))?"

# Each phrase form, most specific first. Matched against the whole phrase, lower case.
_RESOLVE_FORMS = [
    (re.compile(r"(today|this morning|this afternoon|this evening)"), "today"),
    (re.compile(r"(yesterday|last night)"), "yesterday"),
    (re.compile(r"(\d+|" + "|".join(_NUMBER_WORDS) + r") days? ago"), "days_ago"),
    (re.compile(r"(this|last) week " + _WEEKDAY + _PART_OF_DAY), "week_day"),
    (re.compile(r"last " + _WEEKDAY + _PART_OF_DAY), "last_day"),
    (re.compile(_WEEKDAY + _PART_OF_DAY + _PASSED), "day"),
]

# Finds candidate phrases inside a story. Only phrases that resolve are used.
PHRASE_FINDER = re.compile(
    r"\b(today|this morning|this afternoon|this evening|yesterday|last night"
    r"|\d+ days? ago|(?:this|last) week " + _WEEKDAY + r"|last " + _WEEKDAY + r"|" + _WEEKDAY + r")"
    r"(?: (?:night|morning|afternoon|evening))?(?: (?:wey pass|pass))?\b",
    re.IGNORECASE,
)


def monday_of_week(day: date) -> date:
    """The Monday of the week that `day` falls in (weeks start on Monday)."""
    return day - timedelta(days=day.weekday())


def most_recent_weekday(today: date, weekday: int) -> date:
    """The most recent day with this weekday (0 = Monday) before `today`. Never today itself."""
    days_back = (today.weekday() - weekday) % 7 or 7
    return today - timedelta(days=days_back)


def resolve_day_phrase(phrase: str, today: date) -> Optional[date]:
    """Turn one day phrase into a date, counting from `today`. None if the phrase is not understood."""
    text = " ".join(phrase.lower().split())
    for pattern, kind in _RESOLVE_FORMS:
        match = pattern.fullmatch(text)
        if not match:
            continue
        if kind == "today":
            return today
        if kind == "yesterday":
            return today - timedelta(days=1)
        if kind == "days_ago":
            count = match.group(1)
            number = int(count) if count.isdigit() else _NUMBER_WORDS[count]
            return today - timedelta(days=number)
        if kind == "week_day":
            which, weekday = match.group(1), WEEKDAYS.index(match.group(2))
            week_start = monday_of_week(today) - timedelta(days=7 if which == "last" else 0)
            return week_start + timedelta(days=weekday)
        if kind == "last_day":
            return most_recent_weekday(today, WEEKDAYS.index(match.group(1)))
        if kind == "day":
            return most_recent_weekday(today, WEEKDAYS.index(match.group(1)))
    return None


_ARREST_WORDS = re.compile(r"\b(arrest|arrested|arrests|pick|picked|carry|carried)\b", re.IGNORECASE)


def find_arrest_day(story: str, today: date) -> Optional[tuple[str, date]]:
    """The day phrase that gives the arrest date, as (phrase, date), or None.

    Looks first in sentences that mention an arrest, so "court on Thursday" does not
    replace "arrested on Monday night". Returns only the first phrase that resolves."""
    sentences = [s for s in re.split(r"[.;!?\n]+", story) if s.strip()]
    about_arrest = [s for s in sentences if _ARREST_WORDS.search(s)]
    for block in about_arrest + [story]:
        for match in PHRASE_FINDER.finditer(block):
            found = resolve_day_phrase(match.group(0), today)
            if found is not None:
                return match.group(0), found
    return None


# --- deadlines that are coming up: within 48 hours, counted from 00:00 Lagos time on the deadline date ---
# A deadline date is taken to start at 00:00 (Africa/Lagos). The alarm counts the hours from now to that moment.
COMING_UP_HOURS = 48


def deadline_instant(deadline: date) -> datetime:
    """The moment a deadline date counts from: 00:00 on that day, Africa/Lagos time."""
    return datetime(deadline.year, deadline.month, deadline.day, tzinfo=NIGERIA)


def hours_until(result: DeadlineResult, now: datetime) -> Optional[float]:
    """Hours from `now` until the deadline moment. Negative once it has passed. None if no date is known."""
    if result.deadline_date is None:
        return None
    return (deadline_instant(result.deadline_date) - now.astimezone(NIGERIA)).total_seconds() / 3600


def deadline_day_ends(deadline: date) -> datetime:
    """The moment the deadline day is over: 00:00 Lagos on the day after. The warning stays up until then,
    so the alarm and the clock agree: the clock shows a deadline as passed only from the day after it."""
    return deadline_instant(deadline + timedelta(days=1))


def coming_up(results: list[DeadlineResult], now: datetime) -> list[tuple[DeadlineResult, float]]:
    """The deadlines that fall within COMING_UP_HOURS and are not yet over, soonest first.
    The hours count to 00:00 on the deadline date, so on the deadline day itself they are zero or less.
    Met, unknown and passed deadlines are never coming up."""
    found = []
    moment = now.astimezone(NIGERIA)
    for r in results:
        if r.status in (MET, MET_LATE, UNKNOWN, PASSED):
            continue
        hours = hours_until(r, now)
        if hours is None or hours > COMING_UP_HOURS:
            continue
        if moment >= deadline_day_ends(r.deadline_date):
            continue
        found.append((r, hours))
    return sorted(found, key=lambda pair: pair[1])

"""Day phrases in a story become dates in code, counting from today (Africa/Lagos). Weeks start on Monday.
Every date here is made up. Today is Friday 18 December 2026 unless a test says otherwise."""

from datetime import date

import pytest

from app import rules

TODAY = date(2026, 12, 18)  # a Friday


@pytest.mark.parametrize("phrase, expected", [
    ("today", date(2026, 12, 18)),
    ("yesterday", date(2026, 12, 17)),
    ("last night", date(2026, 12, 17)),
    ("two days ago", date(2026, 12, 16)),
    ("3 days ago", date(2026, 12, 15)),
    ("this week Monday", date(2026, 12, 14)),
    ("this week friday", date(2026, 12, 18)),
    ("last week Monday", date(2026, 12, 7)),
    ("last week friday", date(2026, 12, 11)),
    ("last Tuesday", date(2026, 12, 15)),
    ("Monday", date(2026, 12, 14)),
    ("Friday", date(2026, 12, 11)),  # today is Friday: the most recent Friday before today
    ("Monday night", date(2026, 12, 14)),
    ("Monday wey pass", date(2026, 12, 14)),
    ("TUESDAY MORNING", date(2026, 12, 15)),
])
def test_day_phrases_resolve_from_today(phrase, expected):
    assert rules.resolve_day_phrase(phrase, TODAY) == expected


def test_a_weekday_is_never_today_itself():
    monday = date(2026, 12, 14)
    assert rules.resolve_day_phrase("Monday", monday) == date(2026, 12, 7)


def test_this_week_monday_on_a_monday_is_today():
    monday = date(2026, 12, 14)
    assert rules.resolve_day_phrase("this week Monday", monday) == monday


def test_weeks_start_on_monday_so_sunday_belongs_to_the_week_before():
    sunday = date(2026, 12, 20)
    assert rules.monday_of_week(sunday) == date(2026, 12, 14)


def test_last_week_crosses_a_year_end():
    jan_2 = date(2027, 1, 2)
    assert rules.resolve_day_phrase("last week Monday", jan_2) == date(2026, 12, 21)


@pytest.mark.parametrize("phrase", ["next week", "some day", "soon", "last", "on the day", ""])
def test_unknown_phrases_give_nothing(phrase):
    assert rules.resolve_day_phrase(phrase, TODAY) is None


def test_the_arrest_sentence_is_preferred_over_a_court_date():
    story = "Police arrest my brother last week Monday for Tanke. Dem go court on Thursday."
    assert rules.find_arrest_day(story, TODAY) == ("last week Monday", date(2026, 12, 7))


def test_a_story_with_no_day_phrase_gives_nothing():
    assert rules.find_arrest_day("Police arrest my brother for Tanke.", TODAY) is None


def test_the_sample_story_with_monday_night_gives_the_monday_before_today():
    story = "Police arrest my brother Monday night for Tanke. Dem never carry am go court."
    assert rules.find_arrest_day(story, TODAY) == ("Monday night", date(2026, 12, 14))

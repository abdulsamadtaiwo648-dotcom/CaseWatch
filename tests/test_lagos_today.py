"""'Today' is the date in Africa/Lagos (UTC+1), not the server's date. Vercel runs in UTC.
Every name and date here is made up."""

from datetime import date, datetime, timedelta, timezone

from app import rules


def test_just_after_utc_midnight_is_already_the_next_day_in_lagos():
    # 23:30 UTC on 31 Dec is 00:30 on 1 Jan in Lagos.
    now = datetime(2026, 12, 31, 23, 30, tzinfo=timezone.utc)
    assert rules.lagos_today(now) == date(2027, 1, 1)


def test_just_before_utc_midnight_is_still_the_same_day_in_utc_but_not_in_lagos():
    # 23:30 UTC on 31 Dec is 00:30 on 1 Jan in Lagos, so the date has already moved on.
    now = datetime(2026, 12, 31, 23, 30, tzinfo=timezone.utc)
    assert now.date() == date(2026, 12, 31)
    assert rules.lagos_today(now) == date(2027, 1, 1)


def test_midday_utc_is_the_same_date_in_lagos():
    now = datetime(2026, 12, 18, 12, 0, tzinfo=timezone.utc)
    assert rules.lagos_today(now) == date(2026, 12, 18)


def test_a_time_just_before_lagos_midnight_is_still_that_day():
    # 22:59 UTC is 23:59 in Lagos.
    now = datetime(2026, 12, 18, 22, 59, tzinfo=timezone.utc)
    assert rules.lagos_today(now) == date(2026, 12, 18)


def test_an_aware_time_in_another_zone_is_converted_to_lagos():
    # 05:00 at UTC-5 is 11:00 UTC, which is 12:00 in Lagos, still 18 Dec.
    utc_minus_5 = timezone(timedelta(hours=-5))
    now = datetime(2026, 12, 18, 5, 0, tzinfo=utc_minus_5)
    assert rules.lagos_today(now) == date(2026, 12, 18)


def test_with_no_time_given_it_uses_the_real_clock_in_lagos():
    assert isinstance(rules.lagos_today(), date)

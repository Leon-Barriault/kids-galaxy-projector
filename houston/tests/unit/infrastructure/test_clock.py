"""A holiday begins at midnight in the room, whatever the clock of the computer says."""

from datetime import UTC, date, datetime

import pytest

from app.domain.setup_wizard import ALLOWED_TIMEZONES
from app.infrastructure.clock import SystemClock, timezone_of_this_computer

LATE_ON_HALLOWEEN = datetime(2026, 11, 1, 3, 30, tzinfo=UTC)


@pytest.mark.parametrize(
    ("timezone", "today"),
    [
        ("America/Toronto", date(2026, 10, 31)),
        ("America/Vancouver", date(2026, 10, 31)),
        ("UTC", date(2026, 11, 1)),
    ],
)
def test_the_day_is_the_day_of_the_room(timezone, today):
    clock = SystemClock(timezone=lambda: timezone, now=lambda: LATE_ON_HALLOWEEN)
    assert clock.today() == today


def test_without_a_choice_the_computer_decides():
    clock = SystemClock(now=lambda: LATE_ON_HALLOWEEN)
    assert clock.today() == LATE_ON_HALLOWEEN.astimezone().date()


def test_an_unknown_time_zone_does_not_stop_the_wall():
    clock = SystemClock(timezone=lambda: "Mars/Olympus", now=lambda: LATE_ON_HALLOWEEN)
    assert clock.today() == LATE_ON_HALLOWEEN.astimezone().date()


@pytest.mark.parametrize("timezone", ALLOWED_TIMEZONES)
def test_the_clock_of_the_computer_tells_its_time_zone(timezone, monkeypatch):
    import time

    if not hasattr(time, "tzset"):
        pytest.skip("Windows has no TZ variable to change for one test")
    monkeypatch.setenv("TZ", timezone)
    time.tzset()
    try:
        found = timezone_of_this_computer(ALLOWED_TIMEZONES)
        assert same_clock(found, timezone)
    finally:
        monkeypatch.undo()
        time.tzset()


def test_a_computer_far_from_canada_has_none_of_these_zones(monkeypatch):
    import time

    if not hasattr(time, "tzset"):
        pytest.skip("Windows has no TZ variable to change for one test")
    monkeypatch.setenv("TZ", "Asia/Tokyo")
    time.tzset()
    try:
        assert timezone_of_this_computer(ALLOWED_TIMEZONES) is None
    finally:
        monkeypatch.undo()
        time.tzset()


def same_clock(found, wanted):
    """Two zones on the list may show the same time all year. Either is right."""
    from zoneinfo import ZoneInfo

    year = datetime.now(UTC).year
    return all(
        datetime(year, month, 1, 12, tzinfo=ZoneInfo(found)).utcoffset()
        == datetime(year, month, 1, 12, tzinfo=ZoneInfo(wanted)).utcoffset()
        for month in range(1, 13)
    )

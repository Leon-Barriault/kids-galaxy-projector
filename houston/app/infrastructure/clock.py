"""System clock adapter for seasonal scene resolution."""

from __future__ import annotations

from collections.abc import Callable, Iterable
from datetime import UTC, date, datetime, tzinfo
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from app.ports import Clock


def utc_now() -> datetime:
    return datetime.now(UTC)


class SystemClock(Clock):
    """Today in the room: a holiday begins at midnight where the wall hangs."""

    def __init__(
        self,
        timezone: Callable[[], str | None] = lambda: None,
        now: Callable[[], datetime] | None = None,
    ):
        self._timezone = timezone
        self._now = now or (lambda: utc_now())

    def today(self) -> date:
        # Without a zone, astimezone() takes the one of this computer.
        return self._now().astimezone(_zone(self._timezone())).date()


def timezone_of_this_computer(names: Iterable[str]) -> str | None:
    """The first of these zones in which the clock of this computer shows the right time.

    Windows names its zones in the language of the computer, so the names cannot be
    compared. The clock in winter and in summer can.
    """
    year = utc_now().year
    here = [_noon(year, month).astimezone().utcoffset() for month in (1, 7)]
    for name in names:
        zone = _zone(name)
        if zone and here == [
            _noon(year, month).replace(tzinfo=zone).utcoffset() for month in (1, 7)
        ]:
            return name
    return None


def _noon(year: int, month: int) -> datetime:
    return datetime(year, month, 1, 12)


def _zone(name: str | None) -> tzinfo | None:
    if not name:
        return None
    try:
        return ZoneInfo(name)
    except (ZoneInfoNotFoundError, ValueError, OSError):
        return None

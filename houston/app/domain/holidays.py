"""The skies of the wall, and when each holiday has it.

A holiday begins well before its day, so that the children see it on the days when their
room is open. When two holidays meet, the one whose day comes first has the wall until its
day is over.

Pure dates: no clock, no file. The room asks with its own day.
"""

from __future__ import annotations

from collections.abc import Collection, Iterable
from dataclasses import dataclass, replace
from datetime import date, timedelta
from enum import StrEnum


class GalaxyTheme(StrEnum):
    """Visual theme applied to the entire galaxy scene."""

    DEFAULT = "default"
    HALLOWEEN = "halloween"
    EASTER = "easter"
    CHRISTMAS = "christmas"
    REMEMBRANCE_DAY = "remembrance-day"
    CANADA_DAY = "canada-day"
    FETE_NATIONALE = "fete-nationale"
    THANKSGIVING = "thanksgiving"
    NEW_YEAR = "new-year"
    FAMILY_DAY = "family-day"
    VALENTINE = "valentine"
    SAINT_PATRICK = "saint-patrick"
    BIRTHDAY = "birthday"
    NIGHT_SKY = "night-sky"


class CanadianRegion(StrEnum):
    """Canadian regional calendar used by automatic seasonal scheduling."""

    QUEBEC = "ca-qc"
    ONTARIO = "ca-on"
    ALBERTA = "ca-ab"
    BRITISH_COLUMBIA = "ca-bc"
    SASKATCHEWAN = "ca-sk"
    NEW_BRUNSWICK = "ca-nb"
    OTHER_CANADA = "ca-other"

    @property
    def has_family_day(self) -> bool:
        """The third Monday of February, under this name."""
        return self not in (CanadianRegion.QUEBEC, CanadianRegion.OTHER_CANADA)


MONDAY = 0
#: How far ahead the calendar looks. Every holiday comes once a year.
A_YEAR_AND_A_BIT = 400


@dataclass(frozen=True)
class HolidaySeason:
    """One holiday, once: from its first day on the wall to its last."""

    theme: GalaxyTheme
    first: date
    #: The holiday itself.
    day: date
    last: date

    def covers(self, day: date) -> bool:
        return self.first <= day <= self.last


@dataclass(frozen=True)
class HolidayOutlook:
    """What the calendar shows today, and what comes."""

    today: date
    now: HolidaySeason | None
    #: The holiday that has the wall next, from the day on which it gets it.
    next: HolidaySeason | None
    #: Every holiday, the next time it comes. One that is switched off has its dates too.
    coming: tuple[HolidaySeason, ...]


class HolidayCalendar:
    """The Canadian holidays of a room."""

    def seasons(self, year: int, region: CanadianRegion) -> tuple[HolidaySeason, ...]:
        """Every holiday whose day is in this year, as if it were alone."""

        def season(theme: GalaxyTheme, day: date, *, before: int, after: int = 0) -> HolidaySeason:
            return HolidaySeason(
                theme, day - timedelta(days=before), day, day + timedelta(days=after)
            )

        easter = self.easter_sunday(year)
        third_monday = self.nth_weekday(year, 2, weekday=MONDAY, occurrence=3)
        second_monday = self.nth_weekday(year, 10, weekday=MONDAY, occurrence=2)
        found = [
            season(GalaxyTheme.NEW_YEAR, date(year, 1, 1), before=5, after=5),
            season(GalaxyTheme.VALENTINE, date(year, 2, 14), before=7),
            season(GalaxyTheme.SAINT_PATRICK, date(year, 3, 17), before=7),
            season(GalaxyTheme.EASTER, easter, before=14, after=1),
            season(GalaxyTheme.CANADA_DAY, date(year, 7, 1), before=6, after=1),
            season(GalaxyTheme.THANKSGIVING, second_monday, before=7),
            season(GalaxyTheme.HALLOWEEN, date(year, 10, 31), before=16, after=1),
            season(GalaxyTheme.REMEMBRANCE_DAY, date(year, 11, 11), before=3),
            season(GalaxyTheme.CHRISTMAS, date(year, 12, 25), before=24, after=1),
        ]
        if region.has_family_day:
            found.append(season(GalaxyTheme.FAMILY_DAY, third_monday, before=4, after=4))
        if region is CanadianRegion.QUEBEC:
            found.append(season(GalaxyTheme.FETE_NATIONALE, date(year, 6, 24), before=7))
        return tuple(sorted(found, key=lambda one: one.day))

    def on(
        self, day: date, region: CanadianRegion, enabled: Collection[GalaxyTheme]
    ) -> HolidaySeason | None:
        """The holiday that has the wall on this day, or None for an everyday sky."""
        # New Year begins in the old year.
        return _owner(day, self._switched_on((day.year, day.year + 1), region, enabled))

    def outlook(
        self, today: date, region: CanadianRegion, enabled: Collection[GalaxyTheme]
    ) -> HolidayOutlook:
        """What the wall shows today by the calendar, and what comes next."""
        years = range(today.year, today.year + 3)
        switched_on = self._switched_on(years, region, enabled)
        now = _owner(today, switched_on)
        coming: dict[GalaxyTheme, HolidaySeason] = {}
        for year in years:
            for season in self.seasons(year, region):
                shown = _own_days(season, [*switched_on, season])
                if shown.last >= today:
                    coming.setdefault(season.theme, shown)
        return HolidayOutlook(
            today=today,
            now=now and _own_days(now, switched_on),
            next=self._next(today, now, switched_on),
            coming=tuple(sorted(coming.values(), key=lambda one: one.first)),
        )

    def _switched_on(
        self, years: Iterable[int], region: CanadianRegion, enabled: Collection[GalaxyTheme]
    ) -> list[HolidaySeason]:
        return [
            season
            for year in years
            for season in self.seasons(year, region)
            if season.theme in enabled
        ]

    @staticmethod
    def _next(
        today: date, now: HolidaySeason | None, seasons: list[HolidaySeason]
    ) -> HolidaySeason | None:
        for ahead in range(1, A_YEAR_AND_A_BIT):
            day = today + timedelta(days=ahead)
            owner = _owner(day, seasons)
            if owner is not None and owner != now:
                return replace(owner, first=day, last=_own_days(owner, seasons).last)
        return None

    @staticmethod
    def nth_weekday(year: int, month: int, *, weekday: int, occurrence: int) -> date:
        """Return the requested 1-based weekday occurrence in a month."""
        first = date(year, month, 1)
        offset = (weekday - first.weekday()) % 7
        return first + timedelta(days=offset + (occurrence - 1) * 7)

    @staticmethod
    def easter_sunday(year: int) -> date:
        """Gregorian Easter (Meeus/Jones/Butcher)."""
        a = year % 19
        b = year // 100
        c = year % 100
        d = b // 4
        e = b % 4
        f = (b + 8) // 25
        g = (b - f + 1) // 3
        h = (19 * a + b - d - g + 15) % 30
        i = c // 4
        k = c % 4
        weekday_offset = (32 + 2 * e + 2 * i - h - k) % 7
        m = (a + 11 * h + 22 * weekday_offset) // 451
        month = (h + weekday_offset - 7 * m + 114) // 31
        day = ((h + weekday_offset - 7 * m + 114) % 31) + 1
        return date(year, month, day)


def _owner(day: date, seasons: Iterable[HolidaySeason]) -> HolidaySeason | None:
    """The one whose day comes first has the wall until its day is over."""
    here = [season for season in seasons if season.covers(day)]
    ahead = [season for season in here if season.day >= day]
    if ahead:
        return min(ahead, key=lambda season: season.day)
    return max(here, key=lambda season: season.day, default=None)


def _own_days(season: HolidaySeason, seasons: list[HolidaySeason]) -> HolidaySeason:
    """The same holiday, from the first to the last day on which it has the wall."""
    length = (season.last - season.first).days + 1
    days = [season.first + timedelta(days=step) for step in range(length)]
    own = [day for day in days if _owner(day, seasons) == season]
    return replace(season, first=own[0], last=own[-1]) if own else season

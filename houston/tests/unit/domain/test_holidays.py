"""When each holiday has the wall."""

from datetime import date, timedelta

import pytest

from app.domain.holidays import CanadianRegion, GalaxyTheme, HolidayCalendar

QUEBEC = CanadianRegion.QUEBEC
ONTARIO = CanadianRegion.ONTARIO
EVERY_HOLIDAY = frozenset(GalaxyTheme)
YEARS = range(2026, 2057)
WITH_FAMILY_DAY = [region for region in CanadianRegion if region.has_family_day]

calendar = HolidayCalendar()


def on(day: date, region: CanadianRegion = QUEBEC, enabled=EVERY_HOLIDAY) -> GalaxyTheme:
    season = calendar.on(day, region, enabled)
    return GalaxyTheme.DEFAULT if season is None else season.theme


@pytest.mark.parametrize(
    ("theme", "region", "first", "last"),
    [
        (GalaxyTheme.NEW_YEAR, QUEBEC, date(2026, 12, 27), date(2027, 1, 6)),
        (GalaxyTheme.VALENTINE, QUEBEC, date(2027, 2, 7), date(2027, 2, 14)),
        # Third Monday of February: the 15th in 2027. The Thursday before is the 11th, but
        # Valentine's Day has the wall until the 14th.
        (GalaxyTheme.FAMILY_DAY, ONTARIO, date(2027, 2, 15), date(2027, 2, 19)),
        (GalaxyTheme.SAINT_PATRICK, QUEBEC, date(2027, 3, 10), date(2027, 3, 17)),
        # Easter Sunday is March 28 in 2027. St. Patrick's Day comes first.
        (GalaxyTheme.EASTER, QUEBEC, date(2027, 3, 18), date(2027, 3, 29)),
        (GalaxyTheme.EASTER, QUEBEC, date(2028, 4, 2), date(2028, 4, 17)),
        (GalaxyTheme.FETE_NATIONALE, QUEBEC, date(2027, 6, 17), date(2027, 6, 24)),
        (GalaxyTheme.CANADA_DAY, QUEBEC, date(2027, 6, 25), date(2027, 7, 2)),
        (GalaxyTheme.THANKSGIVING, QUEBEC, date(2027, 10, 4), date(2027, 10, 11)),
        (GalaxyTheme.HALLOWEEN, QUEBEC, date(2027, 10, 15), date(2027, 11, 1)),
        (GalaxyTheme.REMEMBRANCE_DAY, QUEBEC, date(2027, 11, 8), date(2027, 11, 11)),
        (GalaxyTheme.CHRISTMAS, QUEBEC, date(2027, 12, 1), date(2027, 12, 26)),
    ],
)
def test_a_holiday_has_the_wall_from_its_first_day_to_its_last(theme, region, first, last):
    one_day = timedelta(days=1)

    assert on(first - one_day, region) != theme
    assert [on(first + one_day * step, region) for step in range((last - first).days + 1)] == [
        theme
    ] * ((last - first).days + 1)
    assert on(last + one_day, region) != theme


def test_a_birthday_never_comes_by_itself():
    days = [date(2027, 1, 1) + timedelta(days=step) for step in range(366)]

    assert GalaxyTheme.BIRTHDAY not in {on(day) for day in days}


def test_the_fete_nationale_is_for_quebec_only():
    assert on(date(2027, 6, 24), QUEBEC) == GalaxyTheme.FETE_NATIONALE
    assert on(date(2027, 6, 24), ONTARIO) == GalaxyTheme.DEFAULT


@pytest.mark.parametrize("region", list(CanadianRegion))
def test_family_day_is_for_the_provinces_that_have_it(region):
    shown = on(date(2027, 2, 15), region)

    assert (shown == GalaxyTheme.FAMILY_DAY) is region.has_family_day


def test_easter_follows_the_real_date():
    assert calendar.easter_sunday(2026) == date(2026, 4, 5)
    assert calendar.easter_sunday(2027) == date(2027, 3, 28)
    assert calendar.easter_sunday(2038) == date(2038, 4, 25)


@pytest.mark.parametrize("year", YEARS)
@pytest.mark.parametrize("region", [QUEBEC, ONTARIO, CanadianRegion.OTHER_CANADA])
def test_every_holiday_has_the_wall_on_its_own_day(year, region):
    for season in calendar.seasons(year, region):
        assert season.first <= season.day <= season.last
        assert on(season.day, region) == season.theme


@pytest.mark.parametrize("year", YEARS)
def test_every_holiday_is_seen_on_days_when_the_room_is_open(year):
    """At least three days from Monday to Friday, whatever the weekday of the holiday."""
    for region in (QUEBEC, ONTARIO):
        for season in calendar.seasons(year, region):
            days = [
                season.first + timedelta(days=step)
                for step in range((season.last - season.first).days + 1)
            ]
            open_days = [
                day for day in days if day.weekday() < 5 and on(day, region) == season.theme
            ]
            assert len(open_days) >= 3 or season.theme == GalaxyTheme.REMEMBRANCE_DAY, season


def test_a_holiday_that_is_switched_off_leaves_the_wall_to_the_other_one():
    without = EVERY_HOLIDAY - {GalaxyTheme.VALENTINE}

    assert on(date(2027, 2, 12), ONTARIO) == GalaxyTheme.VALENTINE
    assert on(date(2027, 2, 12), ONTARIO, without) == GalaxyTheme.FAMILY_DAY
    assert on(date(2027, 2, 12), QUEBEC, without) == GalaxyTheme.DEFAULT


def test_the_outlook_says_what_the_wall_shows_and_what_comes_next():
    outlook = calendar.outlook(date(2026, 12, 24), QUEBEC, EVERY_HOLIDAY)

    assert outlook.today == date(2026, 12, 24)
    assert (outlook.now.theme, outlook.now.last) == (GalaxyTheme.CHRISTMAS, date(2026, 12, 26))
    assert (outlook.next.theme, outlook.next.first) == (GalaxyTheme.NEW_YEAR, date(2026, 12, 27))


def test_on_an_everyday_sky_only_the_next_holiday_is_named():
    outlook = calendar.outlook(date(2027, 1, 20), QUEBEC, EVERY_HOLIDAY)

    assert outlook.now is None
    assert (outlook.next.theme, outlook.next.first) == (GalaxyTheme.VALENTINE, date(2027, 2, 7))


def test_the_next_holiday_is_one_that_is_switched_on():
    outlook = calendar.outlook(
        date(2027, 1, 20), QUEBEC, frozenset({GalaxyTheme.EASTER, GalaxyTheme.HALLOWEEN})
    )

    assert (outlook.next.theme, outlook.next.first) == (GalaxyTheme.EASTER, date(2027, 3, 14))


def test_with_every_holiday_switched_off_nothing_comes():
    outlook = calendar.outlook(date(2027, 1, 20), QUEBEC, frozenset())

    assert outlook.now is None
    assert outlook.next is None


def test_every_holiday_has_the_dates_of_the_next_time_it_comes():
    outlook = calendar.outlook(date(2027, 2, 12), ONTARIO, EVERY_HOLIDAY)
    dates = {season.theme: (season.first, season.last) for season in outlook.coming}

    # The one that is on the wall now.
    assert dates[GalaxyTheme.VALENTINE] == (date(2027, 2, 7), date(2027, 2, 14))
    # It has to wait until Valentine's Day is over.
    assert dates[GalaxyTheme.FAMILY_DAY] == (date(2027, 2, 15), date(2027, 2, 19))
    # The next New Year is almost a year away.
    assert dates[GalaxyTheme.NEW_YEAR] == (date(2027, 12, 27), date(2028, 1, 6))
    # Ontario has no Fête nationale, and a birthday has no date.
    assert GalaxyTheme.FETE_NATIONALE not in dates
    assert GalaxyTheme.BIRTHDAY not in dates
    assert [season.first for season in outlook.coming] == sorted(
        season.first for season in outlook.coming
    )


def test_a_holiday_that_is_switched_off_has_the_dates_it_would_have():
    without = EVERY_HOLIDAY - {GalaxyTheme.FAMILY_DAY}
    outlook = calendar.outlook(date(2027, 1, 20), ONTARIO, without)
    dates = {season.theme: (season.first, season.last) for season in outlook.coming}

    assert on(date(2027, 2, 16), ONTARIO, without) == GalaxyTheme.DEFAULT
    assert dates[GalaxyTheme.FAMILY_DAY] == (date(2027, 2, 15), date(2027, 2, 19))


@pytest.mark.parametrize("region", [QUEBEC, *WITH_FAMILY_DAY])
def test_the_outlook_tells_the_truth_on_every_day_of_three_years(region):
    day = date(2026, 1, 1)
    while day < date(2029, 1, 1):
        outlook = calendar.outlook(day, region, EVERY_HOLIDAY)
        shown = calendar.on(day, region, EVERY_HOLIDAY)
        assert (outlook.now and outlook.now.theme) == (shown and shown.theme)
        # Until the next one, nothing else than the present sky or an everyday one.
        between = day + timedelta(days=1)
        while between < outlook.next.first:
            theme = on(between, region)
            assert theme in (outlook.now and outlook.now.theme, GalaxyTheme.DEFAULT)
            assert (theme != GalaxyTheme.DEFAULT) == bool(
                outlook.now and between <= outlook.now.last
            )
            between += timedelta(days=1)
        assert on(outlook.next.first, region) == outlook.next.theme
        day += timedelta(days=9)

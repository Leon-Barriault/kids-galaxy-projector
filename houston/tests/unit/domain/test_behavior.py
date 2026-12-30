from dataclasses import replace
from datetime import date

import pytest

from app.domain.behavior import (
    BehaviorMode,
    CanadianRegion,
    EventFrequency,
    GalaxyBehaviorSettings,
    GalaxyTheme,
    OneDaySky,
    PlanetRendering,
    ProjectorLanguage,
    SeasonalThemeResolver,
)


@pytest.fixture
def resolver() -> SeasonalThemeResolver:
    return SeasonalThemeResolver()


def test_the_sky_follows_the_calendar(resolver):
    settings = GalaxyBehaviorSettings()

    assert resolver.effective(settings, date(2026, 10, 31)).theme == GalaxyTheme.HALLOWEEN
    assert resolver.effective(settings, date(2026, 8, 21)).theme == GalaxyTheme.DEFAULT


def test_the_calendar_is_the_one_of_the_province(resolver):
    quebec = GalaxyBehaviorSettings(region=CanadianRegion.QUEBEC)
    ontario = GalaxyBehaviorSettings(region=CanadianRegion.ONTARIO)

    assert resolver.effective(quebec, date(2026, 6, 23)).theme == GalaxyTheme.FETE_NATIONALE
    assert resolver.effective(ontario, date(2026, 6, 23)).theme == GalaxyTheme.DEFAULT


def test_manual_mode_overrides_the_calendar(resolver):
    settings = GalaxyBehaviorSettings(
        mode=BehaviorMode.MANUAL,
        manual_theme=GalaxyTheme.HALLOWEEN,
        planet_speed=1.4,
        ambient_effects=False,
        calm_mode=False,
    )

    behavior = resolver.effective(settings, date(2026, 12, 25))

    assert behavior.theme == GalaxyTheme.HALLOWEEN
    assert behavior.mode == BehaviorMode.MANUAL
    assert behavior.planet_speed == 1.4
    assert behavior.ambient_effects is False


@pytest.mark.parametrize(
    "theme",
    [
        GalaxyTheme.REMEMBRANCE_DAY,
        GalaxyTheme.CANADA_DAY,
        GalaxyTheme.FETE_NATIONALE,
        GalaxyTheme.THANKSGIVING,
        GalaxyTheme.NEW_YEAR,
        GalaxyTheme.FAMILY_DAY,
        GalaxyTheme.VALENTINE,
        GalaxyTheme.SAINT_PATRICK,
        GalaxyTheme.BIRTHDAY,
    ],
)
def test_new_themes_can_be_selected_manually(resolver, theme):
    settings = GalaxyBehaviorSettings(
        mode=BehaviorMode.MANUAL,
        manual_theme=theme,
    )

    behavior = resolver.effective(settings, date(2026, 8, 21))

    assert behavior.theme == theme


def test_disabled_seasonal_theme_falls_back_to_default(resolver):
    settings = GalaxyBehaviorSettings(
        enabled_themes=(GalaxyTheme.DEFAULT, GalaxyTheme.HALLOWEEN),
    )

    behavior = resolver.effective(settings, date(2026, 12, 25))

    assert behavior.theme == GalaxyTheme.DEFAULT


def test_a_sky_chosen_by_hand_is_shown_although_the_calendar_skips_it(resolver):
    settings = GalaxyBehaviorSettings(
        mode=BehaviorMode.MANUAL,
        manual_theme=GalaxyTheme.CHRISTMAS,
        enabled_themes=(GalaxyTheme.DEFAULT, GalaxyTheme.EASTER),
    )

    behavior = resolver.effective(settings, date(2026, 7, 1))

    assert behavior.theme == GalaxyTheme.CHRISTMAS


def test_default_theme_cannot_be_disabled():
    settings = GalaxyBehaviorSettings(enabled_themes=(GalaxyTheme.EASTER,))

    assert settings.enabled_themes == (GalaxyTheme.DEFAULT, GalaxyTheme.EASTER)


def test_auto_mode_keeps_operator_motion_language_region_and_environment_settings(resolver):
    settings = GalaxyBehaviorSettings(
        region=CanadianRegion.ONTARIO,
        planet_speed=0.75,
        calm_mode=False,
        ambient_effects=False,
        projector_language=ProjectorLanguage.FRENCH,
        asteroid_belt_enabled=True,
        comets_enabled=True,
        comet_frequency=EventFrequency.FREQUENT,
        flyby_asteroids_enabled=True,
        flyby_frequency=EventFrequency.RARE,
    )

    behavior = resolver.effective(settings, date(2026, 12, 25))

    assert settings.region == CanadianRegion.ONTARIO
    assert behavior.theme == GalaxyTheme.CHRISTMAS
    assert behavior.planet_speed == 0.75
    assert behavior.ambient_effects is False
    assert behavior.projector_language == ProjectorLanguage.FRENCH
    assert behavior.asteroid_belt_enabled is True
    assert behavior.comets_enabled is True
    assert behavior.comet_frequency == EventFrequency.FREQUENT
    assert behavior.flyby_asteroids_enabled is True
    assert behavior.flyby_frequency == EventFrequency.RARE


@pytest.mark.parametrize("speed", [0.24, 2.01, -1.0, 5.0])
def test_planet_speed_outside_safe_range_is_rejected(speed):
    with pytest.raises(ValueError):
        GalaxyBehaviorSettings(planet_speed=speed)


def test_planet_rendering_defaults_to_classic_so_existing_walls_look_unchanged():
    assert GalaxyBehaviorSettings().planet_rendering == PlanetRendering.CLASSIC


def test_a_new_room_shows_planets_like_the_drawing():
    new_room = GalaxyBehaviorSettings.for_new_room()

    assert new_room.planet_rendering == PlanetRendering.FRONT_VIEW
    assert replace(new_room, planet_rendering=PlanetRendering.CLASSIC) == GalaxyBehaviorSettings()


def test_calm_sky_defaults_to_on():
    assert GalaxyBehaviorSettings().calm_mode is True


def test_planet_rendering_choice_reaches_the_effective_behavior(resolver):
    settings = GalaxyBehaviorSettings(planet_rendering=PlanetRendering.FRONT_VIEW)

    behavior = resolver.effective(settings, date(2026, 12, 25))

    assert behavior.planet_rendering == PlanetRendering.FRONT_VIEW


def test_planet_rendering_wire_values_are_stable():
    assert [rendering.value for rendering in PlanetRendering] == ["classic", "front-view"]


def test_calm_mode_slows_the_effective_planet_speed(resolver):
    settings = GalaxyBehaviorSettings(planet_speed=1.5, calm_mode=True)

    behavior = resolver.effective(settings, date(2026, 8, 21))

    assert behavior.calm_mode is True
    assert behavior.planet_speed == 0.25


def test_clean_wall_reaches_the_effective_behavior(resolver):
    settings = GalaxyBehaviorSettings(clean_wall=True)

    behavior = resolver.effective(settings, date(2026, 8, 21))

    assert behavior.clean_wall is True


def test_the_newest_planet_is_named_for_half_a_minute_unless_the_manager_chooses(resolver):
    day = date(2026, 5, 12)

    assert resolver.effective(GalaxyBehaviorSettings(), day).newest_name_seconds == 30
    always = GalaxyBehaviorSettings(newest_name_seconds=0)
    assert resolver.effective(always, day).newest_name_seconds == 0


@pytest.mark.parametrize("seconds", [-1, 3601])
def test_a_name_delay_outside_its_range_is_rejected(seconds):
    with pytest.raises(ValueError):
        GalaxyBehaviorSettings(newest_name_seconds=seconds)


def test_night_sky_can_be_selected_manually(resolver):
    settings = GalaxyBehaviorSettings(
        mode=BehaviorMode.MANUAL,
        manual_theme=GalaxyTheme.NIGHT_SKY,
    )

    behavior = resolver.effective(settings, date(2026, 8, 21))

    assert behavior.theme == GalaxyTheme.NIGHT_SKY


@pytest.mark.parametrize("mode", list(BehaviorMode))
def test_the_sky_for_one_day_wins_until_midnight(resolver, mode):
    birthday = OneDaySky(GalaxyTheme.BIRTHDAY, date(2026, 10, 31), "Bonne fête, Léa !")
    settings = GalaxyBehaviorSettings(
        mode=mode, manual_theme=GalaxyTheme.NIGHT_SKY, today_only=birthday
    )

    today = resolver.effective(settings, date(2026, 10, 31))
    tomorrow = resolver.effective(settings, date(2026, 11, 1))

    assert (today.theme, today.wall_words) == (GalaxyTheme.BIRTHDAY, "Bonne fête, Léa\u00a0!")
    assert today.mode == mode
    usual = GalaxyTheme.HALLOWEEN if mode == BehaviorMode.AUTO else GalaxyTheme.NIGHT_SKY
    assert (tomorrow.theme, tomorrow.wall_words) == (usual, "")


def test_the_words_of_yesterday_are_dropped():
    settings = GalaxyBehaviorSettings(
        planet_speed=1.5, today_only=OneDaySky(GalaxyTheme.BIRTHDAY, date(2026, 5, 4), "Léa")
    )

    assert settings.on(date(2026, 5, 4)) is settings
    assert settings.on(date(2026, 5, 5)) == GalaxyBehaviorSettings(planet_speed=1.5)
    # The clock of the computer was set back.
    assert settings.on(date(2026, 5, 3)).today_only is None


@pytest.mark.parametrize(
    ("typed", "kept"),
    [
        ("  Bonne fête,\n Léa\t! ", "Bonne fête, Léa\u00a0!"),
        # In French a mark stands after a space. It must not begin the next line of the wall.
        ("Déjà 5 ans ! Prêts ?", "Déjà 5 ans\u00a0! Prêts\u00a0?"),
        ("Déjà 5 ans\u00a0!", "Déjà 5 ans\u00a0!"),
        ("Happy birthday, Léa!", "Happy birthday, Léa!"),
        ("Bon\u202ejour \u200b Léa\x07", "Bonjour Léa"),
        ("Léa 👩\u200d🚀", "Léa 👩\u200d🚀"),
        ("x" * 40, "x" * 40),
        ("", ""),
    ],
)
def test_the_words_are_one_line_that_can_be_seen(typed, kept):
    assert OneDaySky(GalaxyTheme.BIRTHDAY, date(2026, 5, 4), typed).words == kept


def test_more_than_forty_letters_are_refused():
    with pytest.raises(ValueError, match="40"):
        OneDaySky(GalaxyTheme.BIRTHDAY, date(2026, 5, 4), "x" * 41)


def test_the_outlook_speaks_of_the_calendar_and_not_of_the_sky_for_today(resolver):
    settings = GalaxyBehaviorSettings(
        today_only=OneDaySky(GalaxyTheme.BIRTHDAY, date(2026, 12, 24), "Léa"),
        enabled_themes=(GalaxyTheme.CHRISTMAS, GalaxyTheme.VALENTINE),
    )

    outlook = resolver.outlook(settings, date(2026, 12, 24))

    assert outlook.now.theme == GalaxyTheme.CHRISTMAS
    assert outlook.next.theme == GalaxyTheme.VALENTINE

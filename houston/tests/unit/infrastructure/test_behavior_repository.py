import json
from datetime import date

import pytest

from app.domain.behavior import (
    DEFAULT_ENABLED_THEMES,
    BehaviorMode,
    EventFrequency,
    GalaxyBehaviorSettings,
    GalaxyTheme,
    OneDaySky,
    PlanetRendering,
    ProjectorLanguage,
)
from app.infrastructure.behavior_repository import JsonBehaviorRepository


def test_a_room_without_saved_settings_is_a_new_room(tmp_path):
    assert JsonBehaviorRepository(tmp_path).load() == GalaxyBehaviorSettings.for_new_room()


def test_saved_behavior_survives_repository_recreation(tmp_path):
    settings = GalaxyBehaviorSettings(
        mode=BehaviorMode.MANUAL,
        manual_theme=GalaxyTheme.CHRISTMAS,
        planet_speed=1.5,
        ambient_effects=False,
        projector_language=ProjectorLanguage.FRENCH,
        asteroid_belt_enabled=True,
        comets_enabled=True,
        comet_frequency=EventFrequency.FREQUENT,
        flyby_asteroids_enabled=True,
        flyby_frequency=EventFrequency.RARE,
        planet_rendering=PlanetRendering.FRONT_VIEW,
        planet_visits=False,
        newest_name_seconds=0,
        enabled_themes=(
            GalaxyTheme.DEFAULT,
            GalaxyTheme.HALLOWEEN,
            GalaxyTheme.CHRISTMAS,
        ),
        today_only=OneDaySky(GalaxyTheme.BIRTHDAY, date(2027, 3, 4), "Bonne fête, Léa !"),
    )
    JsonBehaviorRepository(tmp_path).save(settings)

    assert JsonBehaviorRepository(tmp_path).load() == settings


def test_legacy_state_defaults_new_environment_settings_safely(tmp_path):
    (tmp_path / "galaxy_behavior.json").write_text(
        '{"mode":"manual","manual_theme":"halloween","planet_speed":1.25,"ambient_effects":true}',
        encoding="utf-8",
    )

    loaded = JsonBehaviorRepository(tmp_path).load()

    assert loaded.projector_language == ProjectorLanguage.ENGLISH
    assert loaded.asteroid_belt_enabled is False
    assert loaded.comets_enabled is False
    assert loaded.comet_frequency == EventFrequency.NORMAL
    assert loaded.flyby_asteroids_enabled is False
    assert loaded.flyby_frequency == EventFrequency.NORMAL
    assert loaded.planet_rendering == PlanetRendering.CLASSIC
    assert loaded.calm_mode is True
    assert loaded.planet_visits is True
    assert loaded.newest_name_seconds == 30
    assert set(loaded.enabled_themes) == set(GalaxyTheme)


def test_corrupt_state_falls_back_instead_of_blocking_projector_start(tmp_path):
    (tmp_path / "galaxy_behavior.json").write_text("{definitely not json", encoding="utf-8")

    assert JsonBehaviorRepository(tmp_path).load() == GalaxyBehaviorSettings()


def test_valid_json_that_is_not_an_object_falls_back(tmp_path):
    """
    Regression: the fallback only caught malformed JSON. A file holding valid
    JSON of the wrong *shape* - `null` after a truncated write, `[]` from a
    hand edit - parsed fine and then died on `.get`, raising AttributeError
    past the except clause. Because the file is on disk it happened on every
    subsequent request too: /api/behavior returned 500 permanently and the
    projector never got its settings, with no way back but deleting the file.
    """
    state = tmp_path / "galaxy_behavior.json"
    for content in ("null", "[]", '"manual"', "42", '["mode","manual"]'):
        state.write_text(content, encoding="utf-8")

        assert JsonBehaviorRepository(tmp_path).load() == GalaxyBehaviorSettings(), content


def test_object_with_wrong_value_types_falls_back(tmp_path):
    """`mode` as a list reaches BehaviorMode(...) and must not escape either."""
    (tmp_path / "galaxy_behavior.json").write_text(
        '{"mode":["manual"],"enabled_themes":"halloween"}', encoding="utf-8"
    )

    assert JsonBehaviorRepository(tmp_path).load() == GalaxyBehaviorSettings()


def test_out_of_range_persisted_speed_falls_back_to_defaults(tmp_path):
    (tmp_path / "galaxy_behavior.json").write_text(
        '{"mode":"manual","manual_theme":"halloween","planet_speed":99}',
        encoding="utf-8",
    )

    assert JsonBehaviorRepository(tmp_path).load() == GalaxyBehaviorSettings()


def test_unknown_planet_rendering_in_state_falls_back_to_safe_defaults(tmp_path):
    (tmp_path / "galaxy_behavior.json").write_text(
        '{"mode":"auto","planet_rendering":"hologram"}',
        encoding="utf-8",
    )

    assert JsonBehaviorRepository(tmp_path).load() == GalaxyBehaviorSettings()


def test_a_room_from_before_the_new_holidays_gets_them_and_keeps_what_it_skipped(tmp_path):
    known_then = [
        *("default", "halloween", "easter", "christmas", "remembrance-day", "canada-day"),
        *("fete-nationale", "thanksgiving", "new-year", "family-day", "night-sky"),
    ]
    kept = [theme for theme in known_then if theme != "halloween"]
    (tmp_path / "galaxy_behavior.json").write_text(
        json.dumps({"mode": "auto", "enabled_themes": kept}), encoding="utf-8"
    )

    enabled = JsonBehaviorRepository(tmp_path).load().enabled_themes

    assert set(DEFAULT_ENABLED_THEMES) - set(enabled) == {GalaxyTheme.HALLOWEEN}


def test_a_new_holiday_can_be_skipped_too(tmp_path):
    without = tuple(theme for theme in DEFAULT_ENABLED_THEMES if theme != GalaxyTheme.VALENTINE)
    JsonBehaviorRepository(tmp_path).save(GalaxyBehaviorSettings(enabled_themes=without))

    assert JsonBehaviorRepository(tmp_path).load().enabled_themes == without


def test_the_version_before_can_still_read_the_file(tmp_path):
    """It knew no other key than enabled_themes, and dropped every setting for an unknown one."""
    JsonBehaviorRepository(tmp_path).save(GalaxyBehaviorSettings())

    saved = json.loads((tmp_path / "galaxy_behavior.json").read_text(encoding="utf-8"))

    assert "enabled_themes" not in saved
    assert saved["skipped_themes"] == []


@pytest.mark.parametrize(
    "damaged",
    ["birthday", {"theme": "birthday"}, {"theme": "party", "day": "2027-03-04"}, {"day": 4}],
)
def test_a_damaged_sky_for_one_day_costs_no_other_setting(tmp_path, damaged):
    (tmp_path / "galaxy_behavior.json").write_text(
        json.dumps({"mode": "manual", "manual_theme": "halloween", "today_only": damaged}),
        encoding="utf-8",
    )

    loaded = JsonBehaviorRepository(tmp_path).load()

    assert loaded.today_only is None
    assert loaded.manual_theme == GalaxyTheme.HALLOWEEN

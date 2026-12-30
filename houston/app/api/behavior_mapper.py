"""Transport mapping for effective galaxy behavior."""

from app.application.behavior_use_cases import GalaxyBehaviorState
from app.domain.behavior import GalaxyBehavior, GalaxyBehaviorSettings, OneDaySky
from app.domain.holidays import HolidayOutlook, HolidaySeason


def behavior_state_to_payload(state: GalaxyBehaviorState) -> dict:
    """What the wall and the managers read: how it is, how it was set, and what comes."""
    return {
        "effective": behavior_to_payload(state.effective),
        "settings": behavior_settings_to_payload(state.settings),
        "calendar": _outlook_to_payload(state.outlook),
    }


def behavior_to_payload(behavior: GalaxyBehavior) -> dict:
    return {
        "theme": behavior.theme.value,
        "planet_speed": behavior.planet_speed,
        "ambient_effects": behavior.ambient_effects,
        "mode": behavior.mode.value,
        "projector_language": behavior.projector_language.value,
        "asteroid_belt_enabled": behavior.asteroid_belt_enabled,
        "comets_enabled": behavior.comets_enabled,
        "comet_frequency": behavior.comet_frequency.value,
        "flyby_asteroids_enabled": behavior.flyby_asteroids_enabled,
        "flyby_frequency": behavior.flyby_frequency.value,
        "planet_rendering": behavior.planet_rendering.value,
        "calm_mode": behavior.calm_mode,
        "clean_wall": behavior.clean_wall,
        "planet_visits": behavior.planet_visits,
        "newest_name_seconds": behavior.newest_name_seconds,
        "wall_words": behavior.wall_words,
    }


def behavior_settings_to_payload(settings: GalaxyBehaviorSettings) -> dict:
    return {
        "mode": settings.mode.value,
        "manual_theme": settings.manual_theme.value,
        "region": settings.region.value,
        "planet_speed": settings.planet_speed,
        "ambient_effects": settings.ambient_effects,
        "projector_language": settings.projector_language.value,
        "asteroid_belt_enabled": settings.asteroid_belt_enabled,
        "comets_enabled": settings.comets_enabled,
        "comet_frequency": settings.comet_frequency.value,
        "flyby_asteroids_enabled": settings.flyby_asteroids_enabled,
        "flyby_frequency": settings.flyby_frequency.value,
        "planet_rendering": settings.planet_rendering.value,
        "calm_mode": settings.calm_mode,
        "clean_wall": settings.clean_wall,
        "planet_visits": settings.planet_visits,
        "newest_name_seconds": settings.newest_name_seconds,
        "enabled_themes": [theme.value for theme in settings.enabled_themes],
        "today_only": _today_only_to_payload(settings.today_only),
    }


def _today_only_to_payload(sky: OneDaySky | None) -> dict | None:
    if sky is None:
        return None
    return {"theme": sky.theme.value, "words": sky.words, "day": sky.day.isoformat()}


def _outlook_to_payload(outlook: HolidayOutlook) -> dict:
    return {
        "today": outlook.today.isoformat(),
        "now": _season_to_payload(outlook.now),
        "next": _season_to_payload(outlook.next),
        "holidays": [_season_to_payload(season) for season in outlook.coming],
    }


def _season_to_payload(season: HolidaySeason | None) -> dict | None:
    if season is None:
        return None
    return {
        "theme": season.theme.value,
        "from": season.first.isoformat(),
        "day": season.day.isoformat(),
        "until": season.last.isoformat(),
    }

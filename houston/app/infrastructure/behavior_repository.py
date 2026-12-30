"""Filesystem persistence for operator-selected galaxy behavior."""

import json
from datetime import date
from pathlib import Path
from typing import Any

from app.domain.behavior import (
    DEFAULT_ENABLED_THEMES,
    BehaviorMode,
    CanadianRegion,
    EventFrequency,
    GalaxyBehaviorSettings,
    GalaxyTheme,
    OneDaySky,
    PlanetRendering,
    ProjectorLanguage,
)
from app.ports import BehaviorRepository

#: The holidays of the time when the file named every one that was on.
FIRST_HOLIDAYS = frozenset(DEFAULT_ENABLED_THEMES) - {
    GalaxyTheme.VALENTINE,
    GalaxyTheme.SAINT_PATRICK,
    GalaxyTheme.BIRTHDAY,
}


def _enabled_themes(raw: dict[str, Any]) -> tuple[GalaxyTheme, ...]:
    """Every holiday that nobody switched off, also one that is newer than the file."""
    if "skipped_themes" in raw:
        skipped = {GalaxyTheme(value) for value in raw["skipped_themes"]}
    elif "enabled_themes" in raw:
        named = {GalaxyTheme(value) for value in raw["enabled_themes"]}
        skipped = FIRST_HOLIDAYS - named
    else:
        skipped = set()
    return tuple(theme for theme in DEFAULT_ENABLED_THEMES if theme not in skipped)


def _today_only(raw: Any) -> OneDaySky | None:
    """A sky for one day that cannot be read is worth less than every other setting."""
    try:
        return OneDaySky(
            theme=GalaxyTheme(raw["theme"]),
            day=date.fromisoformat(raw["day"]),
            words=raw.get("words", ""),
        )
    except (AttributeError, KeyError, TypeError, ValueError):
        return None


def _today_only_to_json(sky: OneDaySky | None) -> dict[str, str] | None:
    if sky is None:
        return None
    return {"theme": sky.theme.value, "day": sky.day.isoformat(), "words": sky.words}


class JsonBehaviorRepository(BehaviorRepository):
    def __init__(self, state_dir: Path):
        self._state_dir = state_dir
        self._path = state_dir / "galaxy_behavior.json"
        self._state_dir.mkdir(parents=True, exist_ok=True)

    def load(self) -> GalaxyBehaviorSettings:
        if not self._path.exists():
            return GalaxyBehaviorSettings.for_new_room()
        try:
            raw = json.loads(self._path.read_text(encoding="utf-8"))
            if not isinstance(raw, dict):
                # Valid JSON of the wrong shape - `null` from a truncated
                # write, `[]` from a hand edit - parses cleanly and then dies
                # on `.get` with an AttributeError the clause below never saw.
                return GalaxyBehaviorSettings()
            return GalaxyBehaviorSettings(
                mode=BehaviorMode(raw.get("mode", BehaviorMode.AUTO.value)),
                manual_theme=GalaxyTheme(raw.get("manual_theme", GalaxyTheme.DEFAULT.value)),
                region=CanadianRegion(raw.get("region", CanadianRegion.QUEBEC.value)),
                planet_speed=float(raw.get("planet_speed", 1.0)),
                ambient_effects=bool(raw.get("ambient_effects", True)),
                projector_language=ProjectorLanguage(
                    raw.get("projector_language", ProjectorLanguage.ENGLISH.value)
                ),
                asteroid_belt_enabled=bool(raw.get("asteroid_belt_enabled", False)),
                comets_enabled=bool(raw.get("comets_enabled", False)),
                comet_frequency=EventFrequency(
                    raw.get("comet_frequency", EventFrequency.NORMAL.value)
                ),
                flyby_asteroids_enabled=bool(raw.get("flyby_asteroids_enabled", False)),
                flyby_frequency=EventFrequency(
                    raw.get("flyby_frequency", EventFrequency.NORMAL.value)
                ),
                planet_rendering=PlanetRendering(
                    raw.get("planet_rendering", PlanetRendering.CLASSIC.value)
                ),
                calm_mode=bool(raw.get("calm_mode", True)),
                clean_wall=bool(raw.get("clean_wall", False)),
                planet_visits=bool(raw.get("planet_visits", True)),
                newest_name_seconds=int(raw.get("newest_name_seconds", 30)),
                enabled_themes=_enabled_themes(raw),
                today_only=_today_only(raw.get("today_only")),
            )
        except (OSError, ValueError, TypeError, AttributeError, json.JSONDecodeError):
            # A power loss during a hand-edited file or old incompatible state
            # must not prevent the projector from starting. This file is read on
            # every /api/behavior call, so anything that escapes here is not a
            # one-off failure - it is a 500 that repeats until someone finds and
            # deletes the file on the box.
            return GalaxyBehaviorSettings()

    def save(self, settings: GalaxyBehaviorSettings) -> None:
        payload = {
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
            # What is skipped, and not what is shown: a holiday that comes with a later
            # version is on, and the version before finds no name that it does not know.
            "skipped_themes": [
                theme.value
                for theme in DEFAULT_ENABLED_THEMES
                if theme not in settings.enabled_themes
            ],
            "today_only": _today_only_to_json(settings.today_only),
        }
        temporary = self._path.with_suffix(".tmp")
        temporary.write_text(
            json.dumps(payload, separators=(",", ":")),
            encoding="utf-8",
        )
        temporary.replace(self._path)

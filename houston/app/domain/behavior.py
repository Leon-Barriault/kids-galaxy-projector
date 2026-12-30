"""Galaxy behavior domain model and deterministic seasonal scheduling.

This module owns the rules that decide how the projected galaxy looks and
moves. It is completely free of infrastructure concerns (no clock, no
filesystem, no HTTP). The dates of the holidays are in holidays.py.
"""

import re
import unicodedata
from dataclasses import dataclass, replace
from datetime import date
from enum import StrEnum

from app.domain.holidays import CanadianRegion, GalaxyTheme, HolidayCalendar, HolidayOutlook


class BehaviorMode(StrEnum):
    """How the active theme is chosen."""

    AUTO = "auto"
    MANUAL = "manual"


class ProjectorLanguage(StrEnum):
    """Language used by the projector's kid-facing on-screen text."""

    ENGLISH = "en"
    FRENCH = "fr"


class EventFrequency(StrEnum):
    """Operator-friendly cadence for intermittent galaxy events."""

    RARE = "rare"
    NORMAL = "normal"
    FREQUENT = "frequent"


class PlanetRendering(StrEnum):
    """How the projector wraps a kid's flat drawing onto the 3-D planet.

    CLASSIC reads the tablet canvas as a world map: wide marks become ribbons
    round the planet and the polar twist is applied. FRONT_VIEW reads the disc
    the child drew in as the face of the planet, so the drawing is what you see
    from the front and its mirror image covers the far side.
    """

    CLASSIC = "classic"
    FRONT_VIEW = "front-view"


DEFAULT_ENABLED_THEMES = (
    GalaxyTheme.DEFAULT,
    GalaxyTheme.HALLOWEEN,
    GalaxyTheme.EASTER,
    GalaxyTheme.CHRISTMAS,
    GalaxyTheme.REMEMBRANCE_DAY,
    GalaxyTheme.CANADA_DAY,
    GalaxyTheme.FETE_NATIONALE,
    GalaxyTheme.THANKSGIVING,
    GalaxyTheme.NEW_YEAR,
    GalaxyTheme.FAMILY_DAY,
    GalaxyTheme.VALENTINE,
    GalaxyTheme.SAINT_PATRICK,
    GalaxyTheme.BIRTHDAY,
    GalaxyTheme.NIGHT_SKY,
)

CALM_PLANET_SPEED = 0.25

LONGEST_NAME_SECONDS = 3600

#: Letters that still read well across the wall.
MOST_WALL_LETTERS = 40


@dataclass(frozen=True)
class OneDaySky:
    """The sky a manager chose for one day, with a few words for the wall.

    The words can hold the first name of a child, so they never outlive their day.
    """

    theme: GalaxyTheme
    day: date
    words: str = ""

    def __post_init__(self) -> None:
        words = clean_wall_words(self.words)
        if len(words) > MOST_WALL_LETTERS:
            raise ValueError(f"the words must have {MOST_WALL_LETTERS} letters at most")
        object.__setattr__(self, "words", words)


def clean_wall_words(words: str) -> str:
    """One line of plain text, without anything that cannot be seen."""

    def can_be_seen(letter: str) -> bool:
        # The joiner stays: some small pictures are made of several.
        return letter == "\u200d" or not unicodedata.category(letter).startswith("C")

    spaced = (" " if letter.isspace() else letter for letter in str(words))
    line = " ".join("".join(filter(can_be_seen, spaced)).split())
    # In French a space stands before these marks. They must not begin the next line.
    return re.sub(r" (?=[!?:;»])", "\u00a0", line)


@dataclass(frozen=True)
class GalaxyBehaviorSettings:
    """Persisted operator choices for the projected galaxy."""

    mode: BehaviorMode = BehaviorMode.AUTO
    manual_theme: GalaxyTheme = GalaxyTheme.DEFAULT
    region: CanadianRegion = CanadianRegion.QUEBEC
    planet_speed: float = 1.0
    ambient_effects: bool = True
    projector_language: ProjectorLanguage = ProjectorLanguage.ENGLISH
    asteroid_belt_enabled: bool = False
    comets_enabled: bool = False
    comet_frequency: EventFrequency = EventFrequency.NORMAL
    flyby_asteroids_enabled: bool = False
    flyby_frequency: EventFrequency = EventFrequency.NORMAL
    planet_rendering: PlanetRendering = PlanetRendering.CLASSIC
    calm_mode: bool = True
    clean_wall: bool = False
    # The camera welcomes a new planet, then visits every planet in turn.
    planet_visits: bool = True
    # How long the wall names the newest planet. 0 is for as long as it is the newest.
    newest_name_seconds: int = 30
    #: The holidays that come by themselves.
    enabled_themes: tuple[GalaxyTheme, ...] = DEFAULT_ENABLED_THEMES
    #: One sky for one day. It wins over the calendar and over the sky chosen by hand.
    today_only: OneDaySky | None = None

    @classmethod
    def for_new_room(cls) -> "GalaxyBehaviorSettings":
        """What a room shows before the manager has saved anything.

        A drawing is shown as it was drawn. A room that saved its settings before
        this look existed keeps the classic one, which is why the field above still
        defaults to it.
        """
        return cls(planet_rendering=PlanetRendering.FRONT_VIEW)

    def __post_init__(self) -> None:
        if not 0.25 <= self.planet_speed <= 2.0:
            raise ValueError("planet_speed must be between 0.25 and 2.0")
        if not 0 <= self.newest_name_seconds <= LONGEST_NAME_SECONDS:
            raise ValueError(f"newest_name_seconds must be between 0 and {LONGEST_NAME_SECONDS}")

        # Default is the safe visual fallback and therefore cannot be disabled.
        unique = tuple(dict.fromkeys(self.enabled_themes))
        if GalaxyTheme.DEFAULT not in unique:
            unique = (GalaxyTheme.DEFAULT, *unique)
        object.__setattr__(self, "enabled_themes", unique)
        object.__setattr__(self, "calm_mode", bool(self.calm_mode))
        object.__setattr__(self, "clean_wall", bool(self.clean_wall))

    def on(self, day: date) -> "GalaxyBehaviorSettings":
        """The same settings, without the sky of another day."""
        if self.today_only is None or self.today_only.day == day:
            return self
        return replace(self, today_only=None)


@dataclass(frozen=True)
class GalaxyBehavior:
    """Effective projector behavior after schedule/manual resolution."""

    theme: GalaxyTheme
    planet_speed: float
    ambient_effects: bool
    mode: BehaviorMode
    projector_language: ProjectorLanguage = ProjectorLanguage.ENGLISH
    asteroid_belt_enabled: bool = False
    comets_enabled: bool = False
    comet_frequency: EventFrequency = EventFrequency.NORMAL
    flyby_asteroids_enabled: bool = False
    flyby_frequency: EventFrequency = EventFrequency.NORMAL
    planet_rendering: PlanetRendering = PlanetRendering.CLASSIC
    calm_mode: bool = True
    clean_wall: bool = False
    planet_visits: bool = True
    newest_name_seconds: int = 30
    #: What the manager wrote for today.
    wall_words: str = ""


class SeasonalThemeResolver:
    """Which sky the wall shows: the one for today, the one chosen by hand, or the calendar's."""

    def __init__(self, calendar: HolidayCalendar | None = None):
        self._calendar = calendar or HolidayCalendar()

    def outlook(self, settings: GalaxyBehaviorSettings, day: date) -> HolidayOutlook:
        """What the calendar shows, and what comes. A sky chosen by hand does not change it."""
        return self._calendar.outlook(day, settings.region, settings.enabled_themes)

    def effective(
        self,
        settings: GalaxyBehaviorSettings,
        day: date,
    ) -> GalaxyBehavior:
        """Resolve the concrete behaviour that should be applied right now."""
        today_only = settings.on(day).today_only
        planet_speed = (
            min(settings.planet_speed, CALM_PLANET_SPEED)
            if settings.calm_mode
            else settings.planet_speed
        )
        return GalaxyBehavior(
            theme=today_only.theme if today_only else self._usual_theme(settings, day),
            planet_speed=planet_speed,
            ambient_effects=settings.ambient_effects,
            mode=settings.mode,
            projector_language=settings.projector_language,
            asteroid_belt_enabled=settings.asteroid_belt_enabled,
            comets_enabled=settings.comets_enabled,
            comet_frequency=settings.comet_frequency,
            flyby_asteroids_enabled=settings.flyby_asteroids_enabled,
            flyby_frequency=settings.flyby_frequency,
            planet_rendering=settings.planet_rendering,
            calm_mode=settings.calm_mode,
            clean_wall=settings.clean_wall,
            planet_visits=settings.planet_visits,
            newest_name_seconds=settings.newest_name_seconds,
            wall_words=today_only.words if today_only else "",
        )

    def _usual_theme(self, settings: GalaxyBehaviorSettings, day: date) -> GalaxyTheme:
        if settings.mode == BehaviorMode.MANUAL:
            return settings.manual_theme
        season = self._calendar.on(day, settings.region, settings.enabled_themes)
        return GalaxyTheme.DEFAULT if season is None else season.theme

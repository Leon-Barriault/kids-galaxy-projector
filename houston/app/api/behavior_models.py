"""HTTP request models for galaxy behavior management."""

from datetime import date

from pydantic import BaseModel, Field, field_validator

from app.application.behavior_use_cases import GalaxyBehaviorState
from app.domain.behavior import (
    DEFAULT_ENABLED_THEMES,
    LONGEST_NAME_SECONDS,
    MOST_WALL_LETTERS,
    BehaviorMode,
    CanadianRegion,
    EventFrequency,
    GalaxyBehaviorSettings,
    GalaxyTheme,
    OneDaySky,
    PlanetRendering,
    ProjectorLanguage,
    clean_wall_words,
)

#: A manager tablet that is older does not know them, so it cannot mean to skip them.
LATER_THEMES = (GalaxyTheme.VALENTINE, GalaxyTheme.SAINT_PATRICK, GalaxyTheme.BIRTHDAY)


class OneDayRequest(BaseModel):
    theme: GalaxyTheme
    words: str = Field(default="", max_length=200)
    #: Left out for a new wish. A page that sends every setting back sends the day too.
    day: date | None = None

    @field_validator("words")
    @classmethod
    def _fit_on_the_wall(cls, words: str) -> str:
        words = clean_wall_words(words)
        if len(words) > MOST_WALL_LETTERS:
            raise ValueError(f"at most {MOST_WALL_LETTERS} letters")
        return words


class BehaviorUpdateRequest(BaseModel):
    mode: BehaviorMode = BehaviorMode.AUTO
    manual_theme: GalaxyTheme = GalaxyTheme.DEFAULT
    region: CanadianRegion = CanadianRegion.QUEBEC
    planet_speed: float = Field(default=1.0, ge=0.25, le=2.0)
    ambient_effects: bool = True
    projector_language: ProjectorLanguage = ProjectorLanguage.ENGLISH
    asteroid_belt_enabled: bool = False
    comets_enabled: bool = False
    comet_frequency: EventFrequency = EventFrequency.NORMAL
    flyby_asteroids_enabled: bool = False
    flyby_frequency: EventFrequency = EventFrequency.NORMAL
    # Left out by manager builds that predate them: the room keeps what it has.
    planet_rendering: PlanetRendering | None = None
    planet_visits: bool | None = None
    newest_name_seconds: int | None = Field(default=None, ge=0, le=LONGEST_NAME_SECONDS)
    calm_mode: bool = True
    clean_wall: bool = False
    enabled_themes: list[GalaxyTheme] = Field(default_factory=lambda: list(DEFAULT_ENABLED_THEMES))
    # One sky for one day, or null to give the wall back.
    today_only: OneDayRequest | None = None

    @property
    def _is_from_before(self) -> bool:
        return "today_only" not in self.model_fields_set

    def _enabled(self, current: GalaxyBehaviorSettings) -> tuple[GalaxyTheme, ...]:
        if not self._is_from_before:
            return tuple(self.enabled_themes)
        unknown = [theme for theme in LATER_THEMES if theme in current.enabled_themes]
        return (*(theme for theme in self.enabled_themes if theme not in LATER_THEMES), *unknown)

    def _today_only(self, current: GalaxyBehaviorSettings, today: date) -> OneDaySky | None:
        if self._is_from_before:
            return current.today_only
        wish = self.today_only
        # A page that stayed open over midnight still holds the sky of yesterday.
        if wish is None or (wish.day or today) != today:
            return None
        return OneDaySky(theme=wish.theme, day=today, words=wish.words)

    def to_domain(self, state: GalaxyBehaviorState) -> GalaxyBehaviorSettings:
        current = state.settings
        return GalaxyBehaviorSettings(
            mode=self.mode,
            manual_theme=self.manual_theme,
            region=self.region,
            planet_speed=self.planet_speed,
            ambient_effects=self.ambient_effects,
            projector_language=self.projector_language,
            asteroid_belt_enabled=self.asteroid_belt_enabled,
            comets_enabled=self.comets_enabled,
            comet_frequency=self.comet_frequency,
            flyby_asteroids_enabled=self.flyby_asteroids_enabled,
            flyby_frequency=self.flyby_frequency,
            planet_rendering=self.planet_rendering or current.planet_rendering,
            calm_mode=self.calm_mode,
            clean_wall=self.clean_wall,
            planet_visits=(
                current.planet_visits if self.planet_visits is None else self.planet_visits
            ),
            newest_name_seconds=(
                current.newest_name_seconds
                if self.newest_name_seconds is None
                else self.newest_name_seconds
            ),
            enabled_themes=self._enabled(current),
            today_only=self._today_only(current, state.outlook.today),
        )

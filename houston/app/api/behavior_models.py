"""HTTP request models for galaxy behavior management."""

from pydantic import BaseModel, Field

from app.domain.behavior import (
    DEFAULT_ENABLED_THEMES,
    LONGEST_NAME_SECONDS,
    BehaviorMode,
    CanadianRegion,
    EventFrequency,
    GalaxyBehaviorSettings,
    GalaxyTheme,
    PlanetRendering,
    ProjectorLanguage,
)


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

    def to_domain(self, current: GalaxyBehaviorSettings) -> GalaxyBehaviorSettings:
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
            enabled_themes=tuple(self.enabled_themes),
        )

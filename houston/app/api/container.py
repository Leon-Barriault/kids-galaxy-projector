"""HTTP-layer dependency container.

``build_router`` used to take seventeen positional collaborators. Grouping them
here keeps the composition root explicit without changing any route contract.
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass

from app.api.auth import AuthorizationPolicy
from app.api.projector_assets import BuildFingerprint
from app.application.app_sharing import AppSharing
from app.application.behavior_use_cases import (
    ForgetWallWordsUseCase,
    GetGalaxyBehaviorUseCase,
    UpdateGalaxyBehaviorUseCase,
)
from app.application.enrollment_use_cases import EnrollmentUseCases
from app.application.joining import Joining
from app.application.manager_page_access import ManagerPageAccess
from app.application.room_health import GetRoomHealthUseCase
from app.application.use_cases import (
    ClearPlanetNamesUseCase,
    ClearPlanetsUseCase,
    DeletePlanetUseCase,
    GetCurrentPlanetUseCase,
    GetCurrentSceneUseCase,
    GetPlanetByIdUseCase,
    ListRecentPlanetsUseCase,
    SubmitPlanetUseCase,
)
from app.config import Settings
from app.domain.galaxy import Galaxy
from app.ports import (
    CertificateSigner,
    EnrollmentStore,
    EventPublisher,
    PlanetExportRenderer,
    PlanetRepository,
    WifiStore,
)


@dataclass(frozen=True)
class ApiContainer:
    submit_planet: SubmitPlanetUseCase
    get_current_planet: GetCurrentPlanetUseCase
    get_current_scene: GetCurrentSceneUseCase
    get_planet: GetPlanetByIdUseCase
    list_recent_planets: ListRecentPlanetsUseCase
    delete_planet: DeletePlanetUseCase
    clear_planets: ClearPlanetsUseCase
    clear_planet_names: ClearPlanetNamesUseCase
    get_behavior: GetGalaxyBehaviorUseCase
    update_behavior: UpdateGalaxyBehaviorUseCase
    forget_wall_words: ForgetWallWordsUseCase
    get_room_health: GetRoomHealthUseCase
    repository: PlanetRepository
    export_renderer: PlanetExportRenderer
    publisher: EventPublisher
    galaxy: Callable[[], Galaxy]
    authorizer: AuthorizationPolicy
    settings: Settings
    manager_page: ManagerPageAccess
    build_fingerprint: BuildFingerprint | None = None
    enrollment: EnrollmentUseCases | None = None
    enrollment_store: EnrollmentStore | None = None
    certificate_signer: CertificateSigner | None = None
    setup_wizard: object | None = None
    page_language: Callable[[], str] | None = None
    app_sharing: AppSharing | None = None
    joining: Joining | None = None
    wifi_store: WifiStore | None = None

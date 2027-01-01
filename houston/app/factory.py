"""Composition root for the Kids Galaxy service."""

import asyncio
import contextlib
import logging
import os
import time
from pathlib import Path

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.auth import AuthorizationPolicy
from app.api.container import ApiContainer
from app.api.http_errors import install_domain_error_handler
from app.api.http_security import RequestSizeLimitMiddleware, SecurityHeadersMiddleware
from app.api.link_privacy import hide_link_codes
from app.api.local_page import MANAGER_PAGE_COOKIE, sent_by_own_page
from app.api.projector_assets import BuildFingerprint, ProjectorStaticFiles
from app.api.room_health_middleware import RoomHealthMiddleware
from app.api.routes import build_router
from app.api.sse import install_graceful_stream_shutdown
from app.application.app_sharing import AppSharing
from app.application.behavior_use_cases import (
    ForgetWallWordsUseCase,
    GetGalaxyBehaviorUseCase,
    UpdateGalaxyBehaviorUseCase,
)
from app.application.enrollment_use_cases import EnrollmentUseCases
from app.application.joining import Joining
from app.application.manager_page_access import ManagerPageAccess
from app.application.recent_launches import RecentLaunches
from app.application.room_health import GetRoomHealthUseCase
from app.application.room_identity import RoomIdentity
from app.application.setup_wizard import SetupWizard, live_room_facts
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
from app.domain.behavior import SeasonalThemeResolver
from app.domain.galaxy import Galaxy
from app.domain.setup_wizard import ALLOWED_TIMEZONES
from app.infrastructure.app_shelf import FolderAppShelf
from app.infrastructure.behavior_repository import JsonBehaviorRepository
from app.infrastructure.certificate_signer import (
    LocalEnrollmentSigner,
    UnavailableSigner,
    UnixSocketCertificateSigner,
)
from app.infrastructure.certificate_validity import FileCertificateInspector
from app.infrastructure.clock import SystemClock, timezone_of_this_computer
from app.infrastructure.enrollment_store import JsonEnrollmentStore
from app.infrastructure.event_publisher import InMemoryEventPublisher
from app.infrastructure.filesystem_repository import FileSystemPlanetRepository
from app.infrastructure.image_processor import PillowImageProcessor
from app.infrastructure.lan_address import lan_address
from app.infrastructure.local_dev_certs import ensure_local_dev_certificates
from app.infrastructure.manager_pin_store import JsonPinStore, ScryptPinHasher
from app.infrastructure.rate_limiter import InMemoryRateLimiter
from app.infrastructure.room_health import InMemoryRoomHealth
from app.infrastructure.service_advertiser import (
    NullServiceAdvertiser,
    ZeroconfServiceAdvertiser,
    keep_advertised,
)
from app.infrastructure.setup_probes import (
    LocalFirewallProbe,
    LocalNetworkProbe,
    RememberedCards,
    RememberedFirewall,
)
from app.infrastructure.setup_wizard_store import JsonSetupWizardStore
from app.infrastructure.ui_language import page_language, read_ui_language, write_ui_language
from app.infrastructure.webgl_planet_export_renderer import WebglPlanetExportRenderer
from app.infrastructure.wifi_store import JsonWifiStore
from app.ports import CertificateSigner

logger = logging.getLogger("kids-galaxy")


def create_app(
    settings: Settings | None = None,
    certificate_signer: CertificateSigner | None = None,
) -> FastAPI:
    settings = settings or Settings.from_env()
    logging.basicConfig(level=logging.INFO)
    hide_link_codes(logging.getLogger("uvicorn.access"))

    room_health = InMemoryRoomHealth()
    behavior_repository = JsonBehaviorRepository(settings.state_dir)
    publisher = InMemoryEventPublisher()
    rate_limiter = InMemoryRateLimiter(cooldown_seconds=settings.rate_limit_seconds)
    image_processor = PillowImageProcessor()
    # Projector snapshots are derived render-cache artifacts. Keep the cache
    # generation in the directory name so a framing/rendering fix cannot keep
    # serving an older clipped 700x700 capture after deployment. Existing planets
    # are republished when the projector page reloads and rebuilds its gallery.
    export_renderer = WebglPlanetExportRenderer(settings.state_dir / "projector-snapshots-v2")
    repository = FileSystemPlanetRepository(
        settings.upload_dir,
        gallery_size=settings.gallery_size,
        on_removed=export_renderer.discard_projector_snapshot,
    )
    export_renderer.keep_only_projector_snapshots(repository.stored_ids())
    enrollment_store = JsonEnrollmentStore(settings.state_dir)
    allow_local_dev_pki = (
        settings.insecure_dev
        and not settings.authorization_enabled
        and not settings.enroll_signer_socket
    )
    if allow_local_dev_pki:
        try:
            ensure_local_dev_certificates(settings.cert_dir)
        except (OSError, RuntimeError):
            logger.exception("Local development certificates could not be prepared")
        logger.warning(
            "INSECURE_DEV is on. Local Compose publishes port 8000 on "
            "HOUSTON_BIND (default 127.0.0.1). The emulator uses 10.0.2.2. "
            "Set HOUSTON_BIND=0.0.0.0 for a real tablet on Wi-Fi. "
            "A field room uses docker-compose.secure.yml and keeps FastAPI on loopback."
        )
    if certificate_signer is None:
        if settings.enroll_signer_socket:
            certificate_signer = UnixSocketCertificateSigner(
                settings.enroll_signer_socket,
                settings.cert_dir,
            )
        elif allow_local_dev_pki and (settings.cert_dir / "enrollment-ca.key").is_file():
            certificate_signer = LocalEnrollmentSigner(settings.cert_dir, settings.state_dir)
        elif _native_windows_can_sign(settings.cert_dir):
            # Native Windows has no Unix-socket sidecar. The service account
            # reads the enrollment intermediate; the root key stays unused.
            certificate_signer = LocalEnrollmentSigner(settings.cert_dir, settings.state_dir)
        else:
            certificate_signer = UnavailableSigner()
    enrollment = EnrollmentUseCases(
        enrollment_store,
        certificate_signer,
        certificates=FileCertificateInspector(settings.cert_dir),
    )
    _import_legacy_tablets(settings.state_dir, settings.cert_dir, enrollment)
    manager_page = ManagerPageAccess(JsonPinStore(settings.state_dir), ScryptPinHasher())
    authorizer = AuthorizationPolicy(
        settings,
        is_revoked=enrollment.is_revoked,
        manager_page_is_open=lambda request: (
            sent_by_own_page(request)
            and manager_page.is_unlocked(request.cookies.get(MANAGER_PAGE_COOKIE))
        ),
    )
    wizard_store = JsonSetupWizardStore(settings.state_dir)
    identity = RoomIdentity(wizard_store, Galaxy(name=settings.galaxy_name))
    clock = SystemClock(timezone=identity.timezone)
    seasonal_resolver = SeasonalThemeResolver()

    submit_planet = SubmitPlanetUseCase(
        repository=repository,
        publisher=publisher,
        rate_limiter=rate_limiter,
        image_processor=image_processor,
        recent_launches=RecentLaunches(),
        retention=settings.max_stored_planets,
    )
    get_current_planet = GetCurrentPlanetUseCase(repository)
    get_planet = GetPlanetByIdUseCase(
        repository,
        max_scan=settings.max_stored_planets,
    )
    get_current_scene = GetCurrentSceneUseCase(
        repository,
        max_planets=settings.gallery_size,
    )
    list_recent_planets = ListRecentPlanetsUseCase(
        repository,
        max_limit=settings.max_stored_planets,
    )
    delete_planet = DeletePlanetUseCase(repository=repository, publisher=publisher)
    clear_planet_names = ClearPlanetNamesUseCase(repository=repository, publisher=publisher)
    clear_planets = ClearPlanetsUseCase(repository=repository, publisher=publisher)
    get_behavior = GetGalaxyBehaviorUseCase(
        behavior_repository,
        clock,
        seasonal_resolver,
    )
    update_behavior = UpdateGalaxyBehaviorUseCase(
        behavior_repository,
        publisher,
        clock,
        seasonal_resolver,
    )
    get_room_health = GetRoomHealthUseCase(
        room_health,
        publisher,
        time.time,
    )
    advertiser = (
        ZeroconfServiceAdvertiser(
            identity.galaxy,
            settings.port,
            scheme=settings.advertise_scheme,
            hostname=settings.advertise_host,
        )
        if settings.advertise
        else NullServiceAdvertiser()
    )
    network = LocalNetworkProbe(
        announced=lambda: advertiser.announced,
        authorization_enabled=settings.authorization_enabled,
        port=settings.port,
        lan_ip=lambda: settings.room_address or lan_address(),
    )
    app_sharing = AppSharing(
        FolderAppShelf(settings.apps_dir),
        network,
        folder=settings.apps_folder_name or str(settings.apps_dir.resolve()),
        on_the_bench=not settings.authorization_enabled,
    )
    room_cards = RememberedCards(settings.cert_dir)
    setup_wizard = SetupWizard(
        wizard_store,
        network,
        RememberedFirewall(LocalFirewallProbe()),
        room_cards,
        get_behavior,
        update_behavior,
        lambda: live_room_facts(
            enrollment=enrollment,
            health=get_room_health,
            certificates_required=settings.authorization_enabled,
        ),
        identity=identity,
        first_timezone=timezone_of_this_computer(ALLOWED_TIMEZONES),
        certificate_expiry=room_cards.room_certificate_expires_at,
        room_language=lambda: read_ui_language(settings.room_config_dir),
        save_room_language=lambda language: write_ui_language(settings.room_config_dir, language),
    )

    def current_page_language() -> str:
        saved = read_ui_language(settings.room_config_dir)
        projector = get_behavior.execute().settings.projector_language.value
        return page_language(saved, projector)

    @contextlib.asynccontextmanager
    async def lifespan(_app: FastAPI):
        # In the background: finding the network must not delay the first planet.
        discovery = asyncio.create_task(keep_advertised(advertiser))
        restore_signals = install_graceful_stream_shutdown(publisher)
        try:
            yield
        finally:
            # Release any stream still open. Uvicorn runs this only after
            # responses finish, so the signal hook above is what actually
            # unblocks a graceful stop; this covers other shutdown paths.
            publisher.request_disconnect()
            restore_signals()
            discovery.cancel()
            await asyncio.to_thread(advertiser.stop)

    app = FastAPI(
        lifespan=lifespan,
        title="Kids Galaxy Projector",
        description="Secure backend for the kid planet drawing project",
        version="1.7.0",
        docs_url="/docs" if settings.is_development else None,
        redoc_url=None,
    )

    app.add_middleware(
        CORSMiddleware,
        allow_origins=list(settings.allowed_origins),
        allow_credentials=False,
        allow_methods=["GET", "POST", "PUT", "DELETE"],
        allow_headers=["*"],
    )
    app.add_middleware(SecurityHeadersMiddleware)
    app.add_middleware(
        RoomHealthMiddleware,
        recorder=room_health,
        authorizer=authorizer,
    )
    app.add_middleware(
        RequestSizeLimitMiddleware,
        max_body_size=settings.max_request_bytes,
        max_file_size=settings.max_file_size,
    )

    # Revalidated on every load and reachable under a per-build prefix, so the
    # wall cannot keep running a projector the server no longer serves.
    build_fingerprint = BuildFingerprint(settings.static_dir)
    if settings.static_dir.is_dir():
        app.mount(
            "/static",
            ProjectorStaticFiles(directory=settings.static_dir),
            name="static",
        )
    else:
        logger.warning("Static directory %s not found", settings.static_dir)

    install_domain_error_handler(app)
    app.include_router(
        build_router(
            ApiContainer(
                submit_planet=submit_planet,
                get_current_planet=get_current_planet,
                get_current_scene=get_current_scene,
                get_planet=get_planet,
                list_recent_planets=list_recent_planets,
                delete_planet=delete_planet,
                clear_planets=clear_planets,
                clear_planet_names=clear_planet_names,
                get_behavior=get_behavior,
                update_behavior=update_behavior,
                forget_wall_words=ForgetWallWordsUseCase(behavior_repository, update_behavior),
                get_room_health=get_room_health,
                repository=repository,
                export_renderer=export_renderer,
                publisher=publisher,
                galaxy=identity.galaxy,
                authorizer=authorizer,
                settings=settings,
                manager_page=manager_page,
                build_fingerprint=build_fingerprint,
                enrollment=enrollment,
                enrollment_store=enrollment_store,
                certificate_signer=certificate_signer,
                setup_wizard=setup_wizard,
                page_language=current_page_language,
                app_sharing=app_sharing,
                joining=Joining(enrollment),
                wifi_store=JsonWifiStore(settings.state_dir),
            )
        )
    )

    app.state.settings = settings
    app.state.repository = repository
    app.state.behavior_repository = behavior_repository
    app.state.publisher = publisher
    app.state.rate_limiter = rate_limiter
    app.state.advertiser = advertiser
    app.state.authorizer = authorizer
    app.state.export_renderer = export_renderer
    app.state.room_health = room_health
    app.state.enrollment = enrollment
    app.state.enrollment_store = enrollment_store
    return app


def _native_windows_can_sign(cert_dir: Path) -> bool:
    return os.name == "nt" and (Path(cert_dir) / "enrollment-ca.key").is_file()


def _import_legacy_tablets(state_dir, cert_dir, enrollment: EnrollmentUseCases) -> None:
    from app.domain.enrollment import normalize_serial

    manifest = Path(state_dir) / "legacy-tablets.json"
    if manifest.is_file():
        import json

        payload = json.loads(manifest.read_text(encoding="utf-8"))
        for item in payload.get("tablets", []):
            name = str(item.get("name") or "").strip()
            role = str(item.get("role") or "").strip()
            serial = normalize_serial(str(item.get("serial") or ""))
            if name and role and serial != "0":
                enrollment.import_legacy_tablet(name=name, role_value=role, serial=serial)
        return

    tablets_dir = Path(cert_dir) / "tablets"
    if not tablets_dir.is_dir():
        return
    import subprocess

    from app.infrastructure.openssl_runtime import run_openssl

    for folder in tablets_dir.iterdir():
        if not folder.is_dir() or ".revoked-" in folder.name:
            continue
        cert = folder / "client.crt"
        role_file = folder / "role.txt"
        if not cert.is_file() or not role_file.is_file():
            continue
        role = role_file.read_text(encoding="utf-8").strip()
        try:
            serial = (
                run_openssl(
                    ["openssl", "x509", "-in", str(cert), "-noout", "-serial"],
                    check=True,
                    capture_output=True,
                    text=True,
                    timeout=30,
                )
                .stdout.strip()
                .split("=", 1)[-1]
            )
        except (OSError, subprocess.CalledProcessError):
            continue
        enrollment.import_legacy_tablet(
            name=folder.name,
            role_value=role,
            serial=normalize_serial(serial),
        )

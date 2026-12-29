"""Ports: abstractions the application layer depends on.

These interfaces define the contracts between the application (use-case)
layer and the outside world. Concrete implementations live in the
infrastructure package. The application layer must never import concrete
adapters; it only depends on these ports.

Keeping the ports here (rather than inside the domain) allows the domain
to stay free of any knowledge of persistence, events, rate-limiting, or
image processing.
"""

from abc import ABC, abstractmethod
from contextlib import AbstractAsyncContextManager
from datetime import date
from pathlib import Path

from app.application.event_types import ApplicationEvent
from app.domain.app_sharing import AppFile
from app.domain.behavior import GalaxyBehaviorSettings
from app.domain.enrollment import EnrollmentToken, PublicKeyInfo, TabletRecord, TabletRole
from app.domain.manager_page import PinRecord
from app.domain.planet import Planet
from app.domain.planet_customization import (
    DEFAULT_CRATER_COLOR,
    DEFAULT_MOUNTAIN_COLOR,
    DEFAULT_RING_COLOR,
)
from app.domain.room_wifi import RoomWifi
from app.domain.setup_wizard import SetupChoices


class PlanetRepository(ABC):
    """Persistence port for Planet entities."""

    @abstractmethod
    def save(self, planet_id: str, display_name: str, image_bytes: bytes) -> Planet:
        """Store a classic image plus its display name and return the entity."""

    def save_designed(
        self,
        planet_id: str,
        display_name: str,
        image_bytes: bytes,
        style: str,
        companions: tuple[str, ...],
        ring_color: str = DEFAULT_RING_COLOR,
        crater_color: str = DEFAULT_CRATER_COLOR,
        mountain_color: str = DEFAULT_MOUNTAIN_COLOR,
        body_color: str | None = None,
    ) -> Planet:
        """Store richer design metadata; simple adapters may fall back to save()."""
        return self.save(planet_id, display_name, image_bytes)

    def save_designed_with_manifest(
        self,
        planet_id: str,
        display_name: str,
        image_bytes: bytes,
        style: str,
        companions: tuple[str, ...],
        drawing_manifest: dict,
        ring_color: str = DEFAULT_RING_COLOR,
        crater_color: str = DEFAULT_CRATER_COLOR,
        mountain_color: str = DEFAULT_MOUNTAIN_COLOR,
        body_color: str | None = None,
    ) -> Planet:
        """Store design metadata plus the tablet-authored vector drawing sidecar."""
        return self.save_designed(
            planet_id=planet_id,
            display_name=display_name,
            image_bytes=image_bytes,
            style=style,
            companions=companions,
            ring_color=ring_color,
            crater_color=crater_color,
            mountain_color=mountain_color,
            body_color=body_color,
        )

    @abstractmethod
    def latest(self) -> Planet | None:
        """Most recently stored planet, or None if there are none."""

    @abstractmethod
    def recent(self, limit: int) -> list[Planet]:
        """Newest `limit` planets, newest first."""

    @abstractmethod
    def clear_names(self) -> int:
        """Blank stored planet names and keep the drawings. Safe to call twice."""

    @abstractmethod
    def clear(self) -> list[Planet]:
        """Remove every stored planet and return what was removed."""

    @abstractmethod
    def prune(self, keep: int) -> None:
        """Delete all but the newest `keep` planets."""

    @abstractmethod
    def delete(self, planet_id: str) -> Planet | None:
        """Remove one planet by id, returning it when found."""

    @abstractmethod
    def resolve_image(self, filename: str) -> Path | None:
        """Resolve a public image/sidecar filename inside the backing store."""


class PlanetExportRenderer(ABC):
    """Create authoritative Pi-side previews and printable planet exports."""

    def store_projector_snapshot(self, planet: Planet, png_bytes: bytes) -> None:
        """Persist a finalized WebGL hero image supplied by the projector browser."""
        raise NotImplementedError

    def has_projector_snapshot(self, planet: Planet) -> bool:
        """Whether the finalized WebGL hero image is ready for print/PDF export."""
        return False

    @abstractmethod
    def render_preview(self, planet: Planet, image_path: Path) -> bytes:
        """Return a PNG preview using the projector artwork projection contract."""

    @abstractmethod
    def render_print_sheet(
        self,
        planet: Planet,
        image_path: Path,
        *,
        locale: str = "en",
    ) -> bytes:
        """Return a PNG print sheet containing the rendered planet and kid drawing."""

    @abstractmethod
    def render_print_pdf(
        self,
        planet: Planet,
        image_path: Path,
        *,
        locale: str = "en",
    ) -> bytes:
        """Return the same print sheet as a one-page PDF."""

    @abstractmethod
    def export_stl(
        self,
        planet: Planet,
        image_path: Path,
        diameter_mm: float,
    ) -> bytes:
        """Return a manifold spherical lithophane matching the projector mapping."""


class BehaviorRepository(ABC):
    """Persistence for operator-selected galaxy behaviour settings."""

    @abstractmethod
    def load(self) -> GalaxyBehaviorSettings:
        """Load persisted projector behavior settings or their defaults."""

    @abstractmethod
    def save(self, settings: GalaxyBehaviorSettings) -> None:
        """Persist operator-selected behavior settings or their defaults."""


class RoomHealthRecorder(ABC):
    """Records tablet/wall presence and recent request failures."""

    @abstractmethod
    def note_client(self, role: str, client_key: str, seen_at: float) -> None:
        """Remember that a kid, manager, or projector client just spoke."""

    @abstractmethod
    def note_error(self, status_code: int, path: str, recorded_at: float) -> None:
        """Remember a failed request the manager may need to see."""

    @abstractmethod
    def snapshot(self, *, wall_listeners: int, now: float):
        """Return the current room-health snapshot."""


class Clock(ABC):
    """Abstraction over the system calendar."""

    @abstractmethod
    def today(self) -> date:
        """Return the Pi's current local calendar day."""


class EventPublisher(ABC):
    """Fan-out of typed application events to connected adapters."""

    @abstractmethod
    def publish(self, event: ApplicationEvent) -> None:
        """Deliver an event to all subscribers without blocking the caller."""

    @abstractmethod
    def subscribe(self) -> AbstractAsyncContextManager:
        """Async context manager yielding a queue of application events.

        A queued ``None`` is not an event. It asks the subscriber to finish
        so a long-lived stream can end. ``request_disconnect`` is what
        enqueues it.
        """

    def request_disconnect(self) -> None:
        """Ask every subscriber to finish.

        The default does nothing. Streaming adapters override it so a
        graceful process stop is not stuck behind an infinite response.
        """
        return


class RateLimiter(ABC):
    """Per-client upload cooldown."""

    @abstractmethod
    def check(self, key: str) -> None:
        """Raise when `key` is still within this client's cooldown."""

    @abstractmethod
    def record(self, key: str) -> None:
        """Mark a successful upload, starting this client's cooldown."""


class ServiceAdvertiser(ABC):
    """Publishes the galaxy on the local network (mDNS / Zeroconf)."""

    @property
    def announced(self) -> bool:
        """Whether tablets can find this galaxy by themselves right now."""
        return False

    @abstractmethod
    def start(self) -> None:
        """Publish this galaxy on the local network. May block."""

    def refresh(self) -> None:
        """Publish again if the address or the name changed. The default does nothing."""
        return

    @abstractmethod
    def stop(self) -> None:
        """Withdraw the local-network advertisement. May block."""


class ImageProcessor(ABC):
    """Security-normalising image pipeline."""

    @abstractmethod
    def normalize_to_png(
        self,
        image_bytes: bytes,
        max_dimension: int,
        target_size: int,
    ) -> bytes:
        """Decode, validate dimensions and return a normalized PNG."""


class EnrollmentStore(ABC):
    """Persistence for enrollment tokens, the tablet registry, and revocations."""

    @abstractmethod
    def load_tokens(self) -> list[EnrollmentToken]:
        """Return every stored enrollment token."""

    @abstractmethod
    def save_tokens(self, tokens: list[EnrollmentToken]) -> None:
        """Replace the stored token set."""

    @abstractmethod
    def load_tablets(self) -> list[TabletRecord]:
        """Return the no-PII tablet registry."""

    @abstractmethod
    def save_tablets(self, tablets: list[TabletRecord]) -> None:
        """Replace the tablet registry."""

    @abstractmethod
    def revoked_serials(self) -> frozenset[str]:
        """Return uppercase serials that must be refused immediately."""

    @abstractmethod
    def revoke_serial(self, serial: str) -> None:
        """Persist a serial so later requests fail closed."""

    @abstractmethod
    def setup_unlocked_until(self) -> float:
        """Unix timestamp until which the local setup page may mint tokens."""

    @abstractmethod
    def unlock_setup(self, until_timestamp: float) -> None:
        """Allow the loopback setup page to mint tokens until this time."""

    @abstractmethod
    def setup_secret_matches(self) -> bool:
        """Return True when the local admin secret matches the stored unlock."""

    def locked(self):
        """Serialize token burns and registry writes. Default is a no-op."""
        from contextlib import nullcontext

        return nullcontext()


class CertificateSigner(ABC):
    """Signs tablet certificates without exposing a CA private key to the API."""

    def ensure_ready(self) -> None:
        """Raise CertificateSignerUnavailable when no card can be signed right now.

        Asked before a QR code is shown and before its token is spent, so a
        signer that is down costs a clear message and not a wasted code.
        """
        return

    @abstractmethod
    def inspect_csr(self, csr_pem: str) -> PublicKeyInfo:
        """Verify CSR proof-of-possession and return the public key info."""

    @abstractmethod
    def sign_tablet(
        self,
        csr_pem: str,
        *,
        role: TabletRole,
        common_name: str,
        serial_hex: str,
        not_before: str,
        not_after: str,
    ) -> str:
        """Return a PEM certificate. Subject and extensions come from the server."""

    @abstractmethod
    def room_ca_pem(self) -> str:
        """Return the room CA certificate presented to tablets."""

    @abstractmethod
    def enrollment_ca_pem(self) -> str:
        """Return the enrollment intermediate certificate."""

    @abstractmethod
    def ca_fingerprint_sha256(self) -> str:
        """SHA-256 fingerprint of the room CA certificate, lowercase hex."""

    @abstractmethod
    def revoke_serial(self, serial_hex: str, *, legacy: bool) -> None:
        """Add a serial to the matching cancel list and refresh nginx's CRL."""


class CertificateSignerUnavailable(RuntimeError):
    """The signing sidecar or enrollment CA is not ready."""


class PinStore(ABC):
    """Keeps the PIN of the manager page. Read each time: a command can remove it."""

    @abstractmethod
    def load(self) -> PinRecord | None:
        """The stored PIN, or None when nobody has chosen one."""

    @abstractmethod
    def save(self, record: PinRecord) -> None:
        """Replace the stored PIN and its count of wrong tries."""


class PinHasher(ABC):
    @abstractmethod
    def hash(self, pin: str) -> str:
        """Turn a PIN into a text that does not reveal it."""

    @abstractmethod
    def matches(self, pin: str, pin_hash: str) -> bool:
        """Whether this PIN made that text. False for a damaged text."""


class CertificateInspector(ABC):
    @abstractmethod
    def room_certificate_status(self):
        """Return whether the room CA and related cards are currently usable."""


class SetupWizardStore(ABC):
    """Persistence for the loopback first-run wizard."""

    @abstractmethod
    def load(self) -> SetupChoices | None:
        """Return the saved wizard choices, or None for a new room."""

    @abstractmethod
    def save(self, choices: SetupChoices) -> None:
        """Replace the saved wizard choices."""


class AppShelf(ABC):
    """The app files that an adult put on this computer."""

    @abstractmethod
    def files(self) -> tuple[AppFile, ...]:
        """Describe every readable app file. Never raises for a file that is not one."""


class WifiStore(ABC):
    """Remembers the Wi-Fi of the room, once an adult has typed it."""

    @abstractmethod
    def load(self) -> RoomWifi | None:
        """The Wi-Fi of the room, or None."""

    @abstractmethod
    def save(self, wifi: RoomWifi | None) -> None:
        """Remember this Wi-Fi, or forget it."""


class NetworkProbe(ABC):
    """LAN address and discovery facts shown on the setup wizard."""

    @abstractmethod
    def facts(self):
        """Return the current tablet-facing network facts."""


class FirewallProbe(ABC):
    """Private-network firewall facts shown on the setup wizard."""

    @abstractmethod
    def facts(self):
        """Return whether tablets can reach this computer on a private network."""

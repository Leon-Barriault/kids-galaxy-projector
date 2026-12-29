"""
Configuration.

All environment reading happens here, once, so the rest of the code takes
explicit values instead of consulting os.environ at import time.
"""

import ipaddress
import os
from dataclasses import dataclass
from pathlib import Path

from app.domain.drawing_manifest import MAX_MANIFEST_BYTES

DEFAULT_MAX_FILE_SIZE = 5 * 1024 * 1024
DEFAULT_MAX_DIMENSION = 2048
DEFAULT_TEXTURE_SIZE = 1024
DEFAULT_RATE_LIMIT_SECONDS = 3.0
DEFAULT_MAX_STORED_PLANETS = 30
DEFAULT_GALLERY_SIZE = 12
DEFAULT_GALAXY_NAME = "Kids Galaxy"
DEFAULT_ADVERTISE = True
DEFAULT_ADVERTISE_SCHEME = "http"
ADVERTISE_SCHEMES = ("http", "https")
DEFAULT_ADVERTISE_HOST = "kids-galaxy.local"
DEFAULT_AUTHORIZATION_ENABLED = True
DEFAULT_TRUSTED_ROLE_PROXY_HOSTS = ("127.0.0.1", "::1")
DEFAULT_ALLOWED_ORIGINS: tuple[str, ...] = ()
MULTIPART_OVERHEAD_BYTES = 256 * 1024


@dataclass(frozen=True)
class Settings:
    upload_dir: Path = Path("uploads")
    state_dir: Path = Path("state")
    static_dir: Path = Path("static")
    max_file_size: int = DEFAULT_MAX_FILE_SIZE
    max_dimension: int = DEFAULT_MAX_DIMENSION
    texture_size: int = DEFAULT_TEXTURE_SIZE
    rate_limit_seconds: float = DEFAULT_RATE_LIMIT_SECONDS
    max_stored_planets: int = DEFAULT_MAX_STORED_PLANETS
    gallery_size: int = DEFAULT_GALLERY_SIZE
    galaxy_name: str = DEFAULT_GALAXY_NAME
    advertise: bool = DEFAULT_ADVERTISE
    advertise_scheme: str = DEFAULT_ADVERTISE_SCHEME
    advertise_host: str = DEFAULT_ADVERTISE_HOST
    authorization_enabled: bool = DEFAULT_AUTHORIZATION_ENABLED
    trusted_role_proxy_hosts: tuple[str, ...] = DEFAULT_TRUSTED_ROLE_PROXY_HOSTS
    port: int = 8000
    allowed_origins: tuple[str, ...] = DEFAULT_ALLOWED_ORIGINS
    environment: str = "production"
    cert_dir: Path = Path("certs")
    apps_dir: Path = Path("apps")
    #: The same folder as the adult knows it. In a container the path is another one.
    apps_folder_name: str = ""
    #: Where tablets find this computer, when it cannot see that itself.
    room_address: str | None = None
    enroll_signer_socket: Path | None = None
    insecure_dev: bool = False

    @property
    def is_development(self) -> bool:
        return self.environment.lower() in {"development", "dev", "local"}

    @property
    def room_config_dir(self) -> Path:
        """Installer settings sit beside the room state, not inside it."""
        return self.state_dir.parent / "config"

    @property
    def max_request_bytes(self) -> int:
        """Hard cap for any request body, including multipart framing."""
        return self.max_file_size + MAX_MANIFEST_BYTES + MULTIPART_OVERHEAD_BYTES

    @classmethod
    def from_env(cls, env: dict[str, str] | None = None) -> "Settings":
        source = os.environ if env is None else env

        def _int(key: str, default: int) -> int:
            raw = source.get(key)
            if raw is None or not raw.strip():
                return default
            try:
                return int(raw)
            except ValueError:
                return default

        def _limit(key: str, default: int) -> int:
            """A size or a count. Zero of them would switch the feature off."""
            value = _int(key, default)
            return value if value > 0 else default

        def _float(key: str, default: float) -> float:
            raw = source.get(key)
            if raw is None or not raw.strip():
                return default
            try:
                value = float(raw)
            except ValueError:
                return default
            if value != value or value in {float("inf"), float("-inf")}:
                return default
            return value

        def _flag(key: str, *, default: bool) -> bool:
            raw = (source.get(key) or "").strip().lower()
            if not raw:
                return default
            return raw not in {"0", "false", "no", "off"}

        def _choice(key: str, allowed: tuple[str, ...], default: str) -> str:
            raw = (source.get(key) or "").strip().lower()
            return raw if raw in allowed else default

        def _advertise_host(raw: str | None) -> str:
            host = (raw or "").strip().lower().rstrip(".")
            if host.endswith(".local") and all(
                part.replace("-", "").isalnum() for part in host.split(".") if part
            ):
                return host
            return DEFAULT_ADVERTISE_HOST

        def _address(key: str) -> str | None:
            """An IPv4 address. Anything else would only end in a dead QR code."""
            raw = (source.get(key) or "").strip()
            try:
                return str(ipaddress.IPv4Address(raw))
            except ValueError:
                return None

        def _csv(key: str, default: tuple[str, ...]) -> tuple[str, ...]:
            raw = source.get(key)
            if raw is None or not raw.strip():
                return default
            values = tuple(value.strip() for value in raw.split(",") if value.strip())
            return values or default

        insecure_dev = _flag("INSECURE_DEV", default=False)
        authorization_enabled = _flag(
            "AUTHORIZATION_ENABLED",
            default=False if insecure_dev else DEFAULT_AUTHORIZATION_ENABLED,
        )
        # A secure room serves the projector page and the API from one origin,
        # and the tablets are native apps, so no web page needs cross-origin
        # reads. Wildcard CORS is never the default. ALLOWED_ORIGINS overrides.
        origins_raw = (source.get("ALLOWED_ORIGINS") or "").strip()
        if not origins_raw:
            origins = DEFAULT_ALLOWED_ORIGINS
        elif origins_raw == "*":
            origins = ("*",)
        else:
            origins = tuple(o.strip() for o in origins_raw.split(",") if o.strip())

        return cls(
            upload_dir=Path(source.get("UPLOAD_DIR") or "uploads"),
            state_dir=Path(source.get("STATE_DIR") or "state"),
            static_dir=Path(source.get("STATIC_DIR") or "static"),
            max_file_size=_limit("MAX_FILE_SIZE", DEFAULT_MAX_FILE_SIZE),
            max_dimension=_limit("MAX_DIMENSION", DEFAULT_MAX_DIMENSION),
            texture_size=_limit("TEXTURE_SIZE", DEFAULT_TEXTURE_SIZE),
            rate_limit_seconds=_float("RATE_LIMIT_SECONDS", DEFAULT_RATE_LIMIT_SECONDS),
            max_stored_planets=_limit("MAX_STORED_PLANETS", DEFAULT_MAX_STORED_PLANETS),
            gallery_size=_limit("GALLERY_SIZE", DEFAULT_GALLERY_SIZE),
            galaxy_name=(source.get("GALAXY_NAME") or DEFAULT_GALAXY_NAME).strip()
            or DEFAULT_GALAXY_NAME,
            advertise=_flag("ADVERTISE", default=DEFAULT_ADVERTISE),
            advertise_scheme=_choice(
                "ADVERTISE_SCHEME",
                ADVERTISE_SCHEMES,
                DEFAULT_ADVERTISE_SCHEME,
            ),
            advertise_host=_advertise_host(source.get("ADVERTISE_HOST")),
            authorization_enabled=authorization_enabled,
            trusted_role_proxy_hosts=_csv(
                "TRUSTED_ROLE_PROXY_HOSTS",
                DEFAULT_TRUSTED_ROLE_PROXY_HOSTS,
            ),
            port=_int("PORT", 8000),
            allowed_origins=origins,
            environment=source.get("ENVIRONMENT") or "production",
            cert_dir=Path(source.get("CERT_DIR") or "certs"),
            apps_dir=Path(source.get("APPS_DIR") or "apps"),
            apps_folder_name=(source.get("APPS_FOLDER_NAME") or "").strip(),
            room_address=_address("ROOM_ADDRESS"),
            enroll_signer_socket=(
                Path(source["ENROLL_SIGNER_SOCKET"])
                if (source.get("ENROLL_SIGNER_SOCKET") or "").strip()
                else None
            ),
            insecure_dev=insecure_dev,
        )

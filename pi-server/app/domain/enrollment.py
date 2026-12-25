"""Tablet enrollment rules.

These rules stay free of HTTP, OpenSSL, and the filesystem. Callers pass
already-parsed values; this module decides whether they are allowed.
"""

from __future__ import annotations

import hashlib
import hmac
import re
import secrets
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from enum import StrEnum

KID_TOKEN_TTL = timedelta(minutes=5)
MANAGER_TOKEN_TTL = timedelta(minutes=3)
MAX_ACTIVE_KID_TOKENS = 5
MAX_ACTIVE_MANAGER_TOKENS = 1
MAX_CSR_BYTES = 8 * 1024
MIN_SERIAL_BITS = 128
KID_CERT_DAYS = 730
MANAGER_CERT_DAYS = 365
NOT_BEFORE_SKEW = timedelta(hours=24)
TOKEN_BYTES = 32
ALLOWED_EC_CURVES = frozenset({"secp256r1", "prime256v1", "p-256"})
MIN_RSA_BITS = 2048
TABLET_ID_RE = re.compile(
    r"^tablet-[0-9a-f]{8}-[0-9a-f]{4}-4[0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}$"
)
SERIAL_RE = re.compile(r"^[0-9A-F]{1,}$")


class TabletRole(StrEnum):
    KID = "kid"
    MANAGER = "manager"


class TabletStatus(StrEnum):
    LINKED = "linked"
    REMOVED = "removed"


@dataclass(frozen=True)
class EnrollmentToken:
    token_hash: str
    role: TabletRole
    expires_at: datetime
    burned: bool = False
    reserved_tablet_id: str | None = None


@dataclass(frozen=True)
class TabletRecord:
    tablet_id: str
    role: TabletRole
    display_index: int
    serial: str
    status: TabletStatus
    legacy: bool
    last_seen_at: datetime | None = None
    removed_at: datetime | None = None
    public_key_sha256: str | None = None


@dataclass(frozen=True)
class PublicKeyInfo:
    algorithm: str
    size_bits: int
    curve: str | None = None


def new_enrollment_token() -> str:
    """Return a URL-safe token with at least 256 bits of entropy."""
    return secrets.token_urlsafe(TOKEN_BYTES)


def hash_token(token: str) -> str:
    return hashlib.sha256(token.encode("utf-8")).hexdigest()


def tokens_match(presented: str, stored_hash: str) -> bool:
    return hmac.compare_digest(hash_token(presented), stored_hash)


def normalize_serial(serial: str | None) -> str:
    value = (serial or "").strip()
    if value.lower().startswith("serial="):
        value = value.split("=", 1)[-1]
    value = value.replace(":", "").strip().lstrip("0").upper()
    return value or "0"


def token_ttl(role: TabletRole) -> timedelta:
    if role is TabletRole.MANAGER:
        return MANAGER_TOKEN_TTL
    return KID_TOKEN_TTL


def max_active_tokens(role: TabletRole) -> int:
    if role is TabletRole.MANAGER:
        return MAX_ACTIVE_MANAGER_TOKENS
    return MAX_ACTIVE_KID_TOKENS


def certificate_days(role: TabletRole) -> int:
    if role is TabletRole.MANAGER:
        return MANAGER_CERT_DAYS
    return KID_CERT_DAYS


def new_tablet_id() -> str:
    import uuid

    return f"tablet-{uuid.uuid4()}"


def new_serial_hex() -> str:
    # 128-bit serial, always positive for X.509.
    value = secrets.randbits(MIN_SERIAL_BITS) | (1 << (MIN_SERIAL_BITS - 1))
    return f"{value:032X}"


def ensure_role(value: str) -> TabletRole:
    try:
        return TabletRole(value)
    except ValueError as error:
        raise ValueError("role") from error


def ensure_csr_size(csr_pem: str) -> None:
    encoded = csr_pem.encode("utf-8")
    if not encoded or len(encoded) > MAX_CSR_BYTES:
        raise ValueError("csr_size")


def ensure_public_key(info: PublicKeyInfo) -> None:
    if info.algorithm == "EC":
        if (info.curve or "").lower() not in ALLOWED_EC_CURVES:
            raise ValueError("csr_key")
        return
    if info.algorithm == "RSA":
        if info.size_bits < MIN_RSA_BITS:
            raise ValueError("csr_key")
        return
    raise ValueError("csr_key")


def certificate_window(now: datetime, role: TabletRole) -> tuple[datetime, datetime]:
    if now.tzinfo is None:
        now = now.replace(tzinfo=UTC)
    not_before = now - NOT_BEFORE_SKEW
    not_after = now + timedelta(days=certificate_days(role))
    return not_before, not_after


def active_tokens(tokens: list[EnrollmentToken], now: datetime) -> list[EnrollmentToken]:
    return [token for token in tokens if not token.burned and token.expires_at > now]


def can_mint_token(tokens: list[EnrollmentToken], role: TabletRole, now: datetime) -> bool:
    current = [token for token in active_tokens(tokens, now) if token.role is role]
    return len(current) < max_active_tokens(role)


def linked_managers(tablets: list[TabletRecord]) -> list[TabletRecord]:
    return [
        tablet
        for tablet in tablets
        if tablet.role is TabletRole.MANAGER and tablet.status is TabletStatus.LINKED
    ]


def can_remove_tablet(
    tablets: list[TabletRecord],
    tablet_id: str,
    actor_serial: str | None,
) -> None:
    target = next((tablet for tablet in tablets if tablet.tablet_id == tablet_id), None)
    if target is None:
        raise KeyError(tablet_id)
    if target.status is TabletStatus.REMOVED:
        return
    if actor_serial and normalize_serial(target.serial) == normalize_serial(actor_serial):
        raise PermissionError("self")
    if target.role is TabletRole.MANAGER and len(linked_managers(tablets)) <= 1:
        raise PermissionError("last_manager")


def next_display_index(tablets: list[TabletRecord], role: TabletRole) -> int:
    indexes = [tablet.display_index for tablet in tablets if tablet.role is role]
    return (max(indexes) if indexes else 0) + 1


def default_display_name(role: TabletRole, index: int, language: str) -> str:
    if language == "fr":
        if role is TabletRole.MANAGER:
            return f"Tablette de gestion {index}"
        return f"Tablette enfant {index}"
    if role is TabletRole.MANAGER:
        return f"Manager tablet {index}"
    return f"Kid tablet {index}"

"""Enrollment, token minting, and tablet revocation."""

from __future__ import annotations

import logging
from datetime import UTC, datetime

from app.domain.certificate_validity import CertificateValidity
from app.domain.enrollment import (
    EnrollmentToken,
    TabletRecord,
    TabletRole,
    TabletStatus,
    can_mint_token,
    can_remove_tablet,
    certificate_window,
    default_display_name,
    ensure_csr_size,
    ensure_public_key,
    ensure_role,
    hash_token,
    new_enrollment_token,
    new_serial_hex,
    new_tablet_id,
    next_display_index,
    normalize_serial,
    token_ttl,
    tokens_match,
)
from app.domain.enrollment_errors import (
    EnrollmentCertificatesUnavailableError,
    EnrollmentRateLimitedError,
    EnrollmentSignerUnavailableError,
    EnrollmentValidationError,
    LastManagerError,
    ManagerAlreadyLinkedError,
    RoomCertificateExpiredError,
    SetupLockedError,
    TabletNotFoundError,
    TokenExpiredError,
    TokenUnknownError,
    TokenUsedError,
)
from app.domain.tablet_identity import TABLET_ID_RE
from app.ports import (
    CertificateInspector,
    CertificateSigner,
    CertificateSignerUnavailable,
    EnrollmentStore,
)

logger = logging.getLogger(__name__)

SETUP_UNLOCK_SECONDS = 15 * 60


def _now() -> datetime:
    return datetime.now(UTC)


class EnrollmentUseCases:
    def __init__(
        self,
        store: EnrollmentStore,
        signer: CertificateSigner,
        clock=_now,
        certificates: CertificateInspector | None = None,
    ):
        self._store = store
        self._signer = signer
        self._clock = clock
        self._certificates = certificates

    def mint_token(
        self,
        role_value: str,
        *,
        reserved_tablet_id: str | None = None,
        cancel_existing_for_role: bool = False,
    ) -> dict:
        role = self._role(role_value)
        fingerprint = self._ready_fingerprint()
        now = self._clock()
        with self._store.locked():
            tokens = self._store.load_tokens()
            if cancel_existing_for_role:
                tokens = [
                    token
                    if token.role is not role or token.burned
                    else EnrollmentToken(
                        token_hash=token.token_hash,
                        role=token.role,
                        expires_at=token.expires_at,
                        burned=True,
                        reserved_tablet_id=token.reserved_tablet_id,
                    )
                    for token in tokens
                ]
            if not can_mint_token(tokens, role, now):
                raise EnrollmentRateLimitedError()
            raw = new_enrollment_token()
            record = EnrollmentToken(
                token_hash=hash_token(raw),
                role=role,
                expires_at=now + token_ttl(role),
                reserved_tablet_id=reserved_tablet_id,
            )
            tokens.append(record)
            self._store.save_tokens(tokens)
        return {
            "token": raw,
            "role": role.value,
            "expires_at": record.expires_at.isoformat(),
            "ttl_seconds": int(token_ttl(role).total_seconds()),
            "ca_fingerprint": fingerprint,
        }

    def enroll(self, token: str, csr_pem: str) -> dict:
        if not token or not csr_pem:
            raise EnrollmentValidationError()
        try:
            ensure_csr_size(csr_pem)
        except ValueError as error:
            raise EnrollmentValidationError() from error

        self._ensure_room_certificates()
        self._ensure_signer()
        now = self._clock()
        with self._store.locked():
            tokens = self._store.load_tokens()
            matched: EnrollmentToken | None = None
            updated: list[EnrollmentToken] = []
            for stored in tokens:
                if tokens_match(token, stored.token_hash):
                    matched = stored
                    # Burn before any signing work. A later CSR or network failure
                    # must not make the same code usable by another tablet.
                    updated.append(
                        EnrollmentToken(
                            token_hash=stored.token_hash,
                            role=stored.role,
                            expires_at=stored.expires_at,
                            burned=True,
                            reserved_tablet_id=stored.reserved_tablet_id,
                        )
                    )
                else:
                    updated.append(stored)
            if matched is None:
                raise TokenUnknownError()
            if matched.burned:
                self._store.save_tokens(updated)
                raise TokenUsedError()
            if matched.expires_at <= now:
                self._store.save_tokens(updated)
                raise TokenExpiredError()
            self._store.save_tokens(updated)

        try:
            key_info = self._signer.inspect_csr(csr_pem)
            ensure_public_key(key_info)
        except ValueError as error:
            raise EnrollmentValidationError() from error
        except CertificateSignerUnavailable as error:
            raise EnrollmentCertificatesUnavailableError() from error

        reserved_id = matched.reserved_tablet_id
        tablet_id = (
            reserved_id if reserved_id and TABLET_ID_RE.fullmatch(reserved_id) else new_tablet_id()
        )
        serial = normalize_serial(new_serial_hex())
        not_before, not_after = certificate_window(now, matched.role)
        try:
            certificate = self._signer.sign_tablet(
                csr_pem,
                role=matched.role,
                common_name=tablet_id,
                serial_hex=serial,
                not_before=not_before.strftime("%Y%m%d%H%M%SZ"),
                not_after=not_after.strftime("%Y%m%d%H%M%SZ"),
            )
        except CertificateSignerUnavailable as error:
            raise EnrollmentCertificatesUnavailableError() from error
        with self._store.locked():
            tablets = self._store.load_tablets()
            existing = next(
                (
                    item
                    for item in tablets
                    if item.tablet_id == reserved_id or item.tablet_id == tablet_id
                ),
                None,
            )
            if existing is None:
                index = next_display_index(tablets, matched.role)
                tablets.append(
                    TabletRecord(
                        tablet_id=tablet_id,
                        role=matched.role,
                        display_index=index,
                        serial=serial,
                        status=TabletStatus.LINKED,
                        legacy=False,
                        last_seen_at=now,
                    )
                )
            else:
                if existing.serial:
                    self._store.revoke_serial(existing.serial)
                replaced = []
                for item in tablets:
                    if item.tablet_id != existing.tablet_id:
                        replaced.append(item)
                        continue
                    replaced.append(
                        TabletRecord(
                            tablet_id=tablet_id,
                            role=item.role,
                            display_index=item.display_index,
                            serial=serial,
                            status=TabletStatus.LINKED,
                            legacy=False,
                            last_seen_at=now,
                            removed_at=None,
                        )
                    )
                tablets = replaced
            self._store.save_tablets(tablets)
            record = next(item for item in tablets if item.tablet_id == tablet_id)
        if existing is not None:
            self._refresh_cancel_list(existing)
        return {
            "tablet_id": record.tablet_id,
            "role": record.role.value,
            "display_index": record.display_index,
            "certificate": certificate,
            "ca_certificate": self._room_ca_pem(),
            "enrollment_ca_certificate": self._enrollment_ca_pem(),
            "serial": serial,
        }

    def list_tablets(self, language: str = "en") -> dict:
        tablets = []
        for item in self._store.load_tablets():
            tablets.append(
                {
                    "tablet_id": item.tablet_id,
                    "role": item.role.value,
                    "name": default_display_name(item.role, item.display_index, language),
                    "status": item.status.value,
                    "serial": item.serial,
                    "legacy": item.legacy,
                    "in_use": item.is_in_use,
                    "last_seen_at": item.last_seen_at.isoformat() if item.last_seen_at else None,
                    "removed_at": item.removed_at.isoformat() if item.removed_at else None,
                    "display_index": item.display_index,
                }
            )
        return {"tablets": tablets}

    def remove_tablet(self, tablet_id: str, actor_serial: str | None) -> dict:
        with self._store.locked():
            removed = self._remove_tablet_locked(tablet_id, actor_serial)
        self._refresh_cancel_list(removed)
        return {"tablet_id": tablet_id, "status": TabletStatus.REMOVED.value}

    def forget_removed_tablets(self) -> dict:
        """Clear the removed tablets from the list. Their cards stay refused."""
        with self._store.locked():
            tablets = self._store.load_tablets()
            kept = [item for item in tablets if item.status is not TabletStatus.REMOVED]
            self._store.save_tablets(kept)
        return {"forgotten": len(tablets) - len(kept)}

    def _refresh_cancel_list(self, tablet: TabletRecord) -> None:
        """Second revocation layer. The first, the denylist, is already on disk.

        The API refuses the card from that moment, so a signer that is down or
        slow must not turn a finished removal into an error on the manager tablet.
        """
        if not tablet.serial:
            return
        try:
            self._signer.revoke_serial(tablet.serial, legacy=tablet.legacy)
        except CertificateSignerUnavailable as error:
            logger.warning(
                "%s is refused by the server, but the gateway cancel list was not updated: %s",
                tablet.tablet_id,
                error,
            )

    def _remove_tablet_locked(self, tablet_id: str, actor_serial: str | None) -> TabletRecord:
        tablets = self._store.load_tablets()
        try:
            can_remove_tablet(tablets, tablet_id, actor_serial)
        except KeyError as error:
            raise TabletNotFoundError() from error
        except PermissionError as error:
            if str(error) == "last_manager":
                raise LastManagerError() from error
            raise EnrollmentValidationError() from error
        now = self._clock()
        updated: list[TabletRecord] = []
        removed: TabletRecord | None = None
        for item in tablets:
            if item.tablet_id != tablet_id:
                updated.append(item)
                continue
            removed = TabletRecord(
                tablet_id=item.tablet_id,
                role=item.role,
                display_index=item.display_index,
                serial=item.serial,
                status=TabletStatus.REMOVED,
                legacy=item.legacy,
                last_seen_at=item.last_seen_at,
                removed_at=now,
            )
            updated.append(removed)
        if removed is None:
            raise TabletNotFoundError()
        if removed.serial:
            self._store.revoke_serial(removed.serial)
        self._store.save_tablets(updated)
        return removed

    def prepare_relink(self, tablet_id: str) -> dict:
        with self._store.locked():
            tablets = self._store.load_tablets()
            target = next((item for item in tablets if item.tablet_id == tablet_id), None)
            if target is None:
                raise TabletNotFoundError()
            role = target.role.value
        return self.mint_token(
            role,
            reserved_tablet_id=tablet_id,
            cancel_existing_for_role=True,
        )

    def unlock_setup(self) -> None:
        until = self._clock().timestamp() + SETUP_UNLOCK_SECONDS
        self._store.unlock_setup(until)

    def setup_is_unlocked(self) -> bool:
        if self._store.setup_unlocked_until() <= self._clock().timestamp():
            return False
        return self._store.setup_secret_matches()

    def mint_setup_token(self, role_value: str) -> dict:
        if not self.setup_is_unlocked():
            raise SetupLockedError()
        role = self._role(role_value)
        if role is TabletRole.MANAGER and self.manager_already_linked():
            raise ManagerAlreadyLinkedError()
        return self.mint_token(role.value, cancel_existing_for_role=True)

    def manager_already_linked(self) -> bool:
        return self._is_linked(TabletRole.MANAGER)

    def kid_already_linked(self) -> bool:
        return self._is_linked(TabletRole.KID)

    def _is_linked(self, role: TabletRole) -> bool:
        return any(
            tablet.role is role and tablet.is_in_use for tablet in self._store.load_tablets()
        )

    def linked_tablet_count(self) -> int:
        return sum(tablet.status is TabletStatus.LINKED for tablet in self._store.load_tablets())

    def is_revoked(self, serial: str | None) -> bool:
        if not serial:
            return False
        return normalize_serial(serial) in self._store.revoked_serials()

    def mark_seen(self, serial: str | None) -> None:
        if not serial:
            return
        now = self._clock()
        with self._store.locked():
            tablets = self._store.load_tablets()
            changed = False
            updated: list[TabletRecord] = []
            for item in tablets:
                same_serial = normalize_serial(item.serial) == normalize_serial(serial)
                if same_serial and item.status is TabletStatus.LINKED:
                    updated.append(
                        TabletRecord(
                            tablet_id=item.tablet_id,
                            role=item.role,
                            display_index=item.display_index,
                            serial=item.serial,
                            status=item.status,
                            legacy=item.legacy,
                            last_seen_at=now,
                            removed_at=item.removed_at,
                        )
                    )
                    changed = True
                else:
                    updated.append(item)
            if changed:
                self._store.save_tablets(updated)

    def import_legacy_tablet(
        self,
        *,
        name: str,
        role_value: str,
        serial: str,
    ) -> None:
        role = self._role(role_value)
        serial = normalize_serial(serial)
        with self._store.locked():
            tablets = self._store.load_tablets()
            if any(normalize_serial(item.serial) == serial for item in tablets):
                return
            if serial in self._store.revoked_serials():
                return
            index = next_display_index(tablets, role)
            tablets.append(
                TabletRecord(
                    tablet_id=new_tablet_id(),
                    role=role,
                    display_index=index,
                    serial=serial,
                    status=TabletStatus.LINKED,
                    legacy=True,
                )
            )
            self._store.save_tablets(tablets)

    def cancel_tokens(self, role_value: str | None = None) -> dict:
        role = self._role(role_value) if role_value else None
        with self._store.locked():
            tokens = []
            cancelled = 0
            for token in self._store.load_tokens():
                if token.burned or (role is not None and token.role is not role):
                    tokens.append(token)
                    continue
                tokens.append(
                    EnrollmentToken(
                        token_hash=token.token_hash,
                        role=token.role,
                        expires_at=token.expires_at,
                        burned=True,
                        reserved_tablet_id=token.reserved_tablet_id,
                    )
                )
                cancelled += 1
            self._store.save_tokens(tokens)
        return {"cancelled": cancelled}

    def _role(self, value: str) -> TabletRole:
        try:
            return ensure_role(value)
        except ValueError as error:
            raise EnrollmentValidationError() from error

    def ensure_certificates_ready(self) -> str:
        return self._ready_fingerprint()

    def room_ca_pem(self) -> str:
        return self._room_ca_pem()

    def enrollment_ca_pem(self) -> str:
        return self._enrollment_ca_pem()

    def _ensure_room_certificates(self) -> None:
        if self._certificates is None:
            return
        status = self._certificates.room_certificate_status()
        if status in {CertificateValidity.EXPIRED, CertificateValidity.NOT_YET_VALID}:
            raise RoomCertificateExpiredError()
        if status is not CertificateValidity.VALID:
            raise EnrollmentCertificatesUnavailableError()

    def _ensure_signer(self) -> None:
        try:
            self._signer.ensure_ready()
        except CertificateSignerUnavailable as error:
            logger.warning("The enrollment signer is not ready: %s", error)
            raise EnrollmentSignerUnavailableError() from error

    def _ready_fingerprint(self) -> str:
        self._ensure_room_certificates()
        self._ensure_signer()
        try:
            return self._signer.ca_fingerprint_sha256()
        except CertificateSignerUnavailable as error:
            raise EnrollmentCertificatesUnavailableError() from error
        except OSError as error:
            raise EnrollmentCertificatesUnavailableError() from error

    def _room_ca_pem(self) -> str:
        try:
            return self._signer.room_ca_pem()
        except (CertificateSignerUnavailable, OSError) as error:
            raise EnrollmentCertificatesUnavailableError() from error

    def _enrollment_ca_pem(self) -> str:
        try:
            return self._signer.enrollment_ca_pem()
        except (CertificateSignerUnavailable, OSError) as error:
            raise EnrollmentCertificatesUnavailableError() from error

"""JSON persistence for enrollment tokens, tablets, and revoked serials."""

from __future__ import annotations

import hashlib
import hmac
import json
import os
import secrets
import tempfile
import threading
from contextlib import contextmanager
from datetime import datetime
from pathlib import Path

from app.domain.enrollment import (
    EnrollmentToken,
    TabletRecord,
    TabletRole,
    TabletStatus,
    normalize_serial,
)
from app.infrastructure.os_compat import lock_exclusive, restrict_owner_only, unlock_exclusive
from app.ports import EnrollmentStore


def _parse_time(value: str | None) -> datetime | None:
    if not value:
        return None
    return datetime.fromisoformat(value)


class JsonEnrollmentStore(EnrollmentStore):
    def __init__(self, state_dir: Path):
        self._dir = Path(state_dir)
        self._path = self._dir / "enrollment.json"
        self._lock_path = self._dir / "enrollment.lock"
        self._dir.mkdir(parents=True, exist_ok=True)
        self._thread_lock = threading.RLock()
        self._lock_depth = 0
        self._lock_file = None

    @contextmanager
    def locked(self):
        self._dir.mkdir(parents=True, exist_ok=True)
        with self._thread_lock:
            if self._lock_depth == 0:
                self._lock_file = open(self._lock_path, "a+b")  # noqa: SIM115
                lock_exclusive(self._lock_file)
            self._lock_depth += 1
            try:
                yield
            finally:
                self._lock_depth -= 1
                if self._lock_depth == 0 and self._lock_file is not None:
                    unlock_exclusive(self._lock_file)
                    self._lock_file.close()
                    self._lock_file = None

    def load_tokens(self) -> list[EnrollmentToken]:
        payload = self._read()
        tokens = []
        for item in payload.get("tokens", []):
            tokens.append(
                EnrollmentToken(
                    token_hash=item["token_hash"],
                    role=TabletRole(item["role"]),
                    expires_at=datetime.fromisoformat(item["expires_at"]),
                    burned=bool(item.get("burned")),
                    reserved_tablet_id=item.get("reserved_tablet_id"),
                )
            )
        return tokens

    def save_tokens(self, tokens: list[EnrollmentToken]) -> None:
        with self.locked():
            self._save_tokens_unlocked(tokens)

    def _save_tokens_unlocked(self, tokens: list[EnrollmentToken]) -> None:
        payload = self._read()
        payload["tokens"] = [
            {
                "token_hash": token.token_hash,
                "role": token.role.value,
                "expires_at": token.expires_at.isoformat(),
                "burned": token.burned,
                "reserved_tablet_id": token.reserved_tablet_id,
            }
            for token in tokens
        ]
        self._write(payload)

    def load_tablets(self) -> list[TabletRecord]:
        payload = self._read()
        tablets = []
        for item in payload.get("tablets", []):
            tablets.append(
                TabletRecord(
                    tablet_id=item["tablet_id"],
                    role=TabletRole(item["role"]),
                    display_index=int(item["display_index"]),
                    serial=normalize_serial(item.get("serial") or ""),
                    status=TabletStatus(item["status"]),
                    legacy=bool(item.get("legacy")),
                    last_seen_at=_parse_time(item.get("last_seen_at")),
                    removed_at=_parse_time(item.get("removed_at")),
                    public_key_sha256=item.get("public_key_sha256"),
                    device_name=item.get("device_name"),
                )
            )
        return tablets

    def save_tablets(self, tablets: list[TabletRecord]) -> None:
        with self.locked():
            self._save_tablets_unlocked(tablets)

    def _save_tablets_unlocked(self, tablets: list[TabletRecord]) -> None:
        payload = self._read()
        payload["tablets"] = [
            {
                "tablet_id": tablet.tablet_id,
                "role": tablet.role.value,
                "display_index": tablet.display_index,
                "serial": normalize_serial(tablet.serial),
                "status": tablet.status.value,
                "legacy": tablet.legacy,
                "last_seen_at": tablet.last_seen_at.isoformat() if tablet.last_seen_at else None,
                "removed_at": tablet.removed_at.isoformat() if tablet.removed_at else None,
                "public_key_sha256": tablet.public_key_sha256,
                "device_name": tablet.device_name,
            }
            for tablet in tablets
        ]
        self._write(payload)

    def revoked_serials(self) -> frozenset[str]:
        payload = self._read()
        return frozenset(normalize_serial(serial) for serial in payload.get("revoked_serials", []))

    def revoke_serial(self, serial: str) -> None:
        with self.locked():
            self._revoke_serial_unlocked(serial)

    def _revoke_serial_unlocked(self, serial: str) -> None:
        payload = self._read()
        serials = {normalize_serial(value) for value in payload.get("revoked_serials", [])}
        serials.add(normalize_serial(serial))
        payload["revoked_serials"] = sorted(serials)
        self._write(payload)

    def setup_unlocked_until(self) -> float:
        return float(self._read().get("setup_unlocked_until") or 0)

    def unlock_setup(self, until_timestamp: float) -> None:
        with self.locked():
            self._unlock_setup_unlocked(until_timestamp)

    def _unlock_setup_unlocked(self, until_timestamp: float) -> None:
        payload = self._read()
        payload["setup_unlocked_until"] = until_timestamp
        payload["setup_code_failures"] = 0
        secret_path = self._path.parent / "setup-admin.secret"
        if not secret_path.is_file():
            secret_path.write_text(secrets.token_hex(32) + "\n", encoding="utf-8")
            restrict_owner_only(secret_path)
        secret = secret_path.read_text(encoding="utf-8").strip()
        payload["setup_unlock_hash"] = hashlib.sha256(secret.encode("utf-8")).hexdigest()
        self._write(payload)

    def setup_secret_matches(self) -> bool:
        secret_path = self._path.parent / "setup-admin.secret"
        stored = (self._read().get("setup_unlock_hash") or "").strip()
        if not secret_path.is_file() or not stored:
            return False
        secret = secret_path.read_text(encoding="utf-8").strip()
        digest = hashlib.sha256(secret.encode("utf-8")).hexdigest()
        return hmac.compare_digest(digest, stored)

    def setup_code(self) -> str:
        secret_path = self._path.parent / "setup-admin.secret"
        if not secret_path.is_file():
            return ""
        secret = secret_path.read_text(encoding="utf-8").strip()
        return hashlib.sha256(secret.encode("utf-8")).hexdigest()[:8].upper()

    def setup_code_matches(self, presented: str) -> bool:
        expected = self.setup_code()
        if not expected or not presented:
            return False
        return hmac.compare_digest(presented.strip().upper(), expected)

    def record_setup_failure(self, limit: int = 5) -> bool:
        with self.locked():
            payload = self._read()
            failures = int(payload.get("setup_code_failures") or 0) + 1
            payload["setup_code_failures"] = failures
            locked_out = failures >= limit
            if locked_out:
                payload["setup_unlocked_until"] = 0
            self._write(payload)
            return locked_out

    def reset_setup_failures(self) -> None:
        with self.locked():
            payload = self._read()
            payload["setup_code_failures"] = 0
            self._write(payload)

    def _read(self) -> dict:
        if not self._path.exists():
            return {
                "tokens": [],
                "tablets": [],
                "revoked_serials": [],
                "setup_unlocked_until": 0,
            }
        return json.loads(self._path.read_text(encoding="utf-8"))

    def _write(self, payload: dict) -> None:
        self._dir.mkdir(parents=True, exist_ok=True)
        fd, tmp_name = tempfile.mkstemp(prefix="enrollment.", suffix=".tmp", dir=self._dir)
        try:
            with os.fdopen(fd, "w", encoding="utf-8") as handle:
                handle.write(json.dumps(payload, indent=2))
                handle.flush()
                os.fsync(handle.fileno())
            os.replace(tmp_name, self._path)
            restrict_owner_only(self._path)
        except Exception:
            if os.path.exists(tmp_name):
                os.unlink(tmp_name)
            raise

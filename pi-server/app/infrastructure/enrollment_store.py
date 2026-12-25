"""JSON persistence for enrollment tokens, tablets, and revoked serials."""

from __future__ import annotations

import json
from datetime import datetime
from pathlib import Path

from app.domain.enrollment import EnrollmentToken, TabletRecord, TabletRole, TabletStatus
from app.ports import EnrollmentStore


def _parse_time(value: str | None) -> datetime | None:
    if not value:
        return None
    return datetime.fromisoformat(value)


class JsonEnrollmentStore(EnrollmentStore):
    def __init__(self, state_dir: Path):
        self._path = Path(state_dir) / "enrollment.json"
        self._path.parent.mkdir(parents=True, exist_ok=True)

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
                    serial=item.get("serial") or "",
                    status=TabletStatus(item["status"]),
                    legacy=bool(item.get("legacy")),
                    last_seen_at=_parse_time(item.get("last_seen_at")),
                    removed_at=_parse_time(item.get("removed_at")),
                    public_key_sha256=item.get("public_key_sha256"),
                )
            )
        return tablets

    def save_tablets(self, tablets: list[TabletRecord]) -> None:
        payload = self._read()
        payload["tablets"] = [
            {
                "tablet_id": tablet.tablet_id,
                "role": tablet.role.value,
                "display_index": tablet.display_index,
                "serial": tablet.serial,
                "status": tablet.status.value,
                "legacy": tablet.legacy,
                "last_seen_at": tablet.last_seen_at.isoformat() if tablet.last_seen_at else None,
                "removed_at": tablet.removed_at.isoformat() if tablet.removed_at else None,
                "public_key_sha256": tablet.public_key_sha256,
            }
            for tablet in tablets
        ]
        self._write(payload)

    def revoked_serials(self) -> frozenset[str]:
        payload = self._read()
        return frozenset(serial.upper() for serial in payload.get("revoked_serials", []))

    def revoke_serial(self, serial: str) -> None:
        payload = self._read()
        serials = {value.upper() for value in payload.get("revoked_serials", [])}
        serials.add(serial.upper())
        payload["revoked_serials"] = sorted(serials)
        self._write(payload)

    def setup_unlocked_until(self) -> float:
        return float(self._read().get("setup_unlocked_until") or 0)

    def unlock_setup(self, until_timestamp: float) -> None:
        payload = self._read()
        payload["setup_unlocked_until"] = until_timestamp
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
        tmp = self._path.with_suffix(".tmp")
        tmp.write_text(json.dumps(payload, indent=2), encoding="utf-8")
        tmp.replace(self._path)
        self._path.chmod(0o600)

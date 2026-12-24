"""In-memory room presence and recent-error log."""

from __future__ import annotations

from collections import deque

from app.domain.room_health import (
    CLIENT_FRESH_SECONDS,
    MAX_RECENT_ERRORS,
    RoomClientSighting,
    RoomErrorRecord,
    RoomHealthSnapshot,
)
from app.ports import RoomHealthRecorder


class InMemoryRoomHealth(RoomHealthRecorder):
    def __init__(self, fresh_seconds: float = CLIENT_FRESH_SECONDS):
        self._fresh_seconds = fresh_seconds
        self._clients: dict[tuple[str, str], RoomClientSighting] = {}
        self._errors: deque[RoomErrorRecord] = deque(maxlen=MAX_RECENT_ERRORS)

    def note_client(self, role: str, client_key: str, seen_at: float) -> None:
        if role not in {"kid", "manager", "projector"}:
            return
        key = (role, client_key)
        self._clients[key] = RoomClientSighting(
            role=role,
            client_key=client_key,
            last_seen_epoch=seen_at,
        )

    def note_error(self, status_code: int, path: str, recorded_at: float) -> None:
        if status_code < 400:
            return
        safe_path = path.split("?", 1)[0][:120]
        self._errors.appendleft(
            RoomErrorRecord(
                status_code=status_code,
                path=safe_path,
                recorded_at_epoch=recorded_at,
            )
        )

    def snapshot(self, *, wall_listeners: int, now: float) -> RoomHealthSnapshot:
        cutoff = now - self._fresh_seconds
        fresh = [client for client in self._clients.values() if client.last_seen_epoch >= cutoff]
        kid_tablets = len({client.client_key for client in fresh if client.role == "kid"})
        manager_tablets = len({client.client_key for client in fresh if client.role == "manager"})
        projector_recent = any(client.role == "projector" for client in fresh)
        wall_connected = wall_listeners > 0 or projector_recent
        return RoomHealthSnapshot(
            wall_connected=wall_connected,
            wall_listeners=wall_listeners,
            kid_tablets=kid_tablets,
            manager_tablets=manager_tablets,
            recent_errors=tuple(self._errors),
        )

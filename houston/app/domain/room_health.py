"""Room-health snapshot shown to the manager tablet.

The snapshot is a plain value: whether the wall is listening, which tablets
have spoken recently, and the latest operator-facing errors. Collection of
those facts lives behind a port so the domain stays framework-free.
"""

from __future__ import annotations

from dataclasses import dataclass

CLIENT_FRESH_SECONDS = 120.0
MAX_RECENT_ERRORS = 12


@dataclass(frozen=True)
class RoomClientSighting:
    role: str
    client_key: str
    last_seen_epoch: float


@dataclass(frozen=True)
class RoomErrorRecord:
    status_code: int
    path: str
    recorded_at_epoch: float


@dataclass(frozen=True)
class RoomHealthSnapshot:
    wall_connected: bool
    wall_listeners: int
    kid_tablets: int
    manager_tablets: int
    recent_errors: tuple[RoomErrorRecord, ...]

    def to_payload(self) -> dict:
        return {
            "server_reachable": True,
            "wall_connected": self.wall_connected,
            "wall_listeners": self.wall_listeners,
            "kid_tablets": self.kid_tablets,
            "manager_tablets": self.manager_tablets,
            "recent_errors": [
                {
                    "status_code": error.status_code,
                    "path": error.path,
                    "recorded_at": error.recorded_at_epoch,
                }
                for error in self.recent_errors
            ],
        }

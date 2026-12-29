"""Keep the Wi-Fi of the room next to the other room state."""

import json
from pathlib import Path

from app.domain.errors import ValidationError
from app.domain.room_wifi import RoomWifi
from app.infrastructure.private_json import write_private_json
from app.ports import WifiStore

FILE_NAME = "room-wifi.json"


class JsonWifiStore(WifiStore):
    def __init__(self, state_dir: Path):
        self._path = Path(state_dir) / FILE_NAME

    def load(self) -> RoomWifi | None:
        try:
            raw = json.loads(self._path.read_text(encoding="utf-8"))
            return RoomWifi(name=str(raw["name"]), password=str(raw["password"]))
        except (OSError, ValueError, TypeError, KeyError, ValidationError):
            return None  # An adult types it again. Nothing else depends on it.

    def save(self, wifi: RoomWifi | None) -> None:
        if wifi is None:
            self._path.unlink(missing_ok=True)
            return
        write_private_json(self._path, {"name": wifi.name, "password": wifi.password})

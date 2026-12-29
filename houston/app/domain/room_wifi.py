"""The Wi-Fi of the room, as the code that a phone scans to join it."""

from __future__ import annotations

import re
from dataclasses import dataclass

from app.domain.errors import ValidationError

MAX_NAME_BYTES = 32
SHORTEST_PASSWORD = 8
LONGEST_PASSWORD = 63
RAW_KEY = re.compile(r"[0-9A-Fa-f]{64}")


@dataclass(frozen=True)
class RoomWifi:
    name: str
    password: str

    def __post_init__(self) -> None:
        name = self.name.strip()
        if not name or not name.isprintable() or len(name.encode("utf-8")) > MAX_NAME_BYTES:
            raise ValidationError(message_key="wifi_name")
        if not _is_possible(self.password):
            raise ValidationError(message_key="wifi_password")
        object.__setattr__(self, "name", name)

    def code(self) -> str:
        if not self.password:
            return f"WIFI:T:nopass;S:{_escape(self.name)};;"
        return f"WIFI:T:WPA;S:{_escape(self.name)};P:{_escape(self.password)};;"


def _is_possible(password: str) -> bool:
    if not password or RAW_KEY.fullmatch(password):
        return True
    plain_signs = password.isascii() and password.isprintable()
    return plain_signs and SHORTEST_PASSWORD <= len(password) <= LONGEST_PASSWORD


def _escape(text: str) -> str:
    return re.sub(r'([\\;,":])', r"\\\1", text)

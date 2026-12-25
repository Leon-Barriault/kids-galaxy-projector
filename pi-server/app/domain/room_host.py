"""Choose the tablet-facing room host for QR payloads."""

from __future__ import annotations

import socket

LOOPBACK_HOSTS = frozenset({"127.0.0.1", "localhost", "::1", "0.0.0.0", "[::1]"})  # noqa: S104
DEFAULT_ROOM_HOST = "kids-galaxy.local"


def is_loopback_host(host: str | None) -> bool:
    value = (host or "").strip().lower().rstrip(".")
    if not value:
        return True
    if value in LOOPBACK_HOSTS:
        return True
    return value.startswith("127.")


def detect_lan_ip() -> str | None:
    try:
        with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as probe:
            probe.connect(("1.1.1.1", 80))
            address = probe.getsockname()[0]
    except OSError:
        return None
    if is_loopback_host(address):
        return None
    return address


def tablet_facing_host(advertise_host: str | None) -> str:
    host = (advertise_host or "").strip().lower().rstrip(".")
    if host and not is_loopback_host(host):
        return host
    detected = detect_lan_ip()
    if detected:
        return detected
    return DEFAULT_ROOM_HOST

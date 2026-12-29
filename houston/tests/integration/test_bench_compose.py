"""The local Docker bench stays on loopback unless LAN publishing is opted in."""

from __future__ import annotations

import re
from pathlib import Path

from fastapi.testclient import TestClient

from app.config import Settings
from app.factory import create_app

ROOT = Path(__file__).resolve().parents[3]
COMPOSE = ROOT / "docker-compose.yml"
SECURE_COMPOSE = ROOT / "docker-compose.secure.yml"


def _houston_block(compose_text: str) -> str:
    start = compose_text.index("  houston:")
    rest = compose_text[start:]
    next_service = rest.find("\n  projector-mock:")
    return rest if next_service < 0 else rest[:next_service]


def test_bench_compose_defaults_to_loopback_and_allows_lan_opt_in():
    """The emulator reaches host loopback through 10.0.2.2.

    A real tablet on Wi-Fi needs ``HOUSTON_BIND=0.0.0.0``. The default stays
    loopback so the unauthenticated bench is not published on the LAN.
    """
    block = _houston_block(COMPOSE.read_text(encoding="utf-8"))
    assert "8000:8000" in block
    assert "HOUSTON_BIND:-127.0.0.1" in block
    assert "HOUSTON_BIND:-0.0.0.0" not in block


def test_secure_compose_keeps_fastapi_on_loopback():
    """A field room still keeps the unauthenticated API off the LAN."""
    text = SECURE_COMPOSE.read_text(encoding="utf-8")
    assert "--host" in text
    assert "127.0.0.1" in text
    assert "0.0.0.0:8000" not in text
    assert "HOUSTON_BIND" not in text


def test_every_docker_room_reads_the_app_files_and_never_writes_them():
    for compose in (COMPOSE, SECURE_COMPOSE):
        text = compose.read_text(encoding="utf-8")
        assert "- ./houston/apps:/app/apps:ro" in text
        assert re.search(r"APPS_DIR[:=] ?/app/apps", text)
        assert "ROOM_ADDRESS" in text
    # The published image is the same for every room, so no app may be inside.
    assert "apps/" in (ROOT / "houston" / ".dockerignore").read_text(encoding="utf-8").split()


def test_insecure_dev_bench_answers_the_manager_probe(tmp_path):
    """The tablet probe is GET /api/galaxy; room health is a separate manager call."""
    settings = Settings.from_env(
        {
            "INSECURE_DEV": "1",
            "ENVIRONMENT": "development",
            "AUTHORIZATION_ENABLED": "false",
            "ADVERTISE": "false",
            "CERT_DIR": str(tmp_path / "certs"),
            "STATE_DIR": str(tmp_path / "state"),
            "UPLOAD_DIR": str(tmp_path / "uploads"),
            "STATIC_DIR": str(tmp_path / "static"),
            "RATE_LIMIT_SECONDS": "0",
        }
    )
    client = TestClient(create_app(settings), raise_server_exceptions=False)

    health = client.get("/health")
    identity = client.get("/api/galaxy")
    room = client.get("/api/admin/room-health")

    assert health.status_code == 200
    assert health.json()["status"] == "ok"
    assert identity.status_code == 200
    assert identity.json()["service"] == "kids-galaxy-projector"
    assert room.status_code == 200
    assert room.json()["server_reachable"] is True

from fastapi.testclient import TestClient

from app.api.auth import PROXY_MARKER
from app.config import Settings
from app.factory import create_app


def settings(tmp_path, **overrides):
    values = {
        "upload_dir": tmp_path / "uploads",
        "state_dir": tmp_path / "state",
        "static_dir": tmp_path / "static",
        "rate_limit_seconds": 0.0,
        "authorization_enabled": False,
    }
    values.update(overrides)
    return Settings(**values)


def test_manager_room_health_reports_reachability_and_recent_errors(tmp_path):
    client = TestClient(create_app(settings(tmp_path)))
    client.get("/api/planets")
    client.get("/missing-route")

    body = client.get("/api/admin/room-health").json()

    assert body["server_reachable"] is True
    assert "wall_connected" in body
    assert "kid_tablets" in body
    assert any(error["status_code"] == 404 for error in body["recent_errors"])


def test_room_health_is_manager_only_in_secure_mode(tmp_path):
    client = TestClient(
        create_app(
            settings(
                tmp_path,
                authorization_enabled=True,
                trusted_role_proxy_hosts=("testclient",),
            )
        )
    )
    kid = {
        "X-Kids-Galaxy-Proxy": PROXY_MARKER,
        "X-Kids-Galaxy-Client-Verified": "SUCCESS",
        "X-Kids-Galaxy-Role": "kid",
    }
    manager = {
        "X-Kids-Galaxy-Proxy": PROXY_MARKER,
        "X-Kids-Galaxy-Client-Verified": "SUCCESS",
        "X-Kids-Galaxy-Role": "manager",
    }

    assert client.get("/api/admin/room-health").status_code == 403
    assert client.get("/api/admin/room-health", headers=kid).status_code == 403
    assert client.get("/api/admin/room-health", headers=manager).status_code == 200


def test_the_manager_sees_a_launch_that_crashed(tmp_path, make_png_bytes, monkeypatch):
    """The one kind of error that is always ours was the only one missing."""
    app = create_app(settings(tmp_path))
    client = TestClient(app, raise_server_exceptions=False)
    monkeypatch.setattr(app.state.repository, "prune", lambda keep: 1 / 0)

    launch = client.post(
        "/api/upload", files={"file": ("planet.png", make_png_bytes(), "image/png")}
    )
    assert launch.status_code == 500

    body = client.get("/api/admin/room-health").json()
    assert {"status_code": 500, "path": "/api/upload"}.items() <= body["recent_errors"][0].items()
    assert body["kid_tablets"] == 1

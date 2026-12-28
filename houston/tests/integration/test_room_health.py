import pytest
from fastapi.testclient import TestClient

from app.api.auth import PROXY_MARKER
from app.api.local_page import MANAGER_PAGE_COOKIE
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


def health_seen_by_a_manager(app) -> dict:
    tablet = TestClient(
        app,
        client=("127.0.0.1", 50_001),
        headers={
            "X-Kids-Galaxy-Proxy": PROXY_MARKER,
            "X-Kids-Galaxy-Client-Verified": "SUCCESS",
            "X-Kids-Galaxy-Role": "manager",
        },
    )
    return tablet.get("/api/admin/room-health").json()


@pytest.mark.parametrize(
    "path", ["/health", "/api/planets", "/api/scene", "/api/behavior", "/manager"]
)
def test_only_the_wall_counts_as_the_wall(tmp_path, path):
    """Docker asks /health every ten seconds from this computer.

    That alone made every room say "The wall is connected", wall or no wall. The
    manager page of the same computer reads the gallery too.
    """
    app = create_app(settings(tmp_path, authorization_enabled=True))
    here = TestClient(app, client=("127.0.0.1", 50_000), base_url="http://127.0.0.1:8000")

    here.get(path)
    assert health_seen_by_a_manager(app)["wall_connected"] is False

    here.get("/")
    assert health_seen_by_a_manager(app)["wall_connected"] is True


def test_the_manager_page_is_not_a_manager_tablet(tmp_path):
    """On the bench roles are off, so tablets are told apart by what they ask."""
    app = create_app(settings(tmp_path))
    page = TestClient(app, base_url="http://127.0.0.1:8000", client=("127.0.0.1", 50_000))
    page.cookies.set(MANAGER_PAGE_COOKIE, "anything")
    assert page.get("/api/admin/room-health").json()["manager_tablets"] == 0

    tablet = TestClient(app, base_url="http://10.0.2.2:8000", client=("10.0.2.15", 50_000))
    assert tablet.get("/api/admin/room-health").status_code == 200
    assert page.get("/api/admin/room-health").json()["manager_tablets"] == 1

"""The setup wizard stays on the room computer and keeps its guards."""

from fastapi.testclient import TestClient

from app.config import Settings
from app.factory import create_app

HERE = ("127.0.0.1", 50_000)
OWN_PAGE = {"Sec-Fetch-Site": "same-origin"}
SAVE = {
    "language": "fr",
    "system_name": "Salle Nord",
    "timezone": "America/Toronto",
    "calm_sky": True,
    "network_mode": "room_mtls",
    "step": "network",
    "finished": False,
}


def _app(tmp_path):
    return create_app(
        Settings(
            upload_dir=tmp_path / "uploads",
            state_dir=tmp_path / "state",
            static_dir=tmp_path / "static",
            cert_dir=tmp_path / "certs",
            rate_limit_seconds=0.0,
            environment="development",
            advertise=False,
            authorization_enabled=True,
        )
    )


def browser(app, *, peer=HERE, address="http://127.0.0.1:8000", headers=OWN_PAGE):
    return TestClient(app, base_url=address, client=peer, headers=headers)


def test_wizard_answers_on_this_computer(tmp_path):
    client = browser(_app(tmp_path))
    answer = client.get("/api/setup/wizard")
    assert answer.status_code == 200
    payload = answer.json()
    assert payload["step"] == "language"
    assert payload["network_mode"] == "room_mtls"
    assert "tablet_url" in payload
    assert answer.headers["Cache-Control"] == "no-store"


def test_wizard_is_hidden_from_the_gateway(tmp_path):
    client = browser(_app(tmp_path), headers={"X-Kids-Galaxy-Proxy": "mtls-gateway"})
    assert client.get("/api/setup/wizard").status_code == 404
    blocked = browser(
        _app(tmp_path),
        peer=("192.168.0.40", 50_000),
        address="http://192.168.0.40:8000",
    )
    assert blocked.get("/api/setup/wizard").status_code == 404


def test_wizard_save_requires_the_page_itself(tmp_path):
    app = _app(tmp_path)
    stranger = browser(
        app, headers={"Sec-Fetch-Site": "same-site", "Origin": "http://127.0.0.1:3000"}
    )
    assert stranger.post("/api/setup/wizard", json=SAVE).status_code == 403
    saved = browser(app).post("/api/setup/wizard", json=SAVE)
    assert saved.status_code == 200, saved.text
    assert saved.json()["language"] == "fr"
    assert saved.json()["system_name"] == "Salle Nord"
    assert saved.json()["step"] == "network"


def test_wizard_rejects_an_unknown_timezone(tmp_path):
    client = browser(_app(tmp_path))
    bad = {**SAVE, "timezone": "Mars/Olympus"}
    assert client.post("/api/setup/wizard", json=bad).status_code == 400


def test_home_wifi_choice_does_not_turn_roles_off(tmp_path):
    app = _app(tmp_path)
    client = browser(app)
    chosen = client.post("/api/setup/wizard", json={**SAVE, "network_mode": "home_wifi"})
    assert chosen.status_code == 200
    assert chosen.json()["network_mode"] == "home_wifi"
    assert chosen.json()["certificates_required"] is True
    denied = client.post("/api/admin/tablets/enroll-tokens", json={"role": "kid"})
    assert denied.status_code == 403

"""The first pairing window can open from the loopback setup page."""

from fastapi.testclient import TestClient

from app.config import Settings
from app.factory import create_app
from app.infrastructure.certificate_signer import LocalEnrollmentSigner
from tests.helpers_enrollment import make_csr, write_enrollment_pki

HERE = ("127.0.0.1", 50_000)
OWN_PAGE = {"Sec-Fetch-Site": "same-origin"}


def _app(tmp_path):
    cert_dir = tmp_path / "certs"
    write_enrollment_pki(cert_dir)
    settings = Settings(
        upload_dir=tmp_path / "uploads",
        state_dir=tmp_path / "state",
        static_dir=tmp_path / "static",
        cert_dir=cert_dir,
        rate_limit_seconds=0.0,
        environment="development",
        advertise=False,
        authorization_enabled=True,
        trusted_role_proxy_hosts=("testclient",),
    )
    return create_app(
        settings,
        certificate_signer=LocalEnrollmentSigner(settings.cert_dir, settings.state_dir),
    )


def browser(app, *, peer=HERE, address="http://127.0.0.1:8000", headers=OWN_PAGE):
    return TestClient(app, base_url=address, client=peer, headers=headers)


def test_fresh_room_can_open_pairing_from_the_setup_page(tmp_path):
    client = browser(_app(tmp_path))
    opened = client.post("/api/setup/unlock")
    assert opened.status_code == 200, opened.text
    payload = opened.json()
    assert payload["unlocked"] is True
    assert payload["setup_code"]
    minted = client.post(
        "/api/setup/enroll-tokens",
        json={"role": "manager"},
        headers={**OWN_PAGE, "X-Kids-Galaxy-Setup-Code": payload["setup_code"]},
    )
    assert minted.status_code == 200, minted.text


def test_unlock_stays_on_this_computer(tmp_path):
    app = _app(tmp_path)
    remote = browser(app, peer=("192.168.0.40", 50_000), address="http://192.168.0.40:8000")
    assert remote.post("/api/setup/unlock").status_code == 404
    gateway = browser(app, headers={"X-Kids-Galaxy-Proxy": "mtls-gateway", **OWN_PAGE})
    assert gateway.post("/api/setup/unlock").status_code == 404


def test_unlock_requires_the_page_itself(tmp_path):
    stranger = browser(
        _app(tmp_path),
        headers={"Sec-Fetch-Site": "same-site", "Origin": "http://127.0.0.1:3000"},
    )
    assert stranger.post("/api/setup/unlock").status_code == 403


def test_unlock_from_the_page_stops_after_a_manager_is_linked(tmp_path):
    app = _app(tmp_path)
    client = browser(app)
    opened = client.post("/api/setup/unlock").json()
    minted = client.post(
        "/api/setup/enroll-tokens",
        json={"role": "manager"},
        headers={**OWN_PAGE, "X-Kids-Galaxy-Setup-Code": opened["setup_code"]},
    )
    client.post(
        "/api/enroll",
        json={"token": minted.json()["token"], "csr": make_csr(tmp_path)},
    ).raise_for_status()
    again = client.post("/api/setup/unlock")
    assert again.status_code == 409

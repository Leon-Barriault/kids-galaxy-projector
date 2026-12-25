import subprocess
from pathlib import Path

from fastapi.testclient import TestClient

from app.config import Settings
from app.factory import create_app
from tests.helpers_enrollment import make_csr, write_enrollment_pki


def _secure_settings(tmp_path: Path) -> Settings:
    cert_dir = tmp_path / "certs"
    write_enrollment_pki(cert_dir)
    return Settings(
        upload_dir=tmp_path / "uploads",
        state_dir=tmp_path / "state",
        static_dir=tmp_path / "static",
        cert_dir=cert_dir,
        rate_limit_seconds=0.0,
        environment="development",
        advertise=False,
        authorization_enabled=True,
        allowed_origins=(),
        trusted_role_proxy_hosts=("testclient",),
    )


def _manager_headers(serial: str = "ABC123") -> dict[str, str]:
    return {
        "X-Kids-Galaxy-Proxy": "mtls-gateway",
        "X-Kids-Galaxy-Client-Verified": "SUCCESS",
        "X-Kids-Galaxy-Role": "manager",
        "X-Kids-Galaxy-Client-Id": serial,
    }


def test_enroll_mints_kid_certificate_and_burns_token(tmp_path):
    settings = _secure_settings(tmp_path)
    app = create_app(settings)
    client = TestClient(app)
    minted = client.post(
        "/api/admin/tablets/enroll-tokens",
        json={"role": "kid"},
        headers=_manager_headers(),
    )
    assert minted.status_code == 200, minted.text
    token = minted.json()["token"]
    assert minted.headers["cache-control"] == "no-store"
    csr = make_csr(tmp_path, "/CN=evil/OU=manager")
    enrolled = client.post("/api/enroll", json={"token": token, "csr": csr})
    assert enrolled.status_code == 200, enrolled.text
    body = enrolled.json()
    assert body["role"] == "kid"
    assert "BEGIN CERTIFICATE" in body["certificate"]
    assert "token" not in body
    reused = client.post("/api/enroll", json={"token": token, "csr": csr})
    assert reused.status_code == 409


def test_projector_cannot_mint_tokens(tmp_path):
    settings = _secure_settings(tmp_path)
    client = TestClient(create_app(settings))
    response = client.post("/api/admin/tablets/enroll-tokens", json={"role": "kid"})
    assert response.status_code == 403


def test_setup_page_is_hidden_from_the_gateway(tmp_path):
    settings = _secure_settings(tmp_path)
    client = TestClient(create_app(settings))
    blocked = client.get("/setup", headers={"X-Kids-Galaxy-Proxy": "mtls-gateway"})
    assert blocked.status_code == 404
    local = client.get("/setup")
    assert local.status_code == 200
    assert "Kids Galaxy" in local.text


def test_revoked_serial_is_rejected_immediately(tmp_path):
    settings = _secure_settings(tmp_path)
    app = create_app(settings)
    client = TestClient(app)
    minted = client.post(
        "/api/admin/tablets/enroll-tokens",
        json={"role": "kid"},
        headers=_manager_headers("MGR1"),
    )
    csr = make_csr(tmp_path)
    enrolled = client.post(
        "/api/enroll",
        json={"token": minted.json()["token"], "csr": csr},
    )
    serial = enrolled.json()["serial"]
    tablet_id = enrolled.json()["tablet_id"]
    removed = client.post(
        f"/api/admin/tablets/{tablet_id}/remove",
        headers=_manager_headers("MGR1"),
    )
    assert removed.status_code == 200, removed.text
    denied = client.get(
        "/api/session",
        headers={
            "X-Kids-Galaxy-Proxy": "mtls-gateway",
            "X-Kids-Galaxy-Client-Verified": "SUCCESS",
            "X-Kids-Galaxy-Role": "kid",
            "X-Kids-Galaxy-Client-Id": serial,
        },
    )
    assert denied.status_code == 403


def test_setup_unlock_required_for_first_manager(tmp_path):
    settings = _secure_settings(tmp_path)
    client = TestClient(create_app(settings))
    locked = client.post("/api/setup/enroll-tokens", json={"role": "manager"})
    assert locked.status_code == 409
    client.app.state.enrollment.unlock_setup()
    minted = client.post("/api/setup/enroll-tokens", json={"role": "manager"})
    assert minted.status_code == 200, minted.text
    assert minted.json()["role"] == "manager"


def test_csr_subject_is_ignored(tmp_path):
    settings = _secure_settings(tmp_path)
    client = TestClient(create_app(settings))
    minted = client.post(
        "/api/admin/tablets/enroll-tokens",
        json={"role": "kid"},
        headers=_manager_headers(),
    )
    csr = make_csr(tmp_path, "/CN=pwned/OU=manager")
    enrolled = client.post(
        "/api/enroll",
        json={"token": minted.json()["token"], "csr": csr},
    )
    assert enrolled.status_code == 200
    pem = enrolled.json()["certificate"]
    cert_path = tmp_path / "issued.crt"
    cert_path.write_text(pem, encoding="utf-8")
    subject = subprocess.run(
        ["openssl", "x509", "-in", str(cert_path), "-noout", "-subject"],
        check=True,
        capture_output=True,
        text=True,
    ).stdout
    assert "OU=kid" in subject.replace(" ", "")
    assert "pwned" not in subject
    assert enrolled.json()["tablet_id"] in subject

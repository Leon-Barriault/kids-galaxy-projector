import subprocess
from pathlib import Path

from fastapi.testclient import TestClient

from app.config import Settings
from app.factory import create_app
from app.infrastructure.certificate_signer import LocalEnrollmentSigner
from tests.helpers_enrollment import make_csr, write_enrollment_pki


def _app(settings: Settings):
    return create_app(
        settings,
        certificate_signer=LocalEnrollmentSigner(settings.cert_dir, settings.state_dir),
    )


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
        advertise_host="kids-galaxy.local",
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
    app = _app(settings)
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
    assert reused.status_code == 403


def test_enroll_rejects_an_expired_token(tmp_path):
    from datetime import UTC, datetime, timedelta

    from app.domain.enrollment import EnrollmentToken, TabletRole, hash_token

    settings = _secure_settings(tmp_path)
    app = _app(settings)
    raw = "expired-token-value-123456"
    app.state.enrollment_store.save_tokens(
        [
            EnrollmentToken(
                hash_token(raw),
                TabletRole.KID,
                datetime.now(UTC) - timedelta(minutes=1),
            )
        ]
    )
    client = TestClient(app)
    denied = client.post("/api/enroll", json={"token": raw, "csr": make_csr(tmp_path)})
    assert denied.status_code == 403


def test_projector_cannot_mint_tokens(tmp_path):
    settings = _secure_settings(tmp_path)
    client = TestClient(_app(settings))
    response = client.post("/api/admin/tablets/enroll-tokens", json={"role": "kid"})
    assert response.status_code == 403


def test_setup_page_is_hidden_from_the_gateway(tmp_path):
    settings = _secure_settings(tmp_path)
    client = TestClient(_app(settings))
    blocked = client.get("/setup", headers={"X-Kids-Galaxy-Proxy": "mtls-gateway"})
    assert blocked.status_code == 404
    local = client.get("/setup")
    assert local.status_code == 200
    assert "Kids Galaxy" in local.text
    assert "script-src 'self'" in local.headers["Content-Security-Policy"]


def test_revoked_serial_is_rejected_immediately(tmp_path):
    settings = _secure_settings(tmp_path)
    app = _app(settings)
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
    card = {
        "X-Kids-Galaxy-Proxy": "mtls-gateway",
        "X-Kids-Galaxy-Client-Verified": "SUCCESS",
        "X-Kids-Galaxy-Role": "kid",
        "X-Kids-Galaxy-Client-Id": serial,
    }
    named = card | {"X-Kids-Galaxy-Device-Name": "Tablette%20de%20L%C3%A9o"}
    assert client.get("/api/session", headers=named).status_code == 200
    listed = client.get("/api/admin/tablets", headers=_manager_headers("MGR1")).json()["tablets"]
    assert next(t for t in listed if t["serial"] == serial)["device_name"] == "Tablette de Léo"
    removed = client.post(
        f"/api/admin/tablets/{tablet_id}/remove",
        headers=_manager_headers("MGR1"),
    )
    assert removed.status_code == 200, removed.text
    denied = client.get("/api/session", headers=card)
    assert denied.status_code == 403


def _setup_headers(client: TestClient) -> dict[str, str]:
    return {
        "X-Kids-Galaxy-Setup-Code": client.app.state.enrollment_store.setup_code(),
        "Sec-Fetch-Site": "same-origin",
        "Origin": "http://127.0.0.1:8000",
    }


def test_setup_code_locks_out_after_repeated_failures(tmp_path):
    settings = _secure_settings(tmp_path)
    client = TestClient(_app(settings))
    client.app.state.enrollment.unlock_setup()
    bad = {
        "X-Kids-Galaxy-Setup-Code": "WRONGCOD",
        "Sec-Fetch-Site": "same-origin",
        "Origin": "http://127.0.0.1:8000",
    }
    for _ in range(5):
        denied = client.post("/api/setup/enroll-tokens", json={"role": "manager"}, headers=bad)
        assert denied.status_code == 403
    locked = client.post(
        "/api/setup/enroll-tokens",
        json={"role": "manager"},
        headers=_setup_headers(client),
    )
    assert locked.status_code == 409


def test_setup_unlock_required_for_first_manager(tmp_path):
    settings = _secure_settings(tmp_path)
    client = TestClient(_app(settings))
    locked = client.post(
        "/api/setup/enroll-tokens",
        json={"role": "manager"},
        headers={"Sec-Fetch-Site": "same-origin"},
    )
    assert locked.status_code in {403, 409}
    client.app.state.enrollment.unlock_setup()
    missing = client.post("/api/setup/enroll-tokens", json={"role": "manager"})
    assert missing.status_code == 403
    minted = client.post(
        "/api/setup/enroll-tokens",
        json={"role": "manager"},
        headers=_setup_headers(client),
    )
    assert minted.status_code == 200, minted.text
    assert minted.json()["role"] == "manager"
    payload = minted.json()["qr_payload"]
    assert "127.0.0.1" not in payload
    assert "localhost" not in payload
    assert minted.json()["host"] not in {"127.0.0.1", "localhost", "::1"}


def test_setup_page_learns_that_a_tablet_is_linked(tmp_path):
    client = TestClient(_app(_secure_settings(tmp_path)))
    client.app.state.enrollment.unlock_setup()
    assert client.get("/api/setup/status").json()["tablets_linked"] == 0
    minted = client.post(
        "/api/setup/enroll-tokens", json={"role": "kid"}, headers=_setup_headers(client)
    )
    client.post(
        "/api/enroll", json={"token": minted.json()["token"], "csr": make_csr(tmp_path)}
    ).raise_for_status()
    status = client.get("/api/setup/status").json()
    assert (status["tablets_linked"], status["manager_linked"]) == (1, False)


def test_csr_subject_is_ignored(tmp_path):
    settings = _secure_settings(tmp_path)
    client = TestClient(_app(settings))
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


def test_cancel_enroll_token_burns_it(tmp_path):
    settings = _secure_settings(tmp_path)
    client = TestClient(_app(settings))
    minted = client.post(
        "/api/admin/tablets/enroll-tokens",
        json={"role": "kid"},
        headers=_manager_headers(),
    )
    cancelled = client.delete(
        "/api/admin/tablets/enroll-tokens",
        headers=_manager_headers(),
    )
    assert cancelled.status_code == 200
    csr = make_csr(tmp_path)
    denied = client.post(
        "/api/enroll",
        json={"token": minted.json()["token"], "csr": csr},
    )
    assert denied.status_code == 403


def test_legacy_manifest_is_imported_without_private_keys(tmp_path):
    settings = _secure_settings(tmp_path)
    settings.state_dir.mkdir(parents=True, exist_ok=True)
    (settings.state_dir / "legacy-tablets.json").write_text(
        '{"tablets":[{"name":"kid-1","role":"kid","serial":"00ab"}]}',
        encoding="utf-8",
    )
    client = TestClient(_app(settings))
    listed = client.get("/api/admin/tablets", headers=_manager_headers())
    assert listed.status_code == 200
    serials = [item["serial"] for item in listed.json()["tablets"]]
    assert "AB" in serials


def test_a_card_nobody_uses_does_not_block_the_first_manager_tablet(tmp_path):
    """The room's own setup makes a manager card, for a tablet prepared with a cable."""
    settings = _secure_settings(tmp_path)
    settings.state_dir.mkdir(parents=True, exist_ok=True)
    (settings.state_dir / "legacy-tablets.json").write_text(
        '{"tablets":[{"name":"manager-1","role":"manager","serial":"1002"}]}',
        encoding="utf-8",
    )
    client = TestClient(_app(settings))
    client.app.state.enrollment.unlock_setup()

    def first_code():
        return client.post(
            "/api/setup/enroll-tokens", json={"role": "manager"}, headers=_setup_headers(client)
        )

    assert client.get("/api/setup/status").json()["manager_linked"] is False
    assert first_code().status_code == 200

    # Once that tablet has called, it is the one that adds the others.
    client.get("/api/session", headers=_manager_headers("1002"))
    assert client.get("/api/setup/status").json()["manager_linked"] is True
    assert first_code().status_code == 409

"""Local Docker QR bootstrap and structured enrollment certificate failures."""

from pathlib import Path

from fastapi.testclient import TestClient

from app.config import Settings
from app.factory import create_app
from app.infrastructure.certificate_signer import LocalEnrollmentSigner
from tests.helpers_enrollment import write_dated_room_pki, write_enrollment_pki


def _cert_is_currently_valid(path: Path) -> bool:
    import subprocess

    checked = subprocess.run(
        ["openssl", "x509", "-checkend", "0", "-noout", "-in", str(path)],
        capture_output=True,
        check=False,
    )
    if checked.returncode != 0:
        return False
    dates = subprocess.run(
        ["openssl", "x509", "-noout", "-startdate", "-dateopt", "iso_8601", "-in", str(path)],
        capture_output=True,
        check=False,
        text=True,
    )
    if dates.returncode != 0:
        return False
    stamp = dates.stdout.strip().split("=", 1)[-1].replace("Z", "+00:00")
    from datetime import UTC, datetime

    not_before = datetime.fromisoformat(stamp)
    return not_before <= datetime.now(UTC)


def _manager_headers() -> dict[str, str]:
    return {
        "X-Kids-Galaxy-Proxy": "mtls-gateway",
        "X-Kids-Galaxy-Client-Verified": "SUCCESS",
        "X-Kids-Galaxy-Role": "manager",
        "X-Kids-Galaxy-Client-Id": "MGR1",
    }


def _isolated_dirs(tmp_path: Path) -> dict[str, Path]:
    cert_dir = tmp_path / "certs"
    cert_dir.mkdir()
    return {
        "cert_dir": cert_dir,
        "state_dir": tmp_path / "state",
        "upload_dir": tmp_path / "uploads",
        "static_dir": tmp_path / "static",
    }


def _dev_settings(tmp_path: Path) -> tuple[Settings, Path]:
    dirs = _isolated_dirs(tmp_path)
    settings = Settings.from_env(
        {
            "INSECURE_DEV": "1",
            "ENVIRONMENT": "development",
            "AUTHORIZATION_ENABLED": "false",
            "ADVERTISE": "false",
            "CERT_DIR": str(dirs["cert_dir"]),
            "STATE_DIR": str(dirs["state_dir"]),
            "UPLOAD_DIR": str(dirs["upload_dir"]),
            "STATIC_DIR": str(dirs["static_dir"]),
            "RATE_LIMIT_SECONDS": "0",
        }
    )
    return settings, dirs["cert_dir"]


def _secure_settings(tmp_path: Path, *, write_certs: bool = False) -> tuple[Settings, Path]:
    dirs = _isolated_dirs(tmp_path)
    if write_certs:
        write_enrollment_pki(dirs["cert_dir"])
    settings = Settings.from_env(
        {
            "ENVIRONMENT": "production",
            "AUTHORIZATION_ENABLED": "true",
            "TRUSTED_ROLE_PROXY_HOSTS": "testclient",
            "ADVERTISE": "false",
            "CERT_DIR": str(dirs["cert_dir"]),
            "STATE_DIR": str(dirs["state_dir"]),
            "UPLOAD_DIR": str(dirs["upload_dir"]),
            "STATIC_DIR": str(dirs["static_dir"]),
            "RATE_LIMIT_SECONDS": "0",
        }
    )
    return settings, dirs["cert_dir"]


def test_insecure_dev_startup_generates_local_certs_and_mints_qr(tmp_path):
    settings, cert_dir = _dev_settings(tmp_path)
    assert not (cert_dir / "ca.crt").exists()
    client = TestClient(create_app(settings), raise_server_exceptions=False)
    minted = client.post("/api/admin/tablets/enroll-tokens", json={"role": "kid"})
    assert minted.status_code == 200, minted.text
    body = minted.json()
    assert body["qr_payload"].startswith("KG1|")
    assert body["qr_png_base64"]
    assert body["ca_fingerprint"]
    for name in ("ca.crt", "enrollment-ca.crt", "enrollment-ca.key", "server.crt", "server.key"):
        assert (cert_dir / name).is_file(), name
    assert _cert_is_currently_valid(cert_dir / "ca.crt")
    assert _cert_is_currently_valid(cert_dir / "server.crt")


def test_insecure_dev_regenerates_expired_local_certs_at_startup(tmp_path):
    settings, cert_dir = _dev_settings(tmp_path)
    write_dated_room_pki(
        cert_dir,
        startdate="200101000000Z",
        enddate="200102000000Z",
        ca_cn="KidsGalaxy-Local-CA",
    )
    expired_fingerprint = (cert_dir / "ca.crt").read_text(encoding="utf-8")
    client = TestClient(create_app(settings), raise_server_exceptions=False)
    minted = client.post("/api/admin/tablets/enroll-tokens", json={"role": "kid"})
    assert minted.status_code == 200, minted.text
    assert (cert_dir / "ca.crt").read_text(encoding="utf-8") != expired_fingerprint
    assert _cert_is_currently_valid(cert_dir / "ca.crt")
    assert _cert_is_currently_valid(cert_dir / "server.crt")


def test_secure_mode_missing_certs_returns_structured_error_without_inventing_certs(tmp_path):
    settings, cert_dir = _secure_settings(tmp_path)
    client = TestClient(create_app(settings), raise_server_exceptions=False)
    minted = client.post(
        "/api/admin/tablets/enroll-tokens",
        json={"role": "kid"},
        headers=_manager_headers(),
    )
    assert minted.status_code == 503, minted.text
    payload = minted.json()
    assert payload["code"] == "enrollment_certs_unavailable"
    assert payload["detail"]
    assert minted.headers["cache-control"] == "no-store"
    assert "Internal Server Error" not in minted.text
    assert not (cert_dir / "ca.crt").exists()
    assert not (cert_dir / "server.crt").exists()


def test_secure_mode_expired_certs_are_rejected_without_regeneration(tmp_path):
    settings, cert_dir = _secure_settings(tmp_path)
    write_dated_room_pki(
        cert_dir,
        startdate="200101000000Z",
        enddate="200102000000Z",
    )
    before = (cert_dir / "ca.crt").read_text(encoding="utf-8")
    app = create_app(
        settings,
        certificate_signer=LocalEnrollmentSigner(settings.cert_dir, settings.state_dir),
    )
    client = TestClient(app, raise_server_exceptions=False)
    minted = client.post(
        "/api/admin/tablets/enroll-tokens",
        json={"role": "kid"},
        headers=_manager_headers(),
    )
    assert minted.status_code == 503, minted.text
    payload = minted.json()
    assert payload["code"] == "room_certificate_expired"
    assert payload["detail"]
    assert minted.headers["cache-control"] == "no-store"
    french = client.post(
        "/api/admin/tablets/enroll-tokens",
        json={"role": "manager"},
        headers={**_manager_headers(), "Accept-Language": "fr-CA"},
    )
    assert french.status_code == 503
    assert french.json()["code"] == "room_certificate_expired"
    assert french.json()["detail"] != payload["detail"]
    assert (cert_dir / "ca.crt").read_text(encoding="utf-8") == before


def test_secure_mode_not_yet_valid_certs_are_rejected(tmp_path):
    settings, cert_dir = _secure_settings(tmp_path)
    write_dated_room_pki(
        cert_dir,
        startdate="370101000000Z",
        enddate="370102000000Z",
    )
    app = create_app(
        settings,
        certificate_signer=LocalEnrollmentSigner(settings.cert_dir, settings.state_dir),
    )
    client = TestClient(app, raise_server_exceptions=False)
    minted = client.post(
        "/api/admin/tablets/enroll-tokens",
        json={"role": "kid"},
        headers=_manager_headers(),
    )
    assert minted.status_code == 503, minted.text
    assert minted.json()["code"] == "room_certificate_expired"


def test_secure_mode_does_not_disable_mtls_or_mint_without_manager_role(tmp_path):
    settings, cert_dir = _secure_settings(tmp_path, write_certs=True)
    client = TestClient(
        create_app(
            settings,
            certificate_signer=LocalEnrollmentSigner(settings.cert_dir, settings.state_dir),
        ),
        raise_server_exceptions=False,
    )
    anonymous = client.post("/api/admin/tablets/enroll-tokens", json={"role": "kid"})
    assert anonymous.status_code == 403
    assert settings.authorization_enabled is True
    assert getattr(settings, "insecure_dev", False) is False
    minted = client.post(
        "/api/admin/tablets/enroll-tokens",
        json={"role": "kid"},
        headers=_manager_headers(),
    )
    assert minted.status_code == 200, minted.text
    original = (cert_dir / "ca.crt").read_text(encoding="utf-8")
    again = create_app(settings)
    assert (cert_dir / "ca.crt").read_text(encoding="utf-8") == original
    assert getattr(again.state.settings, "insecure_dev", False) is False


def test_insecure_dev_with_authorization_does_not_mint_a_local_ca(tmp_path):
    dirs = _isolated_dirs(tmp_path)
    settings = Settings.from_env(
        {
            "INSECURE_DEV": "1",
            "AUTHORIZATION_ENABLED": "true",
            "ENVIRONMENT": "development",
            "TRUSTED_ROLE_PROXY_HOSTS": "testclient",
            "ADVERTISE": "false",
            "CERT_DIR": str(dirs["cert_dir"]),
            "STATE_DIR": str(dirs["state_dir"]),
            "UPLOAD_DIR": str(dirs["upload_dir"]),
            "STATIC_DIR": str(dirs["static_dir"]),
            "RATE_LIMIT_SECONDS": "0",
        }
    )
    client = TestClient(create_app(settings), raise_server_exceptions=False)
    minted = client.post(
        "/api/admin/tablets/enroll-tokens",
        json={"role": "kid"},
        headers=_manager_headers(),
    )
    assert minted.status_code == 503, minted.text
    assert minted.json()["code"] == "enrollment_certs_unavailable"
    assert not (dirs["cert_dir"] / "ca.crt").exists()
    assert settings.authorization_enabled is True
    assert settings.insecure_dev is True


def test_insecure_dev_does_not_overwrite_a_real_room_ca(tmp_path):
    settings, cert_dir = _dev_settings(tmp_path)
    write_enrollment_pki(cert_dir)
    before = (cert_dir / "ca.crt").read_text(encoding="utf-8")
    create_app(settings)
    assert (cert_dir / "ca.crt").read_text(encoding="utf-8") == before


def test_secure_mode_missing_enrollment_ca_returns_structured_error(tmp_path):
    settings, cert_dir = _secure_settings(tmp_path, write_certs=True)
    (cert_dir / "enrollment-ca.crt").unlink()
    client = TestClient(
        create_app(
            settings,
            certificate_signer=LocalEnrollmentSigner(settings.cert_dir, settings.state_dir),
        ),
        raise_server_exceptions=False,
    )
    minted = client.post(
        "/api/admin/tablets/enroll-tokens",
        json={"role": "kid"},
        headers=_manager_headers(),
    )
    assert minted.status_code == 503, minted.text
    assert minted.json()["code"] == "enrollment_certs_unavailable"
    assert minted.headers["cache-control"] == "no-store"

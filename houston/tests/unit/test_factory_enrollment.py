from app.config import Settings
from app.factory import _native_windows_can_sign, create_app
from app.infrastructure.certificate_signer import LocalEnrollmentSigner, UnavailableSigner


def test_create_app_wires_enrollment(tmp_path):
    app = create_app(
        Settings(
            upload_dir=tmp_path / "uploads",
            state_dir=tmp_path / "state",
            static_dir=tmp_path / "static",
            advertise=False,
            authorization_enabled=False,
        )
    )
    assert app.state.enrollment is not None
    assert app.state.enrollment_store is not None


def test_windows_native_install_uses_the_local_enrollment_signer(tmp_path, monkeypatch):
    cert_dir = tmp_path / "certs"
    cert_dir.mkdir()
    (cert_dir / "enrollment-ca.key").write_text("not-a-real-key", encoding="utf-8")
    monkeypatch.setattr("app.factory._native_windows_can_sign", lambda _cert_dir: True)
    app = create_app(
        Settings(
            upload_dir=tmp_path / "uploads",
            state_dir=tmp_path / "state",
            static_dir=tmp_path / "static",
            cert_dir=cert_dir,
            advertise=False,
            authorization_enabled=True,
        )
    )
    assert isinstance(app.state.enrollment._signer, LocalEnrollmentSigner)


def test_linux_secure_install_does_not_load_the_enrollment_key(tmp_path):
    cert_dir = tmp_path / "certs"
    cert_dir.mkdir()
    (cert_dir / "enrollment-ca.key").write_text("not-a-real-key", encoding="utf-8")
    app = create_app(
        Settings(
            upload_dir=tmp_path / "uploads",
            state_dir=tmp_path / "state",
            static_dir=tmp_path / "static",
            cert_dir=cert_dir,
            advertise=False,
            authorization_enabled=True,
        )
    )
    if _native_windows_can_sign(cert_dir):
        assert isinstance(app.state.enrollment._signer, LocalEnrollmentSigner)
    else:
        assert isinstance(app.state.enrollment._signer, UnavailableSigner)

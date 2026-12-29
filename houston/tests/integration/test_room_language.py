"""Setup and manager pages follow the installer language file."""

from fastapi.testclient import TestClient

from app.config import Settings
from app.factory import create_app

HERE = ("127.0.0.1", 50_000)
OWN_PAGE = {"Sec-Fetch-Site": "same-origin"}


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


def test_french_ui_language_is_the_first_wizard_and_manager_language(tmp_path):
    config = tmp_path / "config"
    config.mkdir()
    (config / "ui-language.txt").write_text("french", encoding="utf-8")
    client = TestClient(
        _app(tmp_path),
        base_url="http://127.0.0.1:8000",
        client=HERE,
        headers=OWN_PAGE,
    )
    wizard = client.get("/api/setup/wizard")
    assert wizard.status_code == 200
    assert wizard.json()["language"] == "fr"
    assert wizard.json()["platform"] in {"linux", "windows"}
    status = client.get("/api/manager-page/status")
    assert status.status_code == 200
    assert status.json()["language"] == "fr"

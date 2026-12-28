from app.config import Settings
from app.factory import create_app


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

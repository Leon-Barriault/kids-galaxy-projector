"""The folder with the app files. What counts is what a file holds, not its name."""

import zipfile

import pytest

from app.domain.app_sharing import AppProblem, best_file
from app.domain.enrollment import TabletRole
from app.infrastructure.app_shelf import FolderAppShelf
from tests.helpers_apk import write_apk


@pytest.fixture
def folder(tmp_path):
    return tmp_path / "apps"


def only(folder):
    (app,) = FolderAppShelf(folder).files()
    return app


@pytest.mark.parametrize("utf8", [False, True])
@pytest.mark.parametrize("nameless", [False, True])
def test_an_app_file_tells_what_it_is(folder, utf8, nameless):
    path = write_apk(
        folder / "whatever.apk",
        version_name="1.10.0-été",
        version_code=12,
        utf8=utf8,
        nameless=nameless,
    )
    app = only(folder)
    assert (app.path, app.package) == (path, "com.kidsgalaxy")
    assert (app.version_name, app.version_code) == ("1.10.0-été", 12)
    assert app.size == path.stat().st_size
    assert app.problem() is None


def test_an_id_card_inside_is_seen(folder):
    for name in ("client.p12", "manager.P12"):
        write_apk(folder / "with card.apk", more={f"assets/{name}": b"secret"})
        assert only(folder).problem() is AppProblem.HOLDS_CARD


def test_the_certificate_of_the_room_is_not_a_card(folder):
    write_apk(folder / "app.apk", more={"assets/ca.crt": b"public"})
    assert only(folder).problem() is None


def test_an_unsigned_file_is_seen(folder):
    write_apk(folder / "app.apk", signed=False)
    assert only(folder).problem() is AppProblem.NOT_SIGNED


@pytest.mark.parametrize(
    ("debuggable", "problem"), [(True, AppProblem.TEST_BUILD), (False, None), (None, None)]
)
def test_a_test_build_is_seen(folder, debuggable, problem):
    write_apk(folder / "app.apk", debuggable=debuggable)
    assert only(folder).problem() is problem


def test_what_is_not_an_app_is_passed_over(folder, tmp_path):
    folder.mkdir()
    (folder / "notes.txt").write_text("hello")
    (folder / "broken.apk").write_bytes(b"PK\x03\x04 half a download")
    (folder / "empty.apk").write_bytes(b"")
    (folder / "folder.apk").mkdir()
    with zipfile.ZipFile(folder / "no manifest.apk", "w") as archive:
        archive.writestr("readme", "hello")
    with zipfile.ZipFile(folder / "bad manifest.apk", "w") as archive:
        archive.writestr("AndroidManifest.xml", b"<manifest package='com.kidsgalaxy'/>")
    write_apk(folder / "ok.APK")
    assert [app.path.name for app in FolderAppShelf(folder).files()] == ["ok.APK"]


def test_a_link_out_of_the_folder_is_not_followed(folder, tmp_path):
    outside = write_apk(tmp_path / "elsewhere.apk")
    folder.mkdir()
    try:
        (folder / "app.apk").symlink_to(outside)
    except OSError:
        pytest.skip("this computer does not allow links")
    assert FolderAppShelf(folder).files() == ()


def test_a_room_without_the_folder_has_no_apps(folder):
    assert FolderAppShelf(folder).files() == ()


def test_a_new_file_is_noticed_and_an_old_one_is_not_read_twice(folder, monkeypatch):
    write_apk(folder / "app.apk", version_code=3)
    shelf = FolderAppShelf(folder)
    first = shelf.files()
    with monkeypatch.context() as patch:
        patch.setattr(zipfile, "ZipFile", lambda *_: pytest.fail("read again"))
        assert shelf.files() == first
    write_apk(folder / "app.apk", version_name="2.0.0", version_code=10)
    assert shelf.files()[0].version_name == "2.0.0"
    write_apk(folder / "manager.apk", "com.kidsgalaxy.manager")
    assert best_file(shelf.files(), TabletRole.MANAGER).path.name == "manager.apk"
    (folder / "app.apk").unlink()
    assert best_file(shelf.files(), TabletRole.KID) is None

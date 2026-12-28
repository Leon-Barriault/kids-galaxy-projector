"""Cross-platform locks, secret modes, and Windows-safe paths."""

from __future__ import annotations

import os
import stat
import subprocess
import threading
from pathlib import Path, PureWindowsPath

import pytest

from app.config import Settings
from app.infrastructure.os_compat import (
    exclusive_file_lock,
    openssl_config_path,
    openssl_index_stamp,
    private_creation_mask,
    restrict_owner_only,
    restrict_world_readable,
)


def test_exclusive_file_lock_serializes_two_threads(tmp_path):
    lock_path = tmp_path / "room.lock"
    order: list[str] = []
    entered = threading.Event()
    release = threading.Event()

    def holder() -> None:
        with exclusive_file_lock(lock_path):
            order.append("hold")
            entered.set()
            release.wait(timeout=5)
            order.append("held")

    def waiter() -> None:
        entered.wait(timeout=5)
        with exclusive_file_lock(lock_path):
            order.append("wait")

    first = threading.Thread(target=holder)
    second = threading.Thread(target=waiter)
    first.start()
    second.start()
    entered.wait(timeout=5)
    assert order == ["hold"]
    release.set()
    first.join(timeout=5)
    second.join(timeout=5)
    assert order == ["hold", "held", "wait"]
    assert lock_path.is_file()


def test_exclusive_file_lock_creates_the_parent_folder(tmp_path):
    lock_path = tmp_path / "nested" / "room.lock"
    with exclusive_file_lock(lock_path):
        assert lock_path.is_file()


@pytest.mark.skipif(os.name == "nt", reason="POSIX keeps owner-only secret modes")
def test_restrict_owner_only_sets_posix_mode(tmp_path):
    secret = tmp_path / "ca.key"
    secret.write_text("secret\n", encoding="utf-8")
    secret.chmod(0o644)
    restrict_owner_only(secret)
    assert stat.S_IMODE(secret.stat().st_mode) == 0o600


@pytest.mark.skipif(os.name == "nt", reason="POSIX keeps world-readable public cards")
def test_restrict_world_readable_sets_posix_mode(tmp_path):
    card = tmp_path / "ca.crt"
    card.write_text("card\n", encoding="utf-8")
    card.chmod(0o600)
    restrict_world_readable(card)
    assert stat.S_IMODE(card.stat().st_mode) == 0o644


def test_restrict_helpers_do_not_crash_on_this_os(tmp_path):
    secret = tmp_path / "secret.txt"
    public = tmp_path / "public.txt"
    secret.write_text("secret\n", encoding="utf-8")
    public.write_text("public\n", encoding="utf-8")
    restrict_owner_only(secret)
    restrict_world_readable(public)
    assert secret.is_file()
    assert public.is_file()


@pytest.mark.skipif(os.name == "nt", reason="POSIX umask is the Linux secret default")
def test_private_creation_mask_restores_the_previous_umask(tmp_path):
    previous = os.umask(0o022)
    try:
        with private_creation_mask():
            created = tmp_path / "fresh.key"
            created.write_text("secret\n", encoding="utf-8")
            assert stat.S_IMODE(created.stat().st_mode) == 0o600
        assert os.umask(0o022) == 0o022
    finally:
        os.umask(previous)


def test_private_creation_mask_is_safe_on_this_os(tmp_path):
    with private_creation_mask():
        path = tmp_path / "inside.txt"
        path.write_text("ok\n", encoding="utf-8")
    assert path.read_text(encoding="utf-8") == "ok\n"


def test_openssl_config_path_uses_forward_slashes():
    windows = PureWindowsPath(r"C:\ProgramData\KidsGalaxy\certs\ca.crt")
    rendered = openssl_config_path(windows)
    assert rendered == "C:/ProgramData/KidsGalaxy/certs/ca.crt"
    assert "\\" not in rendered


def test_openssl_config_path_keeps_posix_paths():
    rendered = openssl_config_path(Path("/var/lib/kids-galaxy/certs/ca.crt"))
    assert rendered.endswith("certs/ca.crt")
    assert "\\" not in rendered


def test_settings_accept_windows_programdata_paths():
    settings = Settings.from_env(
        {
            "UPLOAD_DIR": r"C:\ProgramData\KidsGalaxy\uploads",
            "STATE_DIR": r"C:\ProgramData\KidsGalaxy\state",
            "CERT_DIR": r"C:\ProgramData\KidsGalaxy\certs",
            "STATIC_DIR": r"C:\Program Files\Kids Galaxy\Houston\static",
        }
    )
    assert settings.upload_dir == Path(r"C:\ProgramData\KidsGalaxy\uploads")
    assert settings.state_dir == Path(r"C:\ProgramData\KidsGalaxy\state")
    assert settings.cert_dir == Path(r"C:\ProgramData\KidsGalaxy\certs")
    assert settings.static_dir == Path(r"C:\Program Files\Kids Galaxy\Houston\static")


def test_openssl_index_stamp_reads_openssl_enddate():
    assert openssl_index_stamp("Dec 28 14:05:06 2028 GMT") == "281228140506Z"
    assert openssl_index_stamp("Dec  8 04:05:06 2028 GMT") == "281208040506Z"
    assert openssl_index_stamp("Dec 28 14:05:06 2028 UTC") == "281228140506Z"


def test_openssl_index_stamp_rejects_nonsense():
    with pytest.raises(RuntimeError, match="expiry"):
        openssl_index_stamp("not a date")
    with pytest.raises(RuntimeError, match="expiry"):
        openssl_index_stamp("Dec 28 140506 2028 GMT")


def test_openssl_index_stamp_reads_a_real_certificate(tmp_path):
    key = tmp_path / "card.key"
    cert = tmp_path / "card.crt"
    subprocess.run(
        [
            "openssl",
            "req",
            "-x509",
            "-newkey",
            "rsa:2048",
            "-keyout",
            str(key),
            "-out",
            str(cert),
            "-days",
            "1",
            "-nodes",
            "-subj",
            "/CN=stamp",
        ],
        check=True,
        capture_output=True,
    )
    printed = subprocess.run(
        ["openssl", "x509", "-in", str(cert), "-noout", "-enddate"],
        check=True,
        capture_output=True,
        text=True,
    ).stdout.strip()
    stamp = openssl_index_stamp(printed.split("=", 1)[-1])
    assert len(stamp) == 13
    assert stamp.endswith("Z")

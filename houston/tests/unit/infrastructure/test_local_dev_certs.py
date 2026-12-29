"""Local INSECURE_DEV certificate bootstrap hardening."""

from __future__ import annotations

import os
import stat
import subprocess
import threading

from app.infrastructure.certificate_validity import (
    CertificateValidity,
    inspect_certificate_validity,
)
from app.infrastructure.local_dev_certs import ensure_local_dev_certificates
from tests.helpers_enrollment import write_enrollment_pki


def test_local_dev_private_keys_are_owner_only(tmp_path):
    previous = os.umask(0o022)
    try:
        ensure_local_dev_certificates(tmp_path)
        if os.name != "nt":
            for name in ("ca.key", "enrollment-ca.key", "server.key"):
                mode = stat.S_IMODE((tmp_path / name).stat().st_mode)
                assert mode == 0o600, f"{name} mode {oct(mode)}"
            assert os.umask(0o022) == 0o022
        else:
            for name in ("ca.key", "enrollment-ca.key", "server.key"):
                assert (tmp_path / name).is_file()
    finally:
        os.umask(previous)


def test_concurrent_local_dev_bootstrap_writes_one_valid_chain(tmp_path):
    errors: list[BaseException] = []

    def _run() -> None:
        try:
            ensure_local_dev_certificates(tmp_path)
        except BaseException as error:
            errors.append(error)

    workers = [threading.Thread(target=_run) for _ in range(4)]
    for worker in workers:
        worker.start()
    for worker in workers:
        worker.join()
    assert errors == []
    assert inspect_certificate_validity(tmp_path / "ca.crt").status is CertificateValidity.VALID
    leftovers = list(tmp_path.glob("*.tmp")) + list(tmp_path.glob(".*tmp*"))
    assert leftovers == []
    assert (tmp_path / ".local-dev-certs.lock").is_file()


def test_local_dev_bootstrap_does_not_overwrite_a_real_room_ca(tmp_path):
    write_enrollment_pki(tmp_path)
    before = (tmp_path / "ca.crt").read_text(encoding="utf-8")
    ensure_local_dev_certificates(tmp_path)
    assert (tmp_path / "ca.crt").read_text(encoding="utf-8") == before
    subject = subprocess.run(
        ["openssl", "x509", "-in", str(tmp_path / "ca.crt"), "-noout", "-subject"],
        check=True,
        capture_output=True,
        text=True,
        timeout=30,
    ).stdout
    assert "KidsGalaxy-CA" in subject
    assert "KidsGalaxy-Local-CA" not in subject


def test_openssl_bootstrap_calls_use_a_timeout(monkeypatch, tmp_path):
    seen: list[dict] = []
    real_run = subprocess.run

    def _wrapped(*args, **kwargs):
        command = args[0] if args else kwargs.get("args")
        if command and str(command[0]).lower().endswith(("openssl", "openssl.exe")):
            seen.append(kwargs)
        return real_run(*args, **kwargs)

    monkeypatch.setattr(subprocess, "run", _wrapped)
    monkeypatch.setattr(
        "app.infrastructure.openssl_runtime.subprocess.run",
        _wrapped,
    )
    monkeypatch.setattr(
        "app.infrastructure.local_dev_certs.subprocess.run",
        _wrapped,
    )
    ensure_local_dev_certificates(tmp_path)
    assert seen
    assert all(call.get("timeout") == 30 for call in seen)

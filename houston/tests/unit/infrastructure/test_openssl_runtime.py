"""OpenSSL runtime config and command wiring."""

from __future__ import annotations

import os
from pathlib import Path

from app.infrastructure.openssl_runtime import (
    openssl_command,
    openssl_conf_file,
    openssl_environ,
    run_openssl,
)


def test_openssl_command_adds_config_for_req(tmp_path, monkeypatch):
    conf = tmp_path / "openssl.cnf"
    conf.write_text("[ req ]\nprompt = no\n", encoding="utf-8")
    monkeypatch.setenv("KIDS_GALAXY_OPENSSL_CONF", str(conf))
    command = openssl_command(["openssl", "req", "-verify", "-noout"])
    assert command[1] == "req"
    assert "-config" in command
    assert str(conf) in command


def test_openssl_command_keeps_an_explicit_ca_config(tmp_path, monkeypatch):
    conf = tmp_path / "openssl.cnf"
    other = tmp_path / "ca.cnf"
    conf.write_text("[ req ]\nprompt = no\n", encoding="utf-8")
    other.write_text("[ ca ]\n", encoding="utf-8")
    monkeypatch.setenv("KIDS_GALAXY_OPENSSL_CONF", str(conf))
    command = openssl_command(["openssl", "ca", "-batch", "-config", str(other), "-gencrl"])
    assert command.count("-config") == 1
    assert str(other) in command


def test_openssl_environ_sets_openssl_conf(tmp_path, monkeypatch):
    conf = tmp_path / "openssl.cnf"
    conf.write_text("[ req ]\nprompt = no\n", encoding="utf-8")
    monkeypatch.setenv("KIDS_GALAXY_OPENSSL_CONF", str(conf))
    env = openssl_environ({"PATH": os.environ.get("PATH", "")})
    assert env["OPENSSL_CONF"] == str(conf)


def test_missing_openssl_conf_env_is_ignored(tmp_path, monkeypatch):
    monkeypatch.setenv("OPENSSL_CONF", str(tmp_path / "missing.cnf"))
    monkeypatch.delenv("KIDS_GALAXY_OPENSSL_CONF", raising=False)
    found = openssl_conf_file()
    if found is not None:
        assert found.is_file()
        assert found.name != "missing.cnf"


def test_req_succeeds_when_the_env_config_path_is_missing(tmp_path, monkeypatch):
    packaged = Path(__file__).resolve().parents[4] / "packaging" / "windows" / "openssl.cnf"
    monkeypatch.setenv("OPENSSL_CONF", str(tmp_path / "no-such-openssl.cnf"))
    if packaged.is_file():
        monkeypatch.setenv("KIDS_GALAXY_OPENSSL_CONF", str(packaged))
    key = tmp_path / "ca.key"
    cert = tmp_path / "ca.crt"
    generated = run_openssl(
        ["openssl", "genrsa", "-out", str(key), "2048"],
        check=False,
        capture_output=True,
        text=True,
    )
    assert generated.returncode == 0, generated.stderr
    created = run_openssl(
        [
            "openssl",
            "req",
            "-x509",
            "-new",
            "-nodes",
            "-key",
            str(key),
            "-sha256",
            "-days",
            "1",
            "-out",
            str(cert),
            "-subj",
            "/CN=KidsGalaxy-CA",
            "-addext",
            "basicConstraints=critical,CA:TRUE",
        ],
        check=False,
        capture_output=True,
        text=True,
    )
    if os.name == "nt" or packaged.is_file():
        assert created.returncode == 0, created.stderr
        assert cert.is_file()

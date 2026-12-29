"""Run OpenSSL with a config file that exists on this computer.

Win64 OpenSSL looks for ``openssl.cnf`` under its compiled-in OPENSSLDIR.
A clean Windows PC does not have that file. Houston then points OpenSSL at
the reviewed config shipped with the native installer, or at another config
that is actually present.
"""

from __future__ import annotations

import os
import shutil
import subprocess
from collections.abc import Mapping, Sequence
from pathlib import Path

_OPENSSL_TIMEOUT = 30
_CONFIG_COMMANDS = {"req", "ca"}


def openssl_binary() -> str:
    """Return the OpenSSL executable Houston should call."""
    found = shutil.which("openssl") or shutil.which("openssl.exe")
    if found:
        return found
    if os.name == "nt":
        bundled = _windows_program_openssl_dir() / "openssl.exe"
        if bundled.is_file():
            return str(bundled)
    return "openssl"


def openssl_conf_file() -> Path | None:
    """Return a readable OpenSSL config, preferring the Houston copy on Windows."""
    for key in ("KIDS_GALAXY_OPENSSL_CONF", "OPENSSL_CONF"):
        raw = os.environ.get(key, "").strip()
        if raw:
            candidate = Path(raw)
            if candidate.is_file():
                return candidate
    binary = Path(openssl_binary())
    beside_binary = (
        binary.with_name("openssl.cnf"),
        binary.parent / "cnf" / "openssl.cnf",
    )
    for candidate in beside_binary:
        if candidate.is_file():
            return candidate
    if os.name == "nt":
        bundled = _windows_program_openssl_dir() / "openssl.cnf"
        if bundled.is_file():
            return bundled
        packaged = Path(__file__).resolve().parents[3] / "packaging" / "windows" / "openssl.cnf"
        if packaged.is_file():
            return packaged
    return None


def openssl_environ(base: Mapping[str, str] | None = None) -> dict[str, str]:
    """Copy the process environment and set OPENSSL_CONF when a config exists."""
    env = dict(base or os.environ)
    conf = openssl_conf_file()
    if conf is not None:
        env["OPENSSL_CONF"] = str(conf)
    return env


def openssl_command(args: Sequence[str]) -> list[str]:
    """Build an OpenSSL argv that names the binary and, for req/ca, the config."""
    command = [str(part) for part in args]
    if not command:
        raise ValueError("openssl command is empty")
    name = Path(command[0]).name.lower()
    if name in {"openssl", "openssl.exe"}:
        command[0] = openssl_binary()
    else:
        command.insert(0, openssl_binary())
    conf = openssl_conf_file()
    if (
        conf is not None
        and len(command) >= 2
        and command[1] in _CONFIG_COMMANDS
        and "-config" not in command
    ):
        command[2:2] = ["-config", str(conf)]
    return command


def run_openssl(
    args: Sequence[str],
    *,
    check: bool = False,
    capture_output: bool = True,
    text: bool = False,
    timeout: float | None = _OPENSSL_TIMEOUT,
    input: str | bytes | None = None,
) -> subprocess.CompletedProcess:
    """Run OpenSSL with the resolved binary, config, and a timeout."""
    return subprocess.run(
        openssl_command(args),
        check=check,
        capture_output=capture_output,
        text=text,
        timeout=timeout,
        input=input,
        env=openssl_environ(),
    )


def _windows_program_openssl_dir() -> Path:
    program_files = os.environ.get("PROGRAMFILES", r"C:\Program Files")
    return Path(program_files) / "Kids Galaxy" / "Houston" / "openssl"

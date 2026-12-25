"""Create a throwaway enrollment CA for tests."""

from __future__ import annotations

import subprocess
from pathlib import Path


def write_enrollment_pki(cert_dir: Path) -> None:
    cert_dir.mkdir(parents=True, exist_ok=True)
    subprocess.run(
        ["openssl", "genrsa", "-out", str(cert_dir / "ca.key"), "2048"],
        check=True,
        capture_output=True,
    )
    subprocess.run(
        [
            "openssl",
            "req",
            "-x509",
            "-new",
            "-nodes",
            "-key",
            str(cert_dir / "ca.key"),
            "-sha256",
            "-days",
            "2",
            "-out",
            str(cert_dir / "ca.crt"),
            "-subj",
            "/CN=KidsGalaxy-CA",
        ],
        check=True,
        capture_output=True,
    )
    subprocess.run(
        ["openssl", "genrsa", "-out", str(cert_dir / "enrollment-ca.key"), "2048"],
        check=True,
        capture_output=True,
    )
    subprocess.run(
        [
            "openssl",
            "req",
            "-new",
            "-key",
            str(cert_dir / "enrollment-ca.key"),
            "-out",
            str(cert_dir / "enrollment-ca.csr"),
            "-subj",
            "/CN=KidsGalaxy-Enrollment-CA",
        ],
        check=True,
        capture_output=True,
    )
    ext = cert_dir / "enrollment.ext"
    ext.write_text(
        "basicConstraints=critical,CA:TRUE,pathlen:0\n"
        "keyUsage=critical,keyCertSign,cRLSign\n"
        "extendedKeyUsage=clientAuth\n",
        encoding="utf-8",
    )
    subprocess.run(
        [
            "openssl",
            "x509",
            "-req",
            "-in",
            str(cert_dir / "enrollment-ca.csr"),
            "-CA",
            str(cert_dir / "ca.crt"),
            "-CAkey",
            str(cert_dir / "ca.key"),
            "-CAcreateserial",
            "-out",
            str(cert_dir / "enrollment-ca.crt"),
            "-days",
            "2",
            "-sha256",
            "-extfile",
            str(ext),
        ],
        check=True,
        capture_output=True,
    )


def make_csr(tmp: Path, subject: str = "/CN=ignored/OU=manager") -> str:
    key = tmp / "tablet.key"
    csr = tmp / "tablet.csr"
    subprocess.run(
        ["openssl", "ecparam", "-name", "prime256v1", "-genkey", "-noout", "-out", str(key)],
        check=True,
        capture_output=True,
    )
    subprocess.run(
        ["openssl", "req", "-new", "-key", str(key), "-out", str(csr), "-subj", subject],
        check=True,
        capture_output=True,
    )
    return csr.read_text(encoding="utf-8")

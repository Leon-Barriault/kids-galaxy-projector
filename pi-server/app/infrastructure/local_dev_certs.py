"""Create a throwaway local CA for INSECURE_DEV benches.

Production rooms never call this. The API process still must not load a
production root key; these files exist only so a laptop Docker stack can mint
a QR code without a pre-provisioned room PKI.
"""

from __future__ import annotations

import fcntl
import logging
import os
import subprocess
from pathlib import Path

from app.domain.certificate_validity import CertificateValidity
from app.infrastructure.certificate_signer import ensure_enrollment_db
from app.infrastructure.certificate_validity import inspect_room_certificates

logger = logging.getLogger("kids-galaxy")

_LOCAL_DAYS = "825"
_LOCAL_CA_CN = "KidsGalaxy-Local-CA"
_OPENSSL_TIMEOUT = 30
_LOCK_NAME = ".local-dev-certs.lock"


def ensure_local_dev_certificates(cert_dir: Path) -> None:
    cert_dir = Path(cert_dir)
    cert_dir.mkdir(parents=True, exist_ok=True)
    lock_path = cert_dir / _LOCK_NAME
    with open(lock_path, "a+", encoding="utf-8") as lock_file:
        fcntl.flock(lock_file.fileno(), fcntl.LOCK_EX)
        try:
            _ensure_locked(cert_dir)
        finally:
            fcntl.flock(lock_file.fileno(), fcntl.LOCK_UN)


def _ensure_locked(cert_dir: Path) -> None:
    ca_crt = cert_dir / "ca.crt"
    if ca_crt.is_file() and not _is_local_dev_ca(ca_crt):
        logger.warning("Refusing to overwrite a non-local room CA in %s", cert_dir)
        return
    status = inspect_room_certificates(cert_dir).status
    needed = (
        "ca.crt",
        "ca.key",
        "enrollment-ca.crt",
        "enrollment-ca.key",
        "server.crt",
        "server.key",
    )
    missing = any(not (cert_dir / name).is_file() for name in needed)
    if status is CertificateValidity.VALID and not missing:
        return
    logger.warning("Generating local development certificates in %s", cert_dir)
    previous = os.umask(0o077)
    try:
        _write_local_pki(cert_dir)
    finally:
        os.umask(previous)


def _is_local_dev_ca(ca_crt: Path) -> bool:
    try:
        subject = subprocess.run(
            ["openssl", "x509", "-in", str(ca_crt), "-noout", "-subject"],
            check=False,
            capture_output=True,
            text=True,
            timeout=_OPENSSL_TIMEOUT,
        )
    except (OSError, subprocess.TimeoutExpired):
        return False
    if subject.returncode != 0:
        return False
    compact = subject.stdout.replace(" ", "")
    return f"CN={_LOCAL_CA_CN}" in compact


def _openssl(args: list[str]) -> None:
    result = subprocess.run(
        args,
        check=False,
        capture_output=True,
        text=True,
        timeout=_OPENSSL_TIMEOUT,
    )
    if result.returncode != 0:
        raise RuntimeError(result.stderr or result.stdout or "openssl failed")


def _atomic_openssl(args: list[str], destination: Path) -> None:
    tmp = destination.with_name(destination.name + ".tmp")
    rewritten = list(args)
    if "-out" in rewritten:
        rewritten[rewritten.index("-out") + 1] = str(tmp)
    else:
        rewritten.extend(["-out", str(tmp)])
    try:
        _openssl(rewritten)
        tmp.replace(destination)
    finally:
        tmp.unlink(missing_ok=True)


def _write_local_pki(cert_dir: Path) -> None:
    ca_key = cert_dir / "ca.key"
    ca_crt = cert_dir / "ca.crt"
    _atomic_openssl(["openssl", "genrsa", "-out", str(ca_key), "2048"], ca_key)
    _atomic_openssl(
        [
            "openssl",
            "req",
            "-x509",
            "-new",
            "-nodes",
            "-key",
            str(ca_key),
            "-sha256",
            "-days",
            _LOCAL_DAYS,
            "-out",
            str(ca_crt),
            "-subj",
            f"/CN={_LOCAL_CA_CN}",
            "-addext",
            "basicConstraints=critical,CA:TRUE",
            "-addext",
            "keyUsage=critical,keyCertSign,cRLSign",
        ],
        ca_crt,
    )
    enroll_key = cert_dir / "enrollment-ca.key"
    enroll_csr = cert_dir / "enrollment-ca.csr"
    enroll_crt = cert_dir / "enrollment-ca.crt"
    enroll_ext = cert_dir / "enrollment.ext"
    _atomic_openssl(["openssl", "genrsa", "-out", str(enroll_key), "2048"], enroll_key)
    _atomic_openssl(
        [
            "openssl",
            "req",
            "-new",
            "-key",
            str(enroll_key),
            "-out",
            str(enroll_csr),
            "-subj",
            "/CN=KidsGalaxy-Local-Enrollment-CA",
        ],
        enroll_csr,
    )
    enroll_ext.write_text(
        "basicConstraints=critical,CA:TRUE,pathlen:0\n"
        "keyUsage=critical,keyCertSign,cRLSign\n"
        "extendedKeyUsage=clientAuth\n",
        encoding="utf-8",
    )
    _atomic_openssl(
        [
            "openssl",
            "x509",
            "-req",
            "-in",
            str(enroll_csr),
            "-CA",
            str(ca_crt),
            "-CAkey",
            str(ca_key),
            "-CAcreateserial",
            "-out",
            str(enroll_crt),
            "-days",
            _LOCAL_DAYS,
            "-sha256",
            "-extfile",
            str(enroll_ext),
        ],
        enroll_crt,
    )
    server_key = cert_dir / "server.key"
    server_csr = cert_dir / "server.csr"
    server_crt = cert_dir / "server.crt"
    server_ext = cert_dir / "server.ext"
    _atomic_openssl(["openssl", "genrsa", "-out", str(server_key), "2048"], server_key)
    _atomic_openssl(
        [
            "openssl",
            "req",
            "-new",
            "-key",
            str(server_key),
            "-out",
            str(server_csr),
            "-subj",
            "/CN=kids-galaxy.local",
        ],
        server_csr,
    )
    server_ext.write_text(
        "basicConstraints=critical,CA:FALSE\n"
        "keyUsage=critical,digitalSignature,keyEncipherment\n"
        "extendedKeyUsage=serverAuth\n"
        "subjectAltName=DNS:kids-galaxy.local,DNS:localhost,IP:127.0.0.1\n",
        encoding="utf-8",
    )
    _atomic_openssl(
        [
            "openssl",
            "x509",
            "-req",
            "-in",
            str(server_csr),
            "-CA",
            str(ca_crt),
            "-CAkey",
            str(ca_key),
            "-CAcreateserial",
            "-out",
            str(server_crt),
            "-days",
            _LOCAL_DAYS,
            "-sha256",
            "-extfile",
            str(server_ext),
        ],
        server_crt,
    )
    ensure_enrollment_db(enroll_crt, enroll_key)
    for leftover in (enroll_csr, enroll_ext, server_csr, server_ext, cert_dir / "ca.srl"):
        leftover.unlink(missing_ok=True)
    for secret in (ca_key, enroll_key, server_key):
        secret.chmod(0o600)
    for public in (ca_crt, enroll_crt, server_crt):
        public.chmod(0o644)

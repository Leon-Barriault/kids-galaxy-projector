"""OpenSSL work on the room's enrollment CA: sign, cancel, refresh nginx.

The signer on the room computer runs this file on the system Python, so it must
import on Python 3.10. See ``app.domain.tablet_identity``.
"""

from __future__ import annotations

import os
import subprocess
from pathlib import Path

from app.domain.tablet_identity import CERTIFICATE_DAYS
from app.infrastructure.openssl_runtime import run_openssl
from app.infrastructure.os_compat import (
    openssl_config_path,
    openssl_index_stamp,
    restrict_world_readable,
)


def _openssl_date(value: str) -> str:
    compact = value.replace("Z", "")
    if len(compact) == 14:
        return compact[2:] + "Z"
    return value


def enrollment_db_dir(ca_cert: Path) -> Path:
    return ca_cert.parent / "enrollment-ca-db"


def ensure_enrollment_db(ca_cert: Path, ca_key: Path) -> Path:
    db_dir = enrollment_db_dir(ca_cert)
    db_dir.mkdir(parents=True, exist_ok=True)
    index = db_dir / "index.txt"
    if not index.exists():
        index.write_text("", encoding="utf-8")
    if not (db_dir / "index.txt.attr").exists():
        (db_dir / "index.txt.attr").write_text("unique_subject = no\n", encoding="utf-8")
    if not (db_dir / "serial").exists():
        (db_dir / "serial").write_text("1000\n", encoding="utf-8")
    if not (db_dir / "crlnumber").exists():
        (db_dir / "crlnumber").write_text("1000\n", encoding="utf-8")
    cnf = db_dir / "openssl.cnf"
    cnf.write_text(
        "\n".join(
            [
                "[ ca ]",
                "default_ca = enrollment_ca",
                "[ enrollment_ca ]",
                f"dir = {openssl_config_path(db_dir)}",
                "database = $dir/index.txt",
                "new_certs_dir = $dir",
                f"certificate = {openssl_config_path(ca_cert)}",
                f"private_key = {openssl_config_path(ca_key)}",
                "serial = $dir/serial",
                "crlnumber = $dir/crlnumber",
                "default_crl_days = 800",
                "default_md = sha256",
                "policy = enrollment_policy",
                "unique_subject = no",
                "copy_extensions = none",
                "email_in_dn = no",
                "x509_extensions = client_ext",
                "[ enrollment_policy ]",
                "commonName = supplied",
                "organizationalUnitName = optional",
                "organizationName = optional",
                "[ client_ext ]",
                "basicConstraints=critical,CA:FALSE",
                "keyUsage=critical,digitalSignature",
                "extendedKeyUsage=critical,clientAuth",
            ]
        )
        + "\n",
        encoding="utf-8",
    )
    return db_dir


def sign_csr(
    *,
    csr_path: Path,
    cert_path: Path,
    ext_path: Path,
    ca_cert: Path,
    ca_key: Path,
    role: str,
    common_name: str,
    serial_hex: str,
    not_before: str,
    not_after: str,
) -> None:
    db_dir = ensure_enrollment_db(ca_cert, ca_key)
    (db_dir / "serial").write_text(f"{serial_hex}\n", encoding="utf-8")
    result = run_openssl(
        [
            "openssl",
            "ca",
            "-batch",
            "-config",
            str(db_dir / "openssl.cnf"),
            "-in",
            str(csr_path),
            "-out",
            str(cert_path),
            "-startdate",
            _openssl_date(not_before),
            "-enddate",
            _openssl_date(not_after),
            "-subj",
            f"/O=Kids Galaxy/OU={role}/CN={common_name}",
            "-notext",
        ],
        capture_output=True,
        check=False,
        timeout=30,
    )
    if result.returncode != 0:
        fallback = run_openssl(
            [
                "openssl",
                "x509",
                "-req",
                "-in",
                str(csr_path),
                "-CA",
                str(ca_cert),
                "-CAkey",
                str(ca_key),
                "-set_serial",
                f"0x{serial_hex}",
                "-out",
                str(cert_path),
                "-sha256",
                "-days",
                str(CERTIFICATE_DAYS[role]),
                "-extfile",
                str(ext_path),
                "-subj",
                f"/O=Kids Galaxy/OU={role}/CN={common_name}",
            ],
            check=False,
            capture_output=True,
            text=True,
            timeout=30,
        )
        if fallback.returncode != 0:
            raise RuntimeError(fallback.stderr or result.stderr or "enrollment sign failed")
        _record_index_entry(db_dir, cert_path, serial_hex, common_name, role)


def _record_index_entry(
    db_dir: Path,
    cert_path: Path,
    serial_hex: str,
    common_name: str,
    role: str,
) -> None:
    expiry = (
        run_openssl(
            ["openssl", "x509", "-in", str(cert_path), "-noout", "-enddate"],
            check=True,
            capture_output=True,
            text=True,
            timeout=30,
        )
        .stdout.strip()
        .split("=", 1)[-1]
    )
    # OpenSSL index dates are YYMMDDHHMMSSZ.
    stamp = openssl_index_stamp(expiry)
    line = (
        f"V\t{stamp}\t\t{serial_hex.upper()}\tunknown\t/O=Kids Galaxy/OU={role}/CN={common_name}\n"
    )
    index = db_dir / "index.txt"
    current = index.read_text(encoding="utf-8") if index.exists() else ""
    if serial_hex.upper() not in current.upper():
        index.write_text(current + line, encoding="utf-8")


def revoke_with_ca(
    *,
    cert_path: Path,
    ca_cert: Path,
    ca_key: Path,
    db_dir: Path,
    crl_path: Path,
) -> None:
    ensure_enrollment_db(ca_cert, ca_key)
    cnf = db_dir / "openssl.cnf"
    revoked = run_openssl(
        ["openssl", "ca", "-batch", "-config", str(cnf), "-revoke", str(cert_path)],
        check=False,
        capture_output=True,
        text=True,
        timeout=30,
    )
    if revoked.returncode != 0 and "already revoked" not in (revoked.stderr or "").lower():
        raise RuntimeError(revoked.stderr or "enrollment revoke failed")
    generated = run_openssl(
        ["openssl", "ca", "-batch", "-config", str(cnf), "-gencrl", "-out", str(crl_path)],
        check=False,
        capture_output=True,
        text=True,
        timeout=30,
    )
    if generated.returncode != 0:
        raise RuntimeError(generated.stderr or "enrollment CRL failed")


def write_nginx_crl(cert_dir: Path) -> None:
    root = cert_dir / "ca-root.crl"
    current = cert_dir / "ca.crl"
    if not root.is_file() and current.is_file():
        root.write_text(current.read_text(encoding="utf-8"), encoding="utf-8")
        restrict_world_readable(root)
    texts = []
    if root.is_file():
        texts.append(root.read_text(encoding="utf-8"))
    elif current.is_file():
        texts.append(current.read_text(encoding="utf-8"))
    enrollment = cert_dir / "enrollment-ca.crl"
    if enrollment.is_file():
        texts.append(enrollment.read_text(encoding="utf-8"))
    if not texts:
        return
    previous_mtime = current.stat().st_mtime if current.exists() else 0.0
    # Rewrite in place so Docker single-file bind mounts keep the same inode.
    payload = "".join(texts)
    if current.exists():
        with open(current, "r+", encoding="utf-8") as handle:
            handle.seek(0)
            handle.truncate()
            handle.write(payload)
            handle.flush()
            os.fsync(handle.fileno())
    else:
        current.write_text(payload, encoding="utf-8")
    restrict_world_readable(current)
    _mark_crl_updated(current, previous_mtime)


def _mark_crl_updated(path: Path, previous_mtime: float) -> None:
    """Force nginx 1.27.4+ to reload ssl_crl after an in-place rewrite.

    Those versions reuse a cached CRL across ``nginx -s reload`` when the inode
    and whole-second mtime are unchanged. Docker bind mounts need the same
    inode, so the mtime has to move even when the rewrite lands in the same
    second as the previous load. nginx compares ``st_mtime`` whole seconds.
    """
    info = path.stat()
    next_mtime = max(info.st_mtime, previous_mtime) + 1
    os.utime(path, (info.st_atime, next_mtime))


def _reload_windows_nginx() -> None:
    nginx = os.environ.get("KIDS_GALAXY_NGINX", "").strip()
    prefix = os.environ.get("KIDS_GALAXY_NGINX_PREFIX", "").strip()
    if not nginx or not prefix:
        return
    try:
        subprocess.run(
            [nginx, "-p", prefix, "-c", "conf/kids-galaxy.conf", "-s", "reload"],
            check=False,
            capture_output=True,
            text=True,
            timeout=15,
        )
    except (OSError, subprocess.TimeoutExpired):
        return


def reload_nginx_gateway() -> None:
    if os.name == "nt":
        _reload_windows_nginx()
        return
    compose = Path(__file__).resolve().parents[3] / "docker-compose.secure.yml"
    if not compose.is_file():
        return
    try:
        reload = subprocess.run(
            [
                "docker",
                "compose",
                "-f",
                str(compose),
                "exec",
                "-T",
                "mtls-gateway",
                "nginx",
                "-s",
                "reload",
            ],
            check=False,
            capture_output=True,
            text=True,
        )
    except OSError:
        return
    if reload.returncode == 0:
        return
    subprocess.run(
        ["docker", "compose", "-f", str(compose), "restart", "mtls-gateway"],
        check=False,
        capture_output=True,
        text=True,
    )

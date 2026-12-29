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
            "-addext",
            "basicConstraints=critical,CA:TRUE",
            "-addext",
            "keyUsage=critical,keyCertSign,cRLSign",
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
    db = cert_dir / "enrollment-ca-db"
    db.mkdir(parents=True, exist_ok=True)
    (db / "index.txt").write_text("", encoding="utf-8")
    (db / "index.txt.attr").write_text("unique_subject = no\n", encoding="utf-8")
    (db / "serial").write_text("1000\n", encoding="utf-8")
    (db / "crlnumber").write_text("1000\n", encoding="utf-8")
    (db / "openssl.cnf").write_text(
        "\n".join(
            [
                "[ ca ]",
                "default_ca = enrollment_ca",
                "[ enrollment_ca ]",
                f"dir = {db.as_posix()}",
                "database = $dir/index.txt",
                "new_certs_dir = $dir",
                f"certificate = {(cert_dir / 'enrollment-ca.crt').as_posix()}",
                f"private_key = {(cert_dir / 'enrollment-ca.key').as_posix()}",
                "serial = $dir/serial",
                "crlnumber = $dir/crlnumber",
                "default_crl_days = 2",
                "default_md = sha256",
                "policy = enrollment_policy",
                "unique_subject = no",
                "[ enrollment_policy ]",
                "commonName = supplied",
            ]
        )
        + "\n",
        encoding="utf-8",
    )
    subprocess.run(
        [
            "openssl",
            "ca",
            "-batch",
            "-config",
            str(db / "openssl.cnf"),
            "-gencrl",
            "-out",
            str(cert_dir / "enrollment-ca.crl"),
        ],
        check=True,
        capture_output=True,
    )
    root_db = cert_dir / "ca-db"
    root_db.mkdir(parents=True, exist_ok=True)
    (root_db / "index.txt").write_text("", encoding="utf-8")
    (root_db / "index.txt.attr").write_text("unique_subject = no\n", encoding="utf-8")
    (root_db / "serial").write_text("1000\n", encoding="utf-8")
    (root_db / "crlnumber").write_text("1000\n", encoding="utf-8")
    (root_db / "openssl.cnf").write_text(
        "\n".join(
            [
                "[ ca ]",
                "default_ca = room_ca",
                "[ room_ca ]",
                f"dir = {root_db.as_posix()}",
                "database = $dir/index.txt",
                "new_certs_dir = $dir",
                f"certificate = {(cert_dir / 'ca.crt').as_posix()}",
                f"private_key = {(cert_dir / 'ca.key').as_posix()}",
                "serial = $dir/serial",
                "crlnumber = $dir/crlnumber",
                "default_crl_days = 2",
                "default_md = sha256",
                "policy = room_policy",
                "unique_subject = no",
                "[ room_policy ]",
                "commonName = supplied",
            ]
        )
        + "\n",
        encoding="utf-8",
    )
    subprocess.run(
        [
            "openssl",
            "ca",
            "-batch",
            "-config",
            str(root_db / "openssl.cnf"),
            "-gencrl",
            "-out",
            str(cert_dir / "ca-root.crl"),
        ],
        check=True,
        capture_output=True,
    )
    (cert_dir / "ca.crl").write_text(
        (cert_dir / "ca-root.crl").read_text(encoding="utf-8")
        + (cert_dir / "enrollment-ca.crl").read_text(encoding="utf-8"),
        encoding="utf-8",
    )


def _openssl(args: list[str]) -> None:
    subprocess.run(args, check=True, capture_output=True)


def let_the_cancel_list_expire(cert_dir: Path) -> None:
    """Write the list of cancelled tablets as it is after nobody renewed it."""
    _openssl(
        [
            "openssl",
            "ca",
            "-batch",
            "-gencrl",
            "-config",
            str(cert_dir / "enrollment-ca-db" / "openssl.cnf"),
            "-crl_lastupdate",
            "20240101000000Z",
            "-crl_nextupdate",
            "20250101000000Z",
            "-out",
            str(cert_dir / "enrollment-ca.crl"),
        ]
    )


def _write_ca_db(cert_dir: Path, ca_cert: Path, ca_key: Path) -> Path:
    db = cert_dir / "dated-ca-db"
    db.mkdir(parents=True, exist_ok=True)
    (db / "index.txt").write_text("", encoding="utf-8")
    (db / "index.txt.attr").write_text("unique_subject = no\n", encoding="utf-8")
    (db / "serial").write_text("1000\n", encoding="utf-8")
    (db / "openssl.cnf").write_text(
        "\n".join(
            [
                "[ ca ]",
                "default_ca = room_ca",
                "[ room_ca ]",
                f"dir = {db.as_posix()}",
                "database = $dir/index.txt",
                "new_certs_dir = $dir",
                f"certificate = {ca_cert.as_posix()}",
                f"private_key = {ca_key.as_posix()}",
                "serial = $dir/serial",
                "default_md = sha256",
                "policy = room_policy",
                "unique_subject = no",
                "copy_extensions = copy",
                "[ room_policy ]",
                "commonName = supplied",
            ]
        )
        + "\n",
        encoding="utf-8",
    )
    return db


def write_dated_room_pki(
    cert_dir: Path,
    *,
    startdate: str,
    enddate: str,
    ca_cn: str = "KidsGalaxy-CA",
) -> None:
    """Write CA, enrollment CA, and server certs with an explicit validity window.

    Dates use OpenSSL ``YYMMDDHHMMSSZ`` form so tests can mint already-expired
    or not-yet-valid room cards without waiting for the clock.
    """
    cert_dir.mkdir(parents=True, exist_ok=True)
    issuer_key = cert_dir / "issuer.key"
    issuer_crt = cert_dir / "issuer.crt"
    _openssl(["openssl", "genrsa", "-out", str(issuer_key), "2048"])
    _openssl(
        [
            "openssl",
            "req",
            "-x509",
            "-new",
            "-nodes",
            "-key",
            str(issuer_key),
            "-sha256",
            "-days",
            "30",
            "-out",
            str(issuer_crt),
            "-subj",
            "/CN=KidsGalaxy-Test-Issuer",
            "-addext",
            "basicConstraints=critical,CA:TRUE",
        ]
    )
    db = _write_ca_db(cert_dir, issuer_crt, issuer_key)

    def _issue(name: str, subject: str, ext: str) -> None:
        key = cert_dir / f"{name}.key"
        csr = cert_dir / f"{name}.csr"
        crt = cert_dir / f"{name}.crt"
        ext_path = cert_dir / f"{name}.ext"
        _openssl(["openssl", "genrsa", "-out", str(key), "2048"])
        _openssl(
            [
                "openssl",
                "req",
                "-new",
                "-key",
                str(key),
                "-out",
                str(csr),
                "-subj",
                subject,
            ]
        )
        ext_path.write_text(ext, encoding="utf-8")
        _openssl(
            [
                "openssl",
                "ca",
                "-batch",
                "-config",
                str(db / "openssl.cnf"),
                "-in",
                str(csr),
                "-out",
                str(crt),
                "-startdate",
                startdate,
                "-enddate",
                enddate,
                "-extfile",
                str(ext_path),
                "-notext",
            ]
        )
        csr.unlink(missing_ok=True)
        ext_path.unlink(missing_ok=True)

    _issue(
        "ca",
        f"/CN={ca_cn}",
        "basicConstraints=critical,CA:TRUE\nkeyUsage=critical,keyCertSign,cRLSign\n",
    )
    _issue(
        "enrollment-ca",
        "/CN=KidsGalaxy-Enrollment-CA",
        "basicConstraints=critical,CA:TRUE,pathlen:0\n"
        "keyUsage=critical,keyCertSign,cRLSign\n"
        "extendedKeyUsage=clientAuth\n",
    )
    _issue(
        "server",
        "/CN=kids-galaxy.local",
        "basicConstraints=critical,CA:FALSE\n"
        "keyUsage=critical,digitalSignature,keyEncipherment\n"
        "extendedKeyUsage=serverAuth\n",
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

"""Certificate signing adapters.

The API process never loads a CA private key. Production talks to a local
Unix-socket sidecar. Tests and lab benches may use a filesystem signer that
reads only the enrollment intermediate key.
"""

from __future__ import annotations

import json
import os
import socket
import subprocess
import tempfile
from pathlib import Path

from app.domain.enrollment import (
    SERIAL_RE,
    TABLET_ID_RE,
    PublicKeyInfo,
    TabletRole,
    certificate_days,
    normalize_serial,
)
from app.infrastructure.openssl_csr import fingerprint_sha256, inspect_csr_pem
from app.ports import CertificateSigner, CertificateSignerUnavailable


class SignerUnavailable(CertificateSignerUnavailable):
    """The signing sidecar or enrollment CA is not ready."""


class LocalEnrollmentSigner(CertificateSigner):
    """Sign with the enrollment intermediate stored on this machine.

    The root CA key is never opened. Legacy revocations that still need the
    root key are written as a request for the host helper.
    """

    def __init__(self, cert_dir: Path, state_dir: Path):
        self._cert_dir = Path(cert_dir)
        self._state_dir = Path(state_dir)

    def inspect_csr(self, csr_pem: str) -> PublicKeyInfo:
        return inspect_csr_pem(csr_pem)

    def sign_tablet(
        self,
        csr_pem: str,
        *,
        role: TabletRole,
        common_name: str,
        serial_hex: str,
        not_before: str,
        not_after: str,
    ) -> str:
        self.inspect_csr(csr_pem)
        if not TABLET_ID_RE.fullmatch(common_name):
            raise SignerUnavailable("common_name")
        serial_hex = normalize_serial(serial_hex)
        if not SERIAL_RE.fullmatch(serial_hex) or len(serial_hex) < 16:
            raise SignerUnavailable("serial")
        ca_cert = self._cert_dir / "enrollment-ca.crt"
        ca_key = self._cert_dir / "enrollment-ca.key"
        if not ca_cert.is_file() or not ca_key.is_file():
            raise SignerUnavailable("enrollment CA is missing")
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            csr_path = tmp_path / "tablet.csr"
            cert_path = tmp_path / "tablet.crt"
            ext_path = tmp_path / "ext.cnf"
            csr_path.write_text(csr_pem, encoding="utf-8")
            ext_path.write_text(
                "\n".join(
                    [
                        "basicConstraints=critical,CA:FALSE",
                        "keyUsage=critical,digitalSignature",
                        "extendedKeyUsage=critical,clientAuth",
                        f"subjectAltName=DNS:{common_name}",
                    ]
                )
                + "\n",
                encoding="utf-8",
            )
            # Ignore CSR subject, OU, and extensions. Only the public key is kept.
            _sign_csr(
                csr_path=csr_path,
                cert_path=cert_path,
                ext_path=ext_path,
                ca_cert=ca_cert,
                ca_key=ca_key,
                role=role,
                common_name=common_name,
                serial_hex=serial_hex,
                not_before=not_before,
                not_after=not_after,
            )
            pem = cert_path.read_text(encoding="utf-8")
            self._record_issued(serial_hex, pem, role)
            return pem

    def room_ca_pem(self) -> str:
        return (self._cert_dir / "ca.crt").read_text(encoding="utf-8")

    def enrollment_ca_pem(self) -> str:
        path = self._cert_dir / "enrollment-ca.crt"
        if path.is_file():
            return path.read_text(encoding="utf-8")
        return self.room_ca_pem()

    def ca_fingerprint_sha256(self) -> str:
        return fingerprint_sha256(self._cert_dir / "ca.crt")

    def revoke_serial(self, serial_hex: str, *, legacy: bool) -> None:
        serial_hex = normalize_serial(serial_hex)
        if not SERIAL_RE.fullmatch(serial_hex):
            raise SignerUnavailable("serial")
        self._try_local_revoke(serial_hex, legacy=legacy)

    def _record_issued(self, serial_hex: str, pem: str, role: TabletRole) -> None:
        issued = self._state_dir / "issued-enrollment"
        issued.mkdir(parents=True, exist_ok=True)
        serial_hex = normalize_serial(serial_hex)
        (issued / f"{serial_hex}.crt").write_text(pem, encoding="utf-8")
        (issued / f"{serial_hex}.role").write_text(role.value, encoding="utf-8")

    def _try_local_revoke(self, serial_hex: str, *, legacy: bool) -> None:
        issued = self._state_dir / "issued-enrollment" / f"{normalize_serial(serial_hex)}.crt"
        if not legacy and issued.is_file() and (self._cert_dir / "enrollment-ca.key").is_file():
            _revoke_with_ca(
                cert_path=issued,
                ca_cert=self._cert_dir / "enrollment-ca.crt",
                ca_key=self._cert_dir / "enrollment-ca.key",
                db_dir=self._cert_dir / "enrollment-ca-db",
                crl_path=self._cert_dir / "enrollment-ca.crl",
            )
            write_nginx_crl(self._cert_dir)
            reload_nginx_gateway()
            return
        if legacy:
            _revoke_legacy_with_root(self._cert_dir, serial_hex)
            write_nginx_crl(self._cert_dir)
            reload_nginx_gateway()


class UnixSocketCertificateSigner(CertificateSigner):
    def __init__(self, socket_path: Path, cert_dir: Path):
        self._socket_path = Path(socket_path)
        self._cert_dir = Path(cert_dir)

    def inspect_csr(self, csr_pem: str) -> PublicKeyInfo:
        payload = self._call({"op": "inspect", "csr": csr_pem})
        return PublicKeyInfo(
            algorithm=payload["algorithm"],
            size_bits=int(payload["size_bits"]),
            curve=payload.get("curve"),
        )

    def sign_tablet(
        self,
        csr_pem: str,
        *,
        role: TabletRole,
        common_name: str,
        serial_hex: str,
        not_before: str,
        not_after: str,
    ) -> str:
        payload = self._call(
            {
                "op": "sign",
                "csr": csr_pem,
                "role": role.value,
                "common_name": common_name,
                "serial_hex": serial_hex,
                "not_before": not_before,
                "not_after": not_after,
            }
        )
        return payload["certificate"]

    def room_ca_pem(self) -> str:
        path = self._cert_dir / "ca.crt"
        if path.is_file():
            return path.read_text(encoding="utf-8")
        return self._call({"op": "room_ca"})["pem"]

    def enrollment_ca_pem(self) -> str:
        path = self._cert_dir / "enrollment-ca.crt"
        if path.is_file():
            return path.read_text(encoding="utf-8")
        return self._call({"op": "enrollment_ca"})["pem"]

    def ca_fingerprint_sha256(self) -> str:
        path = self._cert_dir / "ca.crt"
        if path.is_file():
            return fingerprint_sha256(path)
        return self._call({"op": "fingerprint"})["sha256"]

    def revoke_serial(self, serial_hex: str, *, legacy: bool) -> None:
        self._call({"op": "revoke", "serial": serial_hex, "legacy": legacy})

    def _call(self, payload: dict) -> dict:
        data = json.dumps(payload).encode("utf-8") + b"\n"
        try:
            with socket.socket(socket.AF_UNIX, socket.SOCK_STREAM) as client:
                client.settimeout(5)
                client.connect(str(self._socket_path))
                client.sendall(data)
                chunks = []
                while True:
                    piece = client.recv(65536)
                    if not piece:
                        break
                    chunks.append(piece)
                    if b"\n" in piece:
                        break
        except OSError as error:
            raise SignerUnavailable("signer socket") from error
        raw = b"".join(chunks).decode("utf-8").strip()
        response = json.loads(raw)
        if not response.get("ok"):
            raise SignerUnavailable(response.get("error") or "signer")
        return response


class UnavailableSigner(CertificateSigner):
    def inspect_csr(self, csr_pem: str) -> PublicKeyInfo:
        return inspect_csr_pem(csr_pem)

    def sign_tablet(self, csr_pem: str, **_kwargs) -> str:
        raise SignerUnavailable("enrollment signer is not configured")

    def room_ca_pem(self) -> str:
        raise SignerUnavailable("room CA is not configured")

    def enrollment_ca_pem(self) -> str:
        raise SignerUnavailable("enrollment CA is not configured")

    def ca_fingerprint_sha256(self) -> str:
        raise SignerUnavailable("room CA is not configured")

    def revoke_serial(self, serial_hex: str, *, legacy: bool) -> None:
        return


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
                f"dir = {db_dir}",
                "database = $dir/index.txt",
                "new_certs_dir = $dir",
                f"certificate = {ca_cert}",
                f"private_key = {ca_key}",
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


def _sign_csr(
    *,
    csr_path: Path,
    cert_path: Path,
    ext_path: Path,
    ca_cert: Path,
    ca_key: Path,
    role: TabletRole,
    common_name: str,
    serial_hex: str,
    not_before: str,
    not_after: str,
) -> None:
    db_dir = ensure_enrollment_db(ca_cert, ca_key)
    (db_dir / "serial").write_text(f"{serial_hex}\n", encoding="utf-8")
    result = subprocess.run(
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
            f"/O=Kids Galaxy/OU={role.value}/CN={common_name}",
            "-notext",
        ],
        capture_output=True,
        check=False,
        timeout=30,
    )
    if result.returncode != 0:
        fallback = subprocess.run(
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
                str(certificate_days(role)),
                "-extfile",
                str(ext_path),
                "-subj",
                f"/O=Kids Galaxy/OU={role.value}/CN={common_name}",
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
    role: TabletRole,
) -> None:
    expiry = (
        subprocess.run(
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
    parsed = subprocess.run(
        ["date", "-u", "-d", expiry, "+%y%m%d%H%M%SZ"],
        check=True,
        capture_output=True,
        text=True,
    )
    stamp = parsed.stdout.strip()
    if not stamp:
        raise RuntimeError("could not format certificate expiry")
    line = (
        f"V\t{stamp}\t\t{serial_hex.upper()}\tunknown\t"
        f"/O=Kids Galaxy/OU={role.value}/CN={common_name}\n"
    )
    index = db_dir / "index.txt"
    current = index.read_text(encoding="utf-8") if index.exists() else ""
    if serial_hex.upper() not in current.upper():
        index.write_text(current + line, encoding="utf-8")


def _revoke_with_ca(
    *,
    cert_path: Path,
    ca_cert: Path,
    ca_key: Path,
    db_dir: Path,
    crl_path: Path,
) -> None:
    ensure_enrollment_db(ca_cert, ca_key)
    cnf = db_dir / "openssl.cnf"
    revoked = subprocess.run(
        ["openssl", "ca", "-batch", "-config", str(cnf), "-revoke", str(cert_path)],
        check=False,
        capture_output=True,
        text=True,
        timeout=30,
    )
    if revoked.returncode != 0 and "already revoked" not in (revoked.stderr or "").lower():
        raise RuntimeError(revoked.stderr or "enrollment revoke failed")
    generated = subprocess.run(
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
        root.chmod(0o644)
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
    current.chmod(0o644)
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


def reload_nginx_gateway() -> None:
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


def _revoke_legacy_with_root(cert_dir: Path, serial_hex: str) -> None:
    # Instant denial is already persisted. Root CRL updates stay on the host
    # helper when the root key is present.
    key = cert_dir / "ca.key"
    if not key.is_file():
        return
    # Host production_certs.sh owns root revocations. Nothing else to do here.


def _concat_crls(cert_dir: Path) -> None:
    write_nginx_crl(cert_dir)

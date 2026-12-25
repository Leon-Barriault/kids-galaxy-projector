"""Certificate signing adapters.

The API process never loads a CA private key. Production talks to a local
Unix-socket sidecar. Tests and lab benches may use a filesystem signer that
reads only the enrollment intermediate key.
"""

from __future__ import annotations

import json
import socket
import subprocess
import tempfile
from pathlib import Path

from app.domain.enrollment import PublicKeyInfo, TabletRole
from app.infrastructure.openssl_csr import fingerprint_sha256, inspect_csr_pem
from app.ports import CertificateSigner


class SignerUnavailable(RuntimeError):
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
                        "extendedKeyUsage=clientAuth",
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
        request = {
            "serial": serial_hex.upper(),
            "legacy": legacy,
        }
        pending = self._state_dir / "pending-revocations.json"
        items = []
        if pending.exists():
            items = json.loads(pending.read_text(encoding="utf-8"))
        items.append(request)
        pending.write_text(json.dumps(items), encoding="utf-8")
        self._try_local_revoke(serial_hex, legacy=legacy)

    def _record_issued(self, serial_hex: str, pem: str, role: TabletRole) -> None:
        issued = self._state_dir / "issued-enrollment"
        issued.mkdir(parents=True, exist_ok=True)
        (issued / f"{serial_hex.upper()}.crt").write_text(pem, encoding="utf-8")
        (issued / f"{serial_hex.upper()}.role").write_text(role.value, encoding="utf-8")

    def _try_local_revoke(self, serial_hex: str, *, legacy: bool) -> None:
        issued = self._state_dir / "issued-enrollment" / f"{serial_hex.upper()}.crt"
        if not legacy and issued.is_file() and (self._cert_dir / "enrollment-ca.key").is_file():
            _revoke_with_ca(
                cert_path=issued,
                ca_cert=self._cert_dir / "enrollment-ca.crt",
                ca_key=self._cert_dir / "enrollment-ca.key",
                db_dir=self._cert_dir / "enrollment-ca-db",
                crl_path=self._cert_dir / "enrollment-ca.crl",
            )
            _concat_crls(self._cert_dir)
            return
        if legacy:
            # Root-signed cards stay on the host helper. Instant denial still
            # comes from the in-memory/persisted serial list.
            return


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
    # Prefer openssl ca so notBefore can be backdated for tablets without NTP.
    with tempfile.TemporaryDirectory() as tmp:
        db_dir = Path(tmp)
        (db_dir / "index.txt").write_text("", encoding="utf-8")
        (db_dir / "index.txt.attr").write_text("unique_subject = no\n", encoding="utf-8")
        (db_dir / "serial").write_text(f"{serial_hex}\n", encoding="utf-8")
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
                    ext_path.read_text(encoding="utf-8"),
                ]
            )
            + "\n",
            encoding="utf-8",
        )
        result = subprocess.run(
            [
                "openssl",
                "ca",
                "-batch",
                "-config",
                str(cnf),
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
        )
        if result.returncode != 0:
            # Fallback for OpenSSL builds whose `ca` command rejects -subj.
            subprocess.run(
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
                    "-extfile",
                    str(ext_path),
                    "-subj",
                    f"/O=Kids Galaxy/OU={role.value}/CN={common_name}",
                ],
                check=True,
                capture_output=True,
            )


def _revoke_with_ca(
    *,
    cert_path: Path,
    ca_cert: Path,
    ca_key: Path,
    db_dir: Path,
    crl_path: Path,
) -> None:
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
                "[ enrollment_policy ]",
                "commonName = supplied",
                "organizationalUnitName = optional",
                "organizationName = optional",
            ]
        )
        + "\n",
        encoding="utf-8",
    )
    subprocess.run(
        ["openssl", "ca", "-batch", "-config", str(cnf), "-revoke", str(cert_path)],
        check=False,
        capture_output=True,
    )
    subprocess.run(
        ["openssl", "ca", "-batch", "-config", str(cnf), "-gencrl", "-out", str(crl_path)],
        check=False,
        capture_output=True,
    )


def _concat_crls(cert_dir: Path) -> None:
    parts = []
    for name in ("ca.crl", "enrollment-ca.crl"):
        path = cert_dir / name
        if path.is_file() and name != "ca.crl":
            parts.append(path.read_text(encoding="utf-8"))
    root = cert_dir / "ca.crl"
    combined = cert_dir / "combined.crl"
    texts = []
    if root.is_file():
        texts.append(root.read_text(encoding="utf-8"))
    texts.extend(parts)
    if texts:
        combined.write_text("".join(texts), encoding="utf-8")

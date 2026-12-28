"""Certificate signing adapters.

The API process never loads a CA private key. Production talks to a local
Unix-socket sidecar. Tests and lab benches may use a filesystem signer that
reads only the enrollment intermediate key.
"""

from __future__ import annotations

import json
import socket
import tempfile
from pathlib import Path

from app.domain.enrollment import TabletRole
from app.domain.tablet_identity import (
    SERIAL_RE,
    TABLET_ID_RE,
    PublicKeyInfo,
    normalize_serial,
)
from app.infrastructure.enrollment_ca import (
    reload_nginx_gateway,
    revoke_with_ca,
    sign_csr,
    write_nginx_crl,
)
from app.infrastructure.openssl_csr import fingerprint_sha256, inspect_csr_pem
from app.ports import CertificateSigner, CertificateSignerUnavailable

PING_SECONDS = 3
# Below the tablet's own 20 s, above a slow `docker compose exec` on a small PC.
CALL_SECONDS = 15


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

    def ensure_ready(self) -> None:
        if not (self._cert_dir / "enrollment-ca.key").is_file():
            raise SignerUnavailable("enrollment CA is missing")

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
            sign_csr(
                csr_path=csr_path,
                cert_path=cert_path,
                ext_path=ext_path,
                ca_cert=ca_cert,
                ca_key=ca_key,
                role=role.value,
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
            revoke_with_ca(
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
            # Only production_certs.sh may use the root key. The serial is
            # already refused by the API; the root cancel list stays as it is.
            write_nginx_crl(self._cert_dir)
            reload_nginx_gateway()


class UnixSocketCertificateSigner(CertificateSigner):
    def __init__(self, socket_path: Path, cert_dir: Path):
        self._socket_path = Path(socket_path)
        self._cert_dir = Path(cert_dir)

    def ensure_ready(self) -> None:
        try:
            self._call({"op": "ping"}, seconds=PING_SECONDS)
        except SignerUnavailable as error:
            # A signer started before "ping" existed answers "unknown".
            if str(error) != "unknown":
                raise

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

    def _call(self, payload: dict, seconds: float = CALL_SECONDS) -> dict:
        data = json.dumps(payload).encode("utf-8") + b"\n"
        try:
            with socket.socket(socket.AF_UNIX, socket.SOCK_STREAM) as client:
                client.settimeout(seconds)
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
        try:
            response = json.loads(b"".join(chunks))
        except ValueError as error:
            raise SignerUnavailable("signer answer") from error
        if not isinstance(response, dict) or not response.get("ok"):
            reason = response.get("error") if isinstance(response, dict) else None
            raise SignerUnavailable(reason or "signer")
        return response


class UnavailableSigner(CertificateSigner):
    def ensure_ready(self) -> None:
        raise SignerUnavailable("enrollment signer is not configured")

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

#!/usr/bin/env python3
"""Minimal Unix-socket enrollment signer.

This process holds the enrollment intermediate key. It never loads the root
CA private key. FastAPI talks to it over a restricted local socket.
"""

from __future__ import annotations

import argparse
import json
import os
import socket
import stat
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "pi-server"))

from app.domain.enrollment import (  # noqa: E402
    SERIAL_RE,
    TABLET_ID_RE,
    TabletRole,
    normalize_serial,
)
from app.infrastructure.certificate_signer import (  # noqa: E402
    _revoke_with_ca,
    _sign_csr,
    reload_nginx_gateway,
    write_nginx_crl,
)
from app.infrastructure.openssl_csr import fingerprint_sha256, inspect_csr_pem  # noqa: E402

MAX_REQUEST_BYTES = 16 * 1024
SOCKET_TIMEOUT_SECONDS = 5


def _reply(ok: bool, **payload: object) -> bytes:
    body = {"ok": ok, **payload}
    return (json.dumps(body) + "\n").encode("utf-8")


class EnrollmentSigner:
    def __init__(self, cert_dir: Path, state_dir: Path):
        self.cert_dir = cert_dir
        self.state_dir = state_dir

    def handle(self, request: dict) -> bytes:
        op = request.get("op")
        try:
            if op == "inspect":
                info = inspect_csr_pem(request.get("csr") or "")
                return _reply(
                    True,
                    algorithm=info.algorithm,
                    size_bits=info.size_bits,
                    curve=info.curve,
                )
            if op == "sign":
                pem = self._sign(request)
                return _reply(True, certificate=pem)
            if op == "room_ca":
                return _reply(True, pem=(self.cert_dir / "ca.crt").read_text(encoding="utf-8"))
            if op == "enrollment_ca":
                return _reply(
                    True,
                    pem=(self.cert_dir / "enrollment-ca.crt").read_text(encoding="utf-8"),
                )
            if op == "fingerprint":
                return _reply(True, sha256=fingerprint_sha256(self.cert_dir / "ca.crt"))
            if op == "revoke":
                self._revoke(request.get("serial") or "", bool(request.get("legacy")))
                return _reply(True)
        except Exception as error:  # noqa: BLE001 - sidecar must stay up
            return _reply(False, error=str(error))
        return _reply(False, error="unknown")

    def _sign(self, request: dict) -> str:
        csr_pem = request.get("csr") or ""
        inspect_csr_pem(csr_pem)
        role = TabletRole(request["role"])
        common_name = str(request.get("common_name") or "")
        serial_hex = normalize_serial(str(request.get("serial_hex") or ""))
        if not TABLET_ID_RE.fullmatch(common_name):
            raise ValueError("common_name")
        if not SERIAL_RE.fullmatch(serial_hex) or len(serial_hex) < 16:
            raise ValueError("serial")
        ca_cert = self.cert_dir / "enrollment-ca.crt"
        ca_key = self.cert_dir / "enrollment-ca.key"
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            csr_path = tmp_path / "tablet.csr"
            cert_path = tmp_path / "tablet.crt"
            ext_path = tmp_path / "ext.cnf"
            csr_path.write_text(csr_pem, encoding="utf-8")
            ext_path.write_text(
                "basicConstraints=critical,CA:FALSE\n"
                "keyUsage=critical,digitalSignature\n"
                "extendedKeyUsage=critical,clientAuth\n",
                encoding="utf-8",
            )
            _sign_csr(
                csr_path=csr_path,
                cert_path=cert_path,
                ext_path=ext_path,
                ca_cert=ca_cert,
                ca_key=ca_key,
                role=role,
                common_name=common_name,
                serial_hex=serial_hex,
                not_before=request.get("not_before") or "",
                not_after=request.get("not_after") or "",
            )
            pem = cert_path.read_text(encoding="utf-8")
        issued = self.state_dir / "issued-enrollment"
        issued.mkdir(parents=True, exist_ok=True)
        (issued / f"{serial_hex}.crt").write_text(pem, encoding="utf-8")
        return pem

    def _revoke(self, serial: str, legacy: bool) -> None:
        serial = normalize_serial(serial)
        if not SERIAL_RE.fullmatch(serial):
            raise ValueError("serial")
        issued = self.state_dir / "issued-enrollment" / f"{serial}.crt"
        if not legacy:
            if not issued.is_file():
                raise ValueError("unknown serial")
            _revoke_with_ca(
                cert_path=issued,
                ca_cert=self.cert_dir / "enrollment-ca.crt",
                ca_key=self.cert_dir / "enrollment-ca.key",
                db_dir=self.cert_dir / "enrollment-ca-db",
                crl_path=self.cert_dir / "enrollment-ca.crl",
            )
        write_nginx_crl(self.cert_dir)
        reload_nginx_gateway()


def serve(socket_path: Path, cert_dir: Path, state_dir: Path) -> None:
    if socket_path.exists():
        socket_path.unlink()
    socket_path.parent.mkdir(parents=True, exist_ok=True)
    signer = EnrollmentSigner(cert_dir, state_dir)
    server = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
    server.bind(str(socket_path))
    os.chmod(socket_path, stat.S_IRUSR | stat.S_IWUSR | stat.S_IRGRP | stat.S_IWGRP)
    server.listen(8)
    server.settimeout(None)
    while True:
        conn, _ = server.accept()
        conn.settimeout(SOCKET_TIMEOUT_SECONDS)
        with conn:
            data = b""
            while b"\n" not in data:
                if len(data) >= MAX_REQUEST_BYTES:
                    conn.sendall(_reply(False, error="too_large"))
                    data = b""
                    break
                piece = conn.recv(min(4096, MAX_REQUEST_BYTES - len(data)))
                if not piece:
                    break
                data += piece
            if not data:
                continue
            try:
                request = json.loads(data.decode("utf-8"))
            except json.JSONDecodeError:
                conn.sendall(_reply(False, error="json"))
                continue
            conn.sendall(signer.handle(request))


def main() -> None:
    parser = argparse.ArgumentParser(description="Kids Galaxy enrollment signer")
    parser.add_argument("--socket", required=True)
    parser.add_argument("--cert-dir", required=True)
    parser.add_argument("--state-dir", required=True)
    args = parser.parse_args()
    serve(Path(args.socket), Path(args.cert_dir), Path(args.state_dir))


if __name__ == "__main__":
    main()

#!/usr/bin/env python3
"""Minimal Unix-socket enrollment signer.

This process holds the enrollment intermediate key. It never loads the root
CA private key. FastAPI talks to it over a restricted local socket.

It runs on the room computer's own Python, which is 3.10 on Ubuntu 22.04. Import
only modules that work there: see pi-server/app/domain/tablet_identity.py.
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

from app.domain.tablet_identity import (  # noqa: E402
    CERTIFICATE_DAYS,
    SERIAL_RE,
    TABLET_ID_RE,
    normalize_serial,
)
from app.infrastructure.enrollment_ca import (  # noqa: E402
    reload_nginx_gateway,
    revoke_with_ca,
    sign_csr,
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
            if op == "ping":
                for name in ("enrollment-ca.crt", "enrollment-ca.key"):
                    with open(self.cert_dir / name, encoding="utf-8"):
                        pass
                return _reply(True)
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
        role = str(request.get("role") or "")
        if role not in CERTIFICATE_DAYS:
            raise ValueError("role")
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
            sign_csr(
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
            revoke_with_ca(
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
    server.listen(64)
    server.settimeout(None)
    while True:
        conn, _ = server.accept()
        with conn:
            try:
                _answer(conn, signer)
            except OSError as error:
                # A client that stays silent, or hangs up before the answer.
                # One bad conversation must not take the signer from the room.
                print(f"signer: lost a client ({error!r})", file=sys.stderr, flush=True)


def _answer(conn: socket.socket, signer: EnrollmentSigner) -> None:
    conn.settimeout(SOCKET_TIMEOUT_SECONDS)
    data = b""
    while b"\n" not in data:
        if len(data) >= MAX_REQUEST_BYTES:
            conn.sendall(_reply(False, error="too_large"))
            return
        piece = conn.recv(min(4096, MAX_REQUEST_BYTES - len(data)))
        if not piece:
            break
        data += piece
    if not data:
        return
    try:
        request = json.loads(data.decode("utf-8"))
    except ValueError:
        request = None
    if not isinstance(request, dict):
        conn.sendall(_reply(False, error="json"))
        return
    conn.sendall(signer.handle(request))


def is_answering(socket_path: Path) -> bool:
    """Whether a signer is running behind this socket and can read its key."""
    try:
        with socket.socket(socket.AF_UNIX, socket.SOCK_STREAM) as client:
            client.settimeout(SOCKET_TIMEOUT_SECONDS)
            client.connect(str(socket_path))
            client.sendall(b'{"op": "ping"}\n')
            with client.makefile("rb") as reply:
                return json.loads(reply.readline()).get("ok") is True
    except (OSError, ValueError):
        return False


def main() -> None:
    parser = argparse.ArgumentParser(description="Kids Galaxy enrollment signer")
    parser.add_argument("--socket", required=True, type=Path)
    parser.add_argument("--cert-dir", type=Path)
    parser.add_argument("--state-dir", type=Path)
    parser.add_argument(
        "--check",
        action="store_true",
        help="ask the running signer if it is ready, then exit with 0 or 1",
    )
    args = parser.parse_args()
    if args.check:
        raise SystemExit(0 if is_answering(args.socket) else 1)
    if args.cert_dir is None or args.state_dir is None:
        parser.error("--cert-dir and --state-dir are required to run the signer")
    serve(args.socket, args.cert_dir, args.state_dir)


if __name__ == "__main__":
    main()

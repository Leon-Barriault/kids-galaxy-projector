"""Inspect certificate requests with the system OpenSSL binary."""

from __future__ import annotations

import base64
import hashlib
import subprocess
from pathlib import Path

from app.domain.tablet_identity import MAX_CSR_BYTES, PublicKeyInfo
from app.infrastructure.openssl_runtime import run_openssl


class CsrInspectionError(ValueError):
    """The request is missing, oversized, or failed proof-of-possession."""


def inspect_csr_pem(csr_pem: str) -> PublicKeyInfo:
    encoded = csr_pem.encode("utf-8")
    if not encoded or len(encoded) > MAX_CSR_BYTES:
        raise CsrInspectionError("csr_size")
    try:
        verify = run_openssl(
            ["openssl", "req", "-verify", "-noout"],
            input=encoded,
            capture_output=True,
            check=False,
            timeout=30,
        )
    except (OSError, subprocess.TimeoutExpired) as error:
        raise CsrInspectionError("openssl") from error
    if verify.returncode != 0:
        raise CsrInspectionError("csr_pop")

    pubkey = run_openssl(
        ["openssl", "req", "-noout", "-pubkey"],
        input=encoded,
        capture_output=True,
        check=False,
        timeout=30,
    )
    if pubkey.returncode != 0 or not pubkey.stdout:
        raise CsrInspectionError("csr_parse")
    text = run_openssl(
        ["openssl", "pkey", "-pubin", "-text", "-noout"],
        input=pubkey.stdout,
        capture_output=True,
        check=False,
        timeout=30,
    )
    if text.returncode != 0:
        raise CsrInspectionError("csr_parse")
    body = text.stdout.decode("utf-8", errors="replace")
    algorithm = ""
    size_bits = 0
    curve = None
    for line in body.splitlines():
        stripped = line.strip()
        if stripped.startswith("Public-Key:"):
            digits = "".join(char for char in stripped if char.isdigit())
            size_bits = int(digits) if digits else 0
        elif stripped.startswith("ASN1 OID:") or stripped.startswith("NIST CURVE:"):
            curve = stripped.split(":", 1)[1].strip()
        elif "Public Key Algorithm:" in stripped:
            algorithm = stripped.split(":", 1)[1].strip()
    if curve:
        return PublicKeyInfo(algorithm="EC", size_bits=size_bits or 256, curve=curve)
    if algorithm in {"rsaEncryption", "RSA"} or size_bits >= 2048:
        return PublicKeyInfo(algorithm="RSA", size_bits=size_bits, curve=None)
    raise CsrInspectionError("csr_key")


def pem_to_der(pem: str) -> bytes:
    lines = [
        line.strip() for line in pem.splitlines() if line.strip() and not line.startswith("-----")
    ]
    return base64.b64decode("".join(lines))


def fingerprint_sha256(cert_path: Path) -> str:
    return hashlib.sha256(pem_to_der(cert_path.read_text(encoding="utf-8"))).hexdigest()


def fingerprint_sha256_pem(pem: str) -> str:
    return hashlib.sha256(pem_to_der(pem)).hexdigest()

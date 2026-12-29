"""Read notBefore/notAfter from PEM certificates with OpenSSL."""

from __future__ import annotations

import subprocess
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path

from app.domain.certificate_validity import (
    CertificateValidity,
    validity_at,
    worst_status,
)
from app.infrastructure.openssl_runtime import run_openssl


@dataclass(frozen=True)
class CertificateValidityReport:
    status: CertificateValidity
    not_valid_before_utc: datetime | None = None
    not_valid_after_utc: datetime | None = None


def inspect_certificate_validity(
    cert_path: Path,
    *,
    now: datetime | None = None,
) -> CertificateValidityReport:
    path = Path(cert_path)
    if not path.is_file():
        return CertificateValidityReport(CertificateValidity.MISSING)
    try:
        printed = run_openssl(
            [
                "openssl",
                "x509",
                "-in",
                str(path),
                "-noout",
                "-startdate",
                "-enddate",
                "-dateopt",
                "iso_8601",
            ],
            check=False,
            capture_output=True,
            text=True,
            timeout=30,
        )
    except (OSError, subprocess.TimeoutExpired):
        return CertificateValidityReport(CertificateValidity.INVALID)
    if printed.returncode != 0:
        return CertificateValidityReport(CertificateValidity.INVALID)
    dates = _parse_openssl_dates(printed.stdout)
    if dates is None:
        return CertificateValidityReport(CertificateValidity.INVALID)
    not_before, not_after = dates
    status = validity_at(
        not_valid_before_utc=not_before,
        not_valid_after_utc=not_after,
        now=now or datetime.now(UTC),
    )
    return CertificateValidityReport(status, not_before, not_after)


def inspect_room_certificates(
    cert_dir: Path,
    *,
    now: datetime | None = None,
) -> CertificateValidityReport:
    """CA and enrollment CA are required. The server card is checked when present."""
    root = Path(cert_dir)
    reports = [
        inspect_certificate_validity(root / "ca.crt", now=now),
        inspect_certificate_validity(root / "enrollment-ca.crt", now=now),
    ]
    server = root / "server.crt"
    if server.is_file():
        reports.append(inspect_certificate_validity(server, now=now))
    status = worst_status([item.status for item in reports])
    if status is CertificateValidity.VALID and not _enrollment_ca_chains_to_room_ca(root):
        return CertificateValidityReport(CertificateValidity.INVALID)
    chosen = next(item for item in reports if item.status is status)
    return chosen


def _enrollment_ca_chains_to_room_ca(cert_dir: Path) -> bool:
    try:
        verified = run_openssl(
            [
                "openssl",
                "verify",
                "-CAfile",
                str(cert_dir / "ca.crt"),
                str(cert_dir / "enrollment-ca.crt"),
            ],
            check=False,
            capture_output=True,
            text=True,
            timeout=30,
        )
    except (OSError, subprocess.TimeoutExpired):
        return False
    return verified.returncode == 0


def _parse_openssl_dates(output: str) -> tuple[datetime, datetime] | None:
    values: dict[str, datetime] = {}
    for line in output.splitlines():
        if "=" not in line:
            continue
        key, raw = line.split("=", 1)
        stamp = raw.strip().replace("Z", "+00:00")
        try:
            parsed = datetime.fromisoformat(stamp)
        except ValueError:
            return None
        if parsed.tzinfo is None:
            parsed = parsed.replace(tzinfo=UTC)
        values[key.strip()] = parsed.astimezone(UTC)
    if "notBefore" not in values or "notAfter" not in values:
        return None
    return values["notBefore"], values["notAfter"]


class FileCertificateInspector:
    def __init__(self, cert_dir: Path):
        self._cert_dir = Path(cert_dir)

    def room_certificate_status(self) -> CertificateValidity:
        return inspect_room_certificates(self._cert_dir).status

    def room_certificate_expires_at(self) -> str | None:
        report = inspect_room_certificates(self._cert_dir)
        if report.not_valid_after_utc is None:
            return None
        return report.not_valid_after_utc.date().isoformat()

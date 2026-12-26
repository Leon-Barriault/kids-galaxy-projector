"""Room certificates must be inside notBefore/notAfter before enrollment uses them."""

from datetime import UTC, datetime
from pathlib import Path

from app.infrastructure.certificate_validity import (
    CertificateValidity,
    inspect_certificate_validity,
    inspect_room_certificates,
)
from tests.helpers_enrollment import write_dated_room_pki, write_enrollment_pki


def test_current_room_certificate_is_valid(tmp_path):
    write_enrollment_pki(tmp_path)
    report = inspect_certificate_validity(tmp_path / "ca.crt")
    assert report.status is CertificateValidity.VALID
    assert report.not_valid_before_utc <= datetime.now(UTC) <= report.not_valid_after_utc


def test_expired_certificate_is_reported(tmp_path):
    write_dated_room_pki(
        tmp_path,
        startdate="200101000000Z",
        enddate="200102000000Z",
    )
    report = inspect_certificate_validity(tmp_path / "ca.crt")
    assert report.status is CertificateValidity.EXPIRED
    server = inspect_certificate_validity(tmp_path / "server.crt")
    assert server.status is CertificateValidity.EXPIRED


def test_not_yet_valid_certificate_is_reported(tmp_path):
    write_dated_room_pki(
        tmp_path,
        startdate="370101000000Z",
        enddate="370102000000Z",
    )
    report = inspect_certificate_validity(tmp_path / "server.crt")
    assert report.status is CertificateValidity.NOT_YET_VALID


def test_unreadable_certificate_is_invalid(tmp_path):
    broken = Path(tmp_path / "ca.crt")
    broken.write_text("not-a-certificate\n", encoding="utf-8")
    report = inspect_certificate_validity(broken)
    assert report.status is CertificateValidity.INVALID


def test_missing_enrollment_ca_is_treated_as_missing(tmp_path):
    write_enrollment_pki(tmp_path)
    (tmp_path / "enrollment-ca.crt").unlink()
    report = inspect_room_certificates(tmp_path)
    assert report.status is CertificateValidity.MISSING

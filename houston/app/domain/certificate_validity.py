"""Validity window checks for room certificates."""

from __future__ import annotations

from datetime import datetime
from enum import StrEnum


class CertificateValidity(StrEnum):
    VALID = "valid"
    EXPIRED = "expired"
    NOT_YET_VALID = "not_yet_valid"
    MISSING = "missing"
    INVALID = "invalid"


def validity_at(
    *,
    not_valid_before_utc: datetime,
    not_valid_after_utc: datetime,
    now: datetime,
) -> CertificateValidity:
    if now < not_valid_before_utc:
        return CertificateValidity.NOT_YET_VALID
    if now > not_valid_after_utc:
        return CertificateValidity.EXPIRED
    return CertificateValidity.VALID


def worst_status(statuses: list[CertificateValidity]) -> CertificateValidity:
    order = (
        CertificateValidity.MISSING,
        CertificateValidity.INVALID,
        CertificateValidity.EXPIRED,
        CertificateValidity.NOT_YET_VALID,
        CertificateValidity.VALID,
    )
    present = set(statuses)
    for status in order:
        if status in present:
            return status
    return CertificateValidity.MISSING

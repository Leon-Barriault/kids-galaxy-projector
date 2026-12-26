"""What a tablet card looks like, shared by the API and the signer.

The API runs in the container on Python 3.12. The enrollment signer runs on the
room computer itself, on whatever Python that system ships: 3.10 on Ubuntu 22.04.
This module, ``openssl_csr`` and ``enrollment_ca`` are the only ones the signer
imports, so they must keep working on 3.10. No ``StrEnum``, ``datetime.UTC`` or
``type`` statement here. ``tests/unit/test_signer_python_version.py`` and CI hold
that line.
"""

from __future__ import annotations

import re
from dataclasses import dataclass

MAX_CSR_BYTES = 8 * 1024
TABLET_ID_RE = re.compile(
    r"^tablet-[0-9a-f]{8}-[0-9a-f]{4}-4[0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}$"
)
SERIAL_RE = re.compile(r"^[0-9A-F]{1,}$")

#: Tablet roles, and how long a card for each one stays valid.
CERTIFICATE_DAYS = {"kid": 730, "manager": 365}


@dataclass(frozen=True)
class PublicKeyInfo:
    algorithm: str
    size_bits: int
    curve: str | None = None


def normalize_serial(serial: str | None) -> str:
    value = (serial or "").strip()
    if value.lower().startswith("serial="):
        value = value.split("=", 1)[-1]
    value = value.replace(":", "").strip().lstrip("0").upper()
    return value or "0"

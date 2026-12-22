"""Manifest parsing stays a validation error even for pathological JSON."""

import pytest

from app.domain.drawing_manifest import normalize_drawing_manifest
from app.domain.errors import ValidationError


def test_deeply_nested_json_is_rejected_without_crashing():
    nested = b'{"a":' * 10000 + b"1" + b"}" * 10000
    with pytest.raises(ValidationError) as error:
        normalize_drawing_manifest(nested)
    assert error.value.message_key == "invalid_manifest_json"

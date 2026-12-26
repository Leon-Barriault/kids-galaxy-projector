"""Manifest parsing stays a validation error even for pathological JSON."""

import itertools
import json
import math

import pytest

from app.domain.drawing_manifest import (
    MAX_STROKES,
    MAX_TOTAL_POINTS,
    normalize_drawing_manifest,
)
from app.domain.errors import ValidationError


def test_deeply_nested_json_is_rejected_without_crashing():
    nested = b'{"a":' * 10000 + b"1" + b"}" * 10000
    with pytest.raises(ValidationError) as error:
        normalize_drawing_manifest(nested)
    assert error.value.message_key == "invalid_manifest_json"


def finger_path(points: int, turns: float = 9.0) -> list[list[float]]:
    """A smooth line, the way a tablet writes one down 60 times a second."""
    line = []
    for index in range(points):
        angle = turns * math.tau * index / points
        reach = 0.12 + 0.3 * index / points
        line.append([0.5 + reach * math.cos(angle), 0.5 + reach * math.sin(angle)])
    return line


def drawing(*lines: list[list[float]]) -> bytes:
    return json.dumps(
        {
            "version": 1,
            "coordinate_space": "normalized-canvas-v1",
            "canvas": {"width": 1000, "height": 1000},
            "background_color": "#112233",
            "strokes": [
                {"color": "#ffcc00", "width_px": 24, "width_normalized": 0.024, "points": line}
                for line in lines
            ],
        }
    ).encode()


def distance_to_line(point: list[float], line: list[list[float]]) -> float:
    nearest = math.inf
    for (x0, y0), (x1, y1) in itertools.pairwise(line):
        dx, dy = x1 - x0, y1 - y0
        square = dx * dx + dy * dy
        reach = ((point[0] - x0) * dx + (point[1] - y0) * dy) / square if square else 0.0
        part = min(1.0, max(0.0, reach))
        nearest = min(nearest, math.dist(point, (x0 + dx * part, y0 + dy * part)))
    return nearest


def test_an_ordinary_drawing_is_kept_point_by_point():
    lines = [finger_path(600), finger_path(400, turns=2)]
    kept = normalize_drawing_manifest(drawing(*lines))
    assert [stroke["points"] for stroke in kept["strokes"]] == lines


def test_a_very_long_drawing_is_thinned_and_still_looks_the_same():
    """
    A child who drew for minutes got "this planet cannot be sent", with nothing
    to do about it but erase. The wall cannot use that many points, but it does
    not need them either.
    """
    lines = [finger_path(20_000), finger_path(20_000, turns=30), finger_path(20_000, turns=3)]

    kept = [stroke["points"] for stroke in normalize_drawing_manifest(drawing(*lines))["strokes"]]

    assert sum(len(line) for line in kept) <= MAX_TOTAL_POINTS
    for before, after in zip(lines, kept, strict=True):
        assert after[0] == before[0]
        assert after[-1] == before[-1]
        # Less than two pixels on a tablet, under a brush that is 24 wide.
        assert max(distance_to_line(point, after) for point in before[::199]) < 0.002


def test_many_short_marks_are_all_kept():
    marks = [[[0.3, 0.3], [0.3 + index / 5000, 0.4]] for index in range(2000)]
    kept = normalize_drawing_manifest(drawing(*marks))
    assert len(kept["strokes"]) == 2000


def test_there_is_still_a_limit():
    with pytest.raises(ValidationError) as error:
        normalize_drawing_manifest(drawing(*[[[0, 0], [1, 1]]] * (MAX_STROKES + 1)))
    assert error.value.message_key == "invalid_manifest_strokes"

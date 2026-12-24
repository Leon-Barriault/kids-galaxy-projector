"""Deterministic orbit-lane assignment for planets on the wall.

A lane belongs to a planet for as long as that planet stays in the gallery.
Deleting or reloading other planets must not move it. New planets take their
preferred hashed lane when it is free, otherwise the next free lane.
"""

from __future__ import annotations

GALLERY_LANE_COUNT = 12


def hash_planet_id(planet_id: str) -> int:
    """FNV-1a 32-bit, matching the projector's PlanetAnimator.hashId."""
    value = 2166136261
    for character in planet_id:
        value ^= ord(character)
        value = (value * 16777619) & 0xFFFFFFFF
    return value


def preferred_orbit_slot(planet_id: str, lane_count: int = GALLERY_LANE_COUNT) -> int:
    if lane_count <= 0:
        raise ValueError("lane_count must be positive")
    return hash_planet_id(planet_id) % lane_count


def assign_orbit_slot(
    planet_id: str,
    occupied_slots: set[int],
    lane_count: int = GALLERY_LANE_COUNT,
) -> int:
    """Return a free lane for ``planet_id``, probing forward on collision."""
    if lane_count <= 0:
        raise ValueError("lane_count must be positive")
    slot = preferred_orbit_slot(planet_id, lane_count)
    for _ in range(lane_count):
        if slot not in occupied_slots:
            return slot
        slot = (slot + 1) % lane_count
    raise ValueError("no free orbit lane")


def occupied_slots(slots: list[int | None]) -> set[int]:
    return {slot for slot in slots if isinstance(slot, int)}

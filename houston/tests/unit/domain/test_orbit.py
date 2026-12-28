from app.domain.orbit import assign_orbit_slot, preferred_orbit_slot


def test_preferred_slot_is_stable_for_a_planet_id():
    assert preferred_orbit_slot("abc123") == preferred_orbit_slot("abc123")


def test_assign_orbit_slot_probes_when_the_preferred_lane_is_taken():
    first = "alpha"
    occupied = {preferred_orbit_slot(first)}
    colliding = next(
        f"planet-{index}"
        for index in range(200)
        if preferred_orbit_slot(f"planet-{index}") in occupied
    )

    slot = assign_orbit_slot(colliding, occupied)

    assert slot not in occupied
    assert 0 <= slot < 12


def test_twelve_planets_receive_twelve_lanes():
    occupied: set[int] = set()
    for index in range(12):
        slot = assign_orbit_slot(f"world-{index}", occupied)
        occupied.add(slot)
    assert occupied == set(range(12))

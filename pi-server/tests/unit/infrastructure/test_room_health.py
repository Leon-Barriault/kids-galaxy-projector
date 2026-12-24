from app.infrastructure.room_health import InMemoryRoomHealth


def test_recent_kid_and_manager_clients_are_counted():
    health = InMemoryRoomHealth(fresh_seconds=30)
    health.note_client("kid", "tablet-a", 100.0)
    health.note_client("kid", "tablet-b", 100.0)
    health.note_client("manager", "desk", 100.0)
    health.note_client("projector", "wall", 100.0)

    snapshot = health.snapshot(wall_listeners=1, now=110.0)

    assert snapshot.wall_connected is True
    assert snapshot.kid_tablets == 2
    assert snapshot.manager_tablets == 1


def test_stale_clients_drop_out_of_the_snapshot():
    health = InMemoryRoomHealth(fresh_seconds=10)
    health.note_client("kid", "tablet-a", 1.0)

    snapshot = health.snapshot(wall_listeners=0, now=20.0)

    assert snapshot.kid_tablets == 0
    assert snapshot.wall_connected is False


def test_recent_errors_keep_status_and_path_without_query_strings():
    health = InMemoryRoomHealth()
    health.note_error(500, "/api/upload?secret=1", 5.0)

    snapshot = health.snapshot(wall_listeners=0, now=6.0)

    assert snapshot.recent_errors[0].status_code == 500
    assert snapshot.recent_errors[0].path == "/api/upload"

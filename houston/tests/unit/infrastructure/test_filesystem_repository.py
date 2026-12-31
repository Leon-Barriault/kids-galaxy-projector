"""
Infrastructure: the filesystem-backed planet repository.

Exercised against a real temp directory - this is the layer whose whole job is
disk I/O, so faking it would test nothing.
"""

import json
import os
import threading
from pathlib import Path

import pytest

from app.domain.orbit import preferred_orbit_slot
from app.infrastructure.filesystem_repository import FileSystemPlanetRepository

PNG = b"\x89PNG\r\n\x1a\n payload"


@pytest.fixture
def repo(tmp_path):
    return FileSystemPlanetRepository(tmp_path)


class TestSave:
    def test_writes_image_and_sidecar(self, repo, tmp_path):
        planet = repo.save("abc123", "My Planet", PNG)

        image = tmp_path / planet.filename
        assert image.read_bytes() == PNG

        sidecar = tmp_path / planet.metadata_filename
        assert json.loads(sidecar.read_text(encoding="utf-8"))["name"] == "My Planet"
        leftovers = [path.name for path in tmp_path.iterdir() if path.name.endswith(".tmp")]
        assert leftovers == []

    def test_display_name_survives_characters_the_filename_cannot(self, repo):
        planet = repo.save("abc123", "Alice's World!", PNG)
        assert "'" not in planet.filename  # filesystem-safe
        assert repo.latest().display_name == "Alice's World!"  # verbatim

    def test_creates_directory_if_missing(self, tmp_path):
        nested = tmp_path / "does" / "not" / "exist"
        repo = FileSystemPlanetRepository(nested)
        repo.save("abc123", "Planet", PNG)
        assert (nested / "abc123_Planet.png").exists()


class TestLatest:
    def test_returns_none_when_empty(self, repo):
        assert repo.latest() is None

    def test_returns_most_recent_by_mtime(self, repo, tmp_path):
        import os

        first = repo.save("id1", "First", PNG)
        second = repo.save("id2", "Second", PNG)
        os.utime(tmp_path / first.filename, (1000, 1000))
        os.utime(tmp_path / second.filename, (2000, 2000))

        assert repo.latest().display_name == "Second"

    def test_recovers_name_when_sidecar_is_missing(self, repo, tmp_path):
        planet = repo.save("id1", "Legacy Planet", PNG)
        (tmp_path / planet.metadata_filename).unlink()
        assert repo.latest().display_name == "Legacy Planet"

    def test_recovers_name_when_sidecar_is_corrupt(self, repo, tmp_path):
        planet = repo.save("id1", "Fallback", PNG)
        (tmp_path / planet.metadata_filename).write_text("{broken", encoding="utf-8")
        assert repo.latest().display_name == "Fallback"

    def test_ignores_non_png_files(self, repo, tmp_path):
        (tmp_path / "notes.txt").write_text("ignore me", encoding="utf-8")
        assert repo.latest() is None


class TestRecent:
    """
    The projector shows a gallery now, not just the newest planet, so the
    repository has to answer "the last N" and not only "the last one".
    """

    def test_returns_empty_when_there_are_no_planets(self, repo):
        assert repo.recent(5) == []

    def test_returns_newest_first(self, repo, tmp_path):
        import os

        for i in range(3):
            planet = repo.save(f"id{i}", f"Planet {i}", PNG)
            os.utime(tmp_path / planet.filename, (1000 + i * 10, 1000 + i * 10))

        names = [p.display_name for p in repo.recent(10)]
        assert names == ["Planet 2", "Planet 1", "Planet 0"]

    def test_honours_the_limit(self, repo, tmp_path):
        import os

        for i in range(5):
            planet = repo.save(f"id{i}", f"Planet {i}", PNG)
            os.utime(tmp_path / planet.filename, (1000 + i * 10, 1000 + i * 10))

        assert [p.display_name for p in repo.recent(2)] == ["Planet 4", "Planet 3"]

    def test_a_non_positive_limit_returns_nothing(self, repo):
        repo.save("id1", "Planet", PNG)
        assert repo.recent(0) == []
        assert repo.recent(-3) == []

    def test_carries_display_names_from_the_sidecars(self, repo):
        repo.save("id1", "Alice's World!", PNG)
        assert repo.recent(1)[0].display_name == "Alice's World!"

    def test_agrees_with_latest(self, repo, tmp_path):
        import os

        for i in range(3):
            planet = repo.save(f"id{i}", f"Planet {i}", PNG)
            os.utime(tmp_path / planet.filename, (1000 + i * 10, 1000 + i * 10))

        assert repo.recent(1)[0] == repo.latest()

    def test_ignores_non_png_files(self, repo, tmp_path):
        (tmp_path / "notes.txt").write_text("ignore me", encoding="utf-8")
        repo.save("id1", "Planet", PNG)
        assert len(repo.recent(10)) == 1


class TestPrune:
    def test_keeps_only_the_newest(self, repo, tmp_path):
        import os

        for i in range(5):
            planet = repo.save(f"id{i}", f"Planet {i}", PNG)
            os.utime(tmp_path / planet.filename, (1000 + i * 10, 1000 + i * 10))

        repo.prune(keep=2)

        remaining = sorted(p.name for p in tmp_path.glob("*.png"))
        assert remaining == ["id3_Planet 3.png", "id4_Planet 4.png"]

    def test_removes_sidecars_with_their_images(self, repo, tmp_path):
        import os

        for i in range(3):
            planet = repo.save(f"id{i}", f"Planet {i}", PNG)
            os.utime(tmp_path / planet.filename, (1000 + i, 1000 + i))

        repo.prune(keep=1)

        assert sorted(p.name for p in tmp_path.glob("*.json")) == ["id2_Planet 2.json"]

    def test_noop_when_under_cap(self, repo, tmp_path):
        repo.save("id0", "Only", PNG)
        repo.prune(keep=10)
        assert len(list(tmp_path.glob("*.png"))) == 1

    def test_keep_zero_or_negative_disables_pruning(self, repo, tmp_path):
        repo.save("id0", "Keep", PNG)
        repo.prune(keep=0)
        repo.prune(keep=-5)
        assert len(list(tmp_path.glob("*.png"))) == 1


class TestPathTraversalSafety:
    def test_resolve_rejects_escaping_names(self, repo):
        assert repo.resolve_image("../../etc/passwd") is None

    def test_resolve_returns_path_for_existing_image(self, repo):
        planet = repo.save("id1", "Real", PNG)
        resolved = repo.resolve_image(planet.filename)
        assert resolved is not None and resolved.exists()

    def test_resolve_returns_none_for_missing_image(self, repo):
        assert repo.resolve_image("nope.png") is None


class TestDelete:
    """
    Backs the manager app. Deleting has to take the sidecar with the image -
    an orphaned .json is not just litter, it is a name that would reappear if
    a later planet ever landed on the same filename.
    """

    def test_returns_none_when_nothing_matches(self, repo):
        repo.save("real1", "Real", PNG)
        assert repo.delete("ghost") is None

    def test_returns_none_on_an_empty_store(self, repo):
        assert repo.delete("anything") is None

    def test_removes_the_image_and_the_sidecar(self, repo, tmp_path):
        planet = repo.save("drop1", "Drop Me", PNG)

        removed = repo.delete("drop1")

        assert removed.id == "drop1"
        assert removed.display_name == "Drop Me"
        assert not (tmp_path / planet.filename).exists()
        assert not (tmp_path / planet.metadata_filename).exists()

    def test_leaves_every_other_planet_alone(self, repo):
        repo.save("keep1", "Keep One", PNG)
        repo.save("drop1", "Drop", PNG)
        repo.save("keep2", "Keep Two", PNG)

        repo.delete("drop1")

        assert sorted(p.id for p in repo.recent(10)) == ["keep1", "keep2"]

    def test_matches_on_the_id_not_the_display_name(self, repo):
        """
        Two children can name a planet the same thing; ids are what the
        projector and the manager both key on.
        """
        first = repo.save("id0001", "Mars", PNG)
        repo.save("id0002", "Mars", PNG)

        repo.delete("id0001")

        remaining = repo.recent(10)
        assert [p.id for p in remaining] == ["id0002"]
        assert first.filename not in [p.filename for p in remaining]

    def test_a_deleted_planet_stops_being_the_latest(self, repo, tmp_path):
        import os

        older = repo.save("old1", "Older", PNG)
        newer = repo.save("new1", "Newer", PNG)
        os.utime(tmp_path / older.filename, (1000, 1000))
        os.utime(tmp_path / newer.filename, (2000, 2000))
        assert repo.latest().id == "new1"

        repo.delete("new1")

        assert repo.latest().id == "old1"

    def test_deleting_twice_reports_the_second_attempt_as_missing(self, repo):
        repo.save("once1", "Once", PNG)

        assert repo.delete("once1") is not None
        assert repo.delete("once1") is None

    def test_survives_a_missing_sidecar(self, repo, tmp_path):
        """Legacy planets predate the sidecar; deleting must not raise."""
        planet = repo.save("legacy", "Legacy", PNG)
        (tmp_path / planet.metadata_filename).unlink()

        removed = repo.delete("legacy")

        assert removed is not None
        assert not (tmp_path / planet.filename).exists()

    def test_an_id_containing_path_separators_matches_nothing(self, repo, tmp_path):
        """
        The id is compared against a filename prefix, never joined into a path.
        A traversal attempt has to come back as a plain miss with the store
        untouched.
        """
        repo.save("safe01", "Safe", PNG)
        outside = tmp_path.parent / "outside.png"
        outside.write_bytes(PNG)

        assert repo.delete("../outside") is None
        assert repo.delete("/etc/passwd") is None

        assert outside.exists()
        assert len(list(tmp_path.glob("*.png"))) == 1


class TestClear:
    """Backs the manager's "clear all" - end of an event, or a new group."""

    def test_an_empty_store_clears_to_nothing(self, repo):
        assert repo.clear() == []

    def test_removes_every_image_and_sidecar(self, repo, tmp_path):
        for i in range(4):
            repo.save(f"id{i}", f"Planet {i}", PNG)

        removed = repo.clear()

        assert len(removed) == 4
        assert list(tmp_path.glob("*.png")) == []
        assert list(tmp_path.glob("*.json")) == []

    def test_reports_what_went_so_it_can_be_logged(self, repo):
        repo.save("id1", "Alice's World!", PNG)
        assert [p.display_name for p in repo.clear()] == ["Alice's World!"]

    def test_the_store_is_reusable_afterwards(self, repo):
        repo.save("id1", "Before", PNG)
        repo.clear()
        repo.save("id2", "After", PNG)
        assert repo.latest().display_name == "After"

    def test_leaves_unrelated_files_alone(self, repo, tmp_path):
        """The upload directory is not exclusively ours on a hand-built Pi."""
        (tmp_path / "notes.txt").write_text("keep me", encoding="utf-8")
        repo.save("id1", "Planet", PNG)

        repo.clear()

        assert (tmp_path / "notes.txt").exists()


class TestSeveralTabletsAtOnce:
    """
    The API serves every tablet from its own thread. One launch lists the sky
    while another one prunes it, and a class that launches on "three, two, one"
    does exactly that. The launch that lost the race was answered with a 500.
    """

    def test_a_file_that_vanishes_while_listing_is_skipped(self, repo, tmp_path):
        repo.save("id1", "Still Here", PNG)
        (tmp_path / "id2_Gone.png").symlink_to(tmp_path / "pruned-a-moment-ago")

        assert [planet.id for planet in repo.recent(10)] == ["id1"]
        assert repo.latest().id == "id1"
        repo.prune(keep=1)

    def test_launches_at_the_same_moment_all_succeed(self, tmp_path):
        repo = FileSystemPlanetRepository(tmp_path)
        for i in range(30):
            repo.save(f"old{i:02d}", "Old", PNG)
        together, failures = threading.Barrier(8), []

        def launch(tablet: int) -> None:
            for attempt in range(12):
                together.wait()
                try:
                    repo.save(f"new{tablet}x{attempt}", "New", PNG)
                    repo.prune(keep=30)
                except OSError as error:
                    failures.append(error)

        tablets = [threading.Thread(target=launch, args=(number,)) for number in range(8)]
        for tablet in tablets:
            tablet.start()
        for tablet in tablets:
            tablet.join()

        assert failures == []
        lanes = [planet.orbit_slot for planet in repo.recent(20)]
        assert sorted(lanes) == list(range(20))


class TestOrbitLanes:
    def test_a_planet_that_comes_back_into_view_takes_the_free_lane(self, repo, tmp_path):
        """
        The wall shows twenty planets and the server keeps more. Removing one
        brings an older one back, with a lane that a newer planet has now.
        """
        import os

        for i in range(21):
            planet = repo.save(f"planet{i:02d}", "Planet", PNG)
            os.utime(tmp_path / planet.filename, (1000 + i, 1000 + i))
        before = {planet.id: planet.orbit_slot for planet in repo.recent(20)}

        repo.delete("planet07")

        after = {planet.id: planet.orbit_slot for planet in repo.recent(20)}
        assert after.pop("planet00") == before.pop("planet07")
        assert after == before

    def test_a_short_list_does_not_hand_out_a_lane_that_is_taken(self, repo, tmp_path):
        import os

        older = repo.save("older", "Older", PNG)
        os.utime(tmp_path / older.filename, (1000, 1000))
        lane = older.orbit_slot
        twin = next(name for name in map(str, range(99)) if preferred_orbit_slot(name) == lane)
        repo.save(twin, "Newer", PNG)
        (tmp_path / f"{twin}_Newer.json").write_text('{"name": "Newer"}', encoding="utf-8")

        repo.recent(1)

        newer_lane, older_lane = (planet.orbit_slot for planet in repo.recent(20))
        assert older_lane == older.orbit_slot
        assert newer_lane != older_lane


class TestPowerCut:
    """Windows and Linux can keep the name of a new file and lose what was in it."""

    @pytest.mark.parametrize("damage", [b"", b"\0" * 400])
    def test_a_picture_that_a_power_cut_emptied_is_not_a_planet(self, repo, tmp_path, damage):
        kept = repo.save("aaaaaaaaaa", "Kept", PNG)
        lost = repo.save("bbbbbbbbbb", "Lost", PNG)
        (tmp_path / lost.filename).write_bytes(damage)
        assert [planet.id for planet in repo.recent(20)] == [kept.id]
        assert repo.latest().id == kept.id
        assert repo.stored_ids() == {kept.id}

    def test_it_is_said_once_without_the_name(self, repo, tmp_path, caplog):
        lost = repo.save("bbbbbbbbbb", "Zoe", PNG)
        (tmp_path / lost.filename).write_bytes(b"")
        repo.recent(20)
        repo.recent(20)
        assert caplog.text.count("bbbbbbbbbb") == 1
        assert "Zoe" not in caplog.text

    def test_clearing_the_sky_removes_the_damaged_files_too(self, repo, tmp_path):
        lost = repo.save("bbbbbbbbbb", "Lost", PNG)
        (tmp_path / lost.filename).write_bytes(b"")
        repo.clear()
        assert list(tmp_path.iterdir()) == []

    def test_the_picture_is_on_the_disk_before_it_gets_its_name(self, repo, monkeypatch):
        order = []
        sync, rename = os.fsync, Path.replace
        monkeypatch.setattr(os, "fsync", lambda number: (order.append("disk"), sync(number)))
        monkeypatch.setattr(
            Path, "replace", lambda path, target: (order.append("name"), rename(path, target))[1]
        )
        repo.save("aaaaaaaaaa", "Kept", PNG)
        assert order[:2] == ["disk", "name"]


class TestTellsWhenAPlanetLeaves:
    """Pictures made from a planet are kept elsewhere, and must leave with it."""

    @pytest.fixture
    def gone(self):
        return []

    @pytest.fixture
    def repo(self, tmp_path, gone):
        return FileSystemPlanetRepository(tmp_path, on_removed=gone.append)

    def test_after_a_delete(self, repo, gone):
        repo.save("id1", "One", PNG)
        repo.save("id2", "Two", PNG)
        repo.delete("id1")
        repo.delete("ghost")
        assert gone == ["id1"]

    def test_after_clearing_the_sky(self, repo, gone):
        repo.save("id1", "One", PNG)
        repo.save("id2", "Two", PNG)
        repo.clear()
        assert sorted(gone) == ["id1", "id2"]

    def test_after_pruning(self, repo, gone, tmp_path):
        import os

        for i in range(3):
            planet = repo.save(f"id{i}", "Planet", PNG)
            os.utime(tmp_path / planet.filename, (1000 + i, 1000 + i))
        repo.prune(keep=1)
        assert sorted(gone) == ["id0", "id1"]

    def test_knows_every_planet_it_keeps(self, repo):
        repo.save("id1", "One", PNG)
        repo.save("id2", "Two", PNG)
        assert repo.stored_ids() == {"id1", "id2"}

"""The same drawing, sent again because the answer was lost."""

import threading

import pytest

from app.application.recent_launches import RecentLaunches
from app.domain.planet import Planet


class Clock:
    def __init__(self):
        self.now = 1000.0

    def __call__(self):
        return self.now


@pytest.fixture
def clock():
    return Clock()


@pytest.fixture
def sky():
    return []


@pytest.fixture
def send(clock, sky):
    launches = RecentLaunches(clock)

    def launch() -> Planet:
        planet = Planet(f"id{len(sky)}", "file.png", "Nova", 1.0)
        sky.append(planet.id)
        return planet

    return lambda key="same", launch=launch: launches.once(key, launch, sky.__contains__).id


def test_the_same_launch_is_the_same_planet(send, sky):
    assert send() == send()
    assert len(sky) == 1


def test_another_drawing_is_another_planet(send):
    assert send("one") != send("two")


def test_a_planet_that_was_deleted_may_come_again(send, sky):
    first = send()
    sky[:] = ["gone"]
    assert send() != first


def test_after_two_minutes_it_is_a_new_planet(send, clock):
    first = send()
    clock.now += 119
    assert send() == first
    clock.now += 1
    assert send() != first


def test_a_launch_that_failed_is_not_remembered(send):
    def broken():
        raise OSError("disk full")

    with pytest.raises(OSError):
        send(launch=broken)
    assert send() == "id0"


def test_two_calls_at_the_same_moment_make_one(send, sky):
    started, go_on, answers = threading.Event(), threading.Event(), []

    def slow() -> Planet:
        started.set()
        go_on.wait(5)
        sky.append("slow")
        return Planet("slow", "file.png", "Nova", 1.0)

    first = threading.Thread(target=lambda: answers.append(send(launch=slow)))
    second = threading.Thread(target=lambda: answers.append(send()))
    first.start()
    assert started.wait(5)
    second.start()
    second.join(0.1)
    assert second.is_alive()
    go_on.set()
    first.join(5)
    second.join(5)
    assert answers == ["slow", "slow"]


def test_another_drawing_does_not_wait(send):
    def slow() -> Planet:
        assert send("quick") == "id0"
        return Planet("slow", "file.png", "Nova", 1.0)

    assert send("slow", slow) == "slow"


def test_it_remembers_no_more_than_it_needs(clock, sky):
    launches = RecentLaunches(clock, most=2)
    for number in range(3):
        launches.once(str(number), lambda: Planet("x", "f.png", "", 1.0), lambda _id: True)
    calls = []

    def again() -> Planet:
        calls.append(1)
        return Planet("y", "f.png", "", 1.0)

    assert launches.once("2", again, lambda _id: True).id == "x"
    assert launches.once("0", again, lambda _id: True).id == "y"
    assert calls == [1]

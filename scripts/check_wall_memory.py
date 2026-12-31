#!/usr/bin/env python3
"""A long day does not fill the memory of the wall.

The wall runs for eight hours or more. What could fill its memory is not the
time but what happens: planets come and go, the camera visits them, the season
changes, a comet passes, the manager picks another look. This check plays those
moments again and again at full speed. After each round it counts the shapes and
pictures the graphics card holds that no visible thing uses: the few the wall
keeps on purpose, and none that a planet left behind.

    python scripts/check_wall_memory.py              # a few rounds, for CI
    python scripts/check_wall_memory.py --rounds 40  # as many planets as a busy week
"""

from __future__ import annotations

import argparse

# Checked before the third-party imports below, so a missing Playwright or
# Pillow reports one install command instead of a bare ModuleNotFoundError.
from _projector_deps import require as _require_projector_dependencies

_require_projector_dependencies()

from playwright.sync_api import sync_playwright

from check_projector import FAILURES, Server, check, chromium_executable, wait_for

# Twenty planets with every shape and every friend: a full wall.
PLANETS = [
    {"style": style, "companions": friends, "body_color": colour}
    for style in ("classic", "ringed", "cratered", "spiky")
    for friends, colour in (
        ("moon", "#1e6fd9"),
        ("satellite,stars", "#f8bbd9"),
        ("astronaut", "#7bc043"),
        ("moon,stars", "#ffd54f"),
        ("satellite", "#ff8a65"),
    )
]
SEASONS = ("christmas", "easter", "default")
# The first rounds fill what is kept on purpose: pictures shared by every planet
# and one program for every kind of surface.
WARM_UP_ROUNDS = 2
HEAP_GROWTH_PER_ROUND_MB = 1.0
# The rocks that fly by are drawn by lot, and a rare one brings its own program. A
# program that every planet leaves behind would make dozens.
LATE_PROGRAMS = 2

EVERY_PLANET_IS_FINISHED = """
() => {
  const { kidPlanets, engine } = window.kidsGalaxy;
  return kidPlanets.size === 20 && [...kidPlanets.values()].every(
    (planet) => planet.mesh.material.userData.kidsGalaxyManifestStrokeSurface,
  );
}
"""

COMETS_AND_ROCKS_PASS = """
async () => {
  const { environment } = window.kidsGalaxy.engine;
  const frames = (count) => new Promise((resolve) => {
    const next = () => (count-- > 0 ? requestAnimationFrame(next) : resolve());
    next();
  });
  environment.spawnComet();
  environment.spawnFlyby();
  await frames(2);
  // As if their time had passed: they leave on the next picture.
  [...environment.comets, ...environment.flybys].forEach((passing) => { passing.bornAt = -1e6; });
  await frames(2);
}
"""


# Everything visible is drawn once, on or off the screen, so that the card holds
# all of it. What the card holds beyond that is not in use, except the first round
# body of a planet: it goes when the planet goes. The card holds that one only if
# the planet was drawn before its painted body was ready, which is a matter of
# luck. three.js listens to every shape that the card holds.
HELD_AND_USED = """
() => {
  const { scene, renderer, engine, kidPlanets } = window.kidsGalaxy;
  const shapes = new Set();
  const pictures = new Set();
  const note = (value) => value?.isTexture && pictures.add(value);
  const culled = [];
  scene.traverseVisible((object) => {
    if (object.frustumCulled) culled.push(object);
    object.frustumCulled = false;
  });
  engine.galaxyScene.render(engine.cameraController.camera);
  culled.forEach((object) => { object.frustumCulled = true; });
  scene.traverseVisible((object) => {
    if (object.geometry) shapes.add(object.geometry);
    [object.material].flat().filter(Boolean).forEach((material) => {
      Object.values(material).forEach(note);
      Object.values(material.uniforms ?? {}).forEach((uniform) => note(uniform?.value));
    });
  });
  [...kidPlanets.values()]
    .flatMap((planet) => planet.retiredResources ?? [])
    .filter((resource) => resource.isBufferGeometry && resource._listeners?.dispose?.length)
    .forEach((shape) => shapes.add(shape));
  const { memory, programs } = renderer.info;
  return {
    shapes: memory.geometries,
    pictures: memory.textures,
    'unused shapes': memory.geometries - shapes.size,
    'unused pictures': memory.textures - pictures.size,
    programs: programs.length,
  };
}
"""


def left_in_memory(page, devtools) -> dict:
    """What the wall still holds once everything that can be freed is freed."""
    page.evaluate("() => window.kidsGalaxy.engine.snapshotPublisher.whenIdle(120000)")
    page.evaluate("() => new Promise((next) => requestAnimationFrame(() => requestAnimationFrame(next)))")
    for _ in range(3):
        devtools.send("HeapProfiler.collectGarbage")
    held = page.evaluate(HELD_AND_USED)
    held["heap_mb"] = devtools.send("Runtime.getHeapUsage")["usedSize"] / 1024 / 1024
    return held


def play_a_round(server: Server, page, number: int) -> None:
    server.update_behavior(planet_visits=True)
    for index, design in enumerate(PLANETS):
        server.upload(f"Round {number} planet {index}", **design)
    page.wait_for_function(
        f"() => [...window.kidsGalaxy.kidPlanets.values()]"
        f".every((planet) => planet.sourcePayload.name.startsWith('Round {number} '))",
        timeout=60_000,
    )
    page.wait_for_function(EVERY_PLANET_IS_FINISHED, timeout=180_000)
    for season in SEASONS:
        server.update_behavior(manual_theme=season, asteroid_belt_enabled=season != "default")
        page.wait_for_function(
            f"() => window.kidsGalaxy.engine.behaviorController.current?.theme === '{season}'",
            timeout=30_000,
        )
        page.evaluate(COMETS_AND_ROCKS_PASS)
    look = "classic" if number % 2 else "front-view"
    server.update_behavior(planet_rendering=look, planet_visits=False)
    page.wait_for_function(
        f"() => [...window.kidsGalaxy.kidPlanets.values()].every((planet) => planet.planetRendering === '{look}')",
        timeout=30_000,
    )
    page.wait_for_function(EVERY_PLANET_IS_FINISHED, timeout=180_000)
    page.wait_for_function(
        "() => window.kidsGalaxy.engine.visits.plan.current === null"
        " && [...window.kidsGalaxy.kidPlanets.values()].every((planet) => planet.strokeReplayComplete)",
        timeout=60_000,
    )


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--rounds", type=int, default=3, help="rounds after the first two")
    rounds = parser.parse_args().rounds

    with Server() as server, sync_playwright() as playwright:
        server.update_behavior(mode="manual", manual_theme="default", ambient_effects=True)
        browser = playwright.chromium.launch(
            executable_path=chromium_executable(),
            args=["--use-angle=swiftshader", "--enable-unsafe-swiftshader"],
        )
        page = browser.new_page(viewport={"width": 320, "height": 180})
        devtools = page.context.new_cdp_session(page)
        page.goto(f"{server.base}/", wait_until="load")
        # Let the wall read the empty sky and start to listen before the day begins.
        wait_for(page, "window.kidsGalaxy?.engine.planetLoader.liveUpdates?.live", 20_000)
        page.wait_for_timeout(1500)

        print("\na day on the wall")
        history = []
        for number in range(WARM_UP_ROUNDS + rounds):
            play_a_round(server, page, number)
            held = left_in_memory(page, devtools)
            history.append(held)
            print(
                f"  round {number}: {held['shapes']} shapes ({held['unused shapes']} unused), "
                f"{held['pictures']} pictures ({held['unused pictures']} unused), "
                f"{held['programs']} programs, {held['heap_mb']:.1f} MB",
                flush=True,
            )
        browser.close()

    # Rounds alternate between the two looks: compare two rounds of the same look.
    start = WARM_UP_ROUNDS - 1 + (len(history) - WARM_UP_ROUNDS) % 2
    first, last = history[start], history[-1]
    for name, late in (("unused shapes", 0), ("unused pictures", 0), ("programs", LATE_PROGRAMS)):
        check(
            last[name] <= first[name] + late,
            f"no new {name} ({first[name]} after round {start}, {last[name]} at the end)",
        )
    growth = (last["heap_mb"] - first["heap_mb"]) / (len(history) - 1 - start)
    check(
        growth <= HEAP_GROWTH_PER_ROUND_MB,
        f"the browser does not keep old planets ({growth:+.2f} MB a round)",
    )

    if FAILURES:
        print(f"\n{len(FAILURES)} memory check(s) FAILED")
        return 1
    print("\nThe wall gives back what it no longer shows.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

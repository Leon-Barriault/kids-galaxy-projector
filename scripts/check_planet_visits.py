#!/usr/bin/env python3
"""The camera welcomes a new planet and visits the others in turn.

check_visit_plan.mjs holds whose turn it is. This check looks at the wall in a
real browser: how large the planet gets, which side it shows, what is painted and
what can be read, and that the camera stays where it is when it should.
"""

from __future__ import annotations

import math

# Checked before the third-party imports below, so a missing Playwright or
# Pillow reports one install command instead of a bare ModuleNotFoundError.
from _projector_deps import require as _require_projector_dependencies

_require_projector_dependencies()

from playwright.sync_api import sync_playwright

from check_projector import FAILURES, Server, check, chromium_executable, wait_for

SIZE = {"width": 640, "height": 360}
VISITS = "window.kidsGalaxy.engine.visits"
PLAN = f"{VISITS}.plan"
NEAR = f"{PLAN}.current?.near === true"
IN_THE_WIDE_VIEW = f"{PLAN}.current === null"
ON_ITS_WAY_BACK = f"{PLAN}.current?.leaving === true"
GREETING = "window.kidsGalaxy.engine.galaxyScene.holidayScene.greeting"

ON_THE_WALL = """
(id) => {
  const { kidPlanets, engine } = window.kidsGalaxy;
  const { visits, cameraController } = engine;
  const camera = visits.plan.current ? visits.camera : cameraController.camera;
  const planet = kidPlanets.get(id);
  const { position, rotation } = planet.mesh;
  const middle = position.clone().project(camera);
  const distance = position.distanceTo(camera.position);
  const radius = 1.05 / (distance * Math.tan((camera.fov * Math.PI) / 360)) / 2;
  const words = document.querySelector('#celebration .msg').getBoundingClientRect();
  const x = (middle.x + 1) / 2;
  const front = { x: Math.sin(rotation.y), z: Math.cos(rotation.y) };
  const toCamera = { x: camera.position.x - position.x, z: camera.position.z - position.z };
  const away = Math.acos(
    (front.x * toCamera.x + front.z * toCamera.z) / Math.hypot(toCamera.x, toCamera.z),
  );
  return {
    height: radius * 2,
    x,
    y: (1 - middle.y) / 2,
    left: x - (radius * innerHeight) / innerWidth,
    wordsEnd: words.right / innerWidth,
    turnedAway: (away * 180) / Math.PI,
    painted: planet.strokeReveal.uPaintedUpTo.value,
    fullBody: planet.mesh.geometry === planet.fullBody,
    camera: camera.position.toArray(),
  };
}
"""

READABLE = """
() => Object.fromEntries(
  [['kicker', '#kicker'], ['name', '#planet-name'], ['sentence', '#status'], ['welcome', '#celebration .msg']]
    .map(([key, place]) => [key, document.querySelector(place)])
    .filter(([, element]) => element.checkVisibility()
      && !element.closest('.without-caption')
      && !element.closest('#celebration:not(.show)')
      && element.innerText.trim())
    .map(([key, element]) => [key, element.innerText.trim()]),
)
"""

WITHOUT_WORDS = f"Object.keys(({READABLE.strip()})()).length === 0"

LARGEST_ON_THE_WALL = """
() => {
  const { kidPlanets, engine } = window.kidsGalaxy;
  const { camera } = engine.visits;
  const near = ({ mesh }) => {
    const { x, y, z } = mesh.position.clone().project(camera);
    const isOnTheWall = Math.abs(x) < 1 && Math.abs(y) < 1 && z < 1;
    return isOnTheWall ? 1 / mesh.position.distanceTo(camera.position) : 0;
  };
  return [...kidPlanets.values()].sort((a, b) => near(b) - near(a))[0].id;
}
"""

NAMELESS = """
(id) => {
  const { kidPlanets, engine } = window.kidsGalaxy;
  kidPlanets.get(id).sourcePayload.name = undefined;
  engine.visits.leaveWideView({ id, kind: 'tour' });
}
"""

# What the graphics card has to draw at each moment of a visit, shadows included.
DRAWN_ON_THE_WAY = """
(id) => {
  const { engine, renderer, kidPlanets } = window.kidsGalaxy;
  const { visits, galaxyScene, cameraController } = engine;
  const { plan } = visits;
  delete visits.update;
  const drawn = (camera) => {
    galaxyScene.render(camera);
    return renderer.info.render.triangles;
  };
  const at = (way) => {
    plan.way = way;
    return drawn(visits.update(0));
  };
  const wide = drawn(cameraController.camera);
  plan.current = { id, kind: 'tour', near: false, stayed: 0, patience: 10, leaving: false };
  visits.departing = true;
  const start = at(0);
  const way = Math.max(...[0.1, 0.2, 0.3, 0.4, 0.5, 0.6].map(at));
  const near = at(1);
  plan.way = 0;
  visits.update(5);
  const jump = plan.way;
  Object.assign(plan, { current: null, way: 0, rested: 0 });
  visits.release();
  return { wide, start, way, near, jump, full: kidPlanets.get(id).fullBody.index.count / 3 };
}
"""


# After a late picture the camera goes on from where it was, so it never jumps. A computer
# without a graphics card is always late, and a short flight would take it a minute. Here the
# camera takes every step that belongs to the time that went by.
KEEP_TIME = """
() => {
  const { visits } = window.kidsGalaxy.engine;
  const step = visits.update.bind(visits);
  visits.update = (seconds) => {
    let left = seconds;
    for (; left > 0.1; left -= 0.1) step(0.1);
    return step(left);
  };
}
"""


def open_wall(browser, server: Server, **options):
    page = browser.new_page(viewport=SIZE, **options)
    page.goto(f"{server.base}/", wait_until="load")
    wait_for(page, "window.kidsGalaxy?.engine.planetLoader.liveUpdates?.live", 20_000)
    page.evaluate(KEEP_TIME)
    page.wait_for_timeout(1000)
    return page


def is_finished(planet_id: str) -> str:
    return f"window.kidsGalaxy.kidPlanets.get('{planet_id}')?.isFinished === true"


def main() -> int:
    with Server() as server, sync_playwright() as playwright:
        server.update_behavior(
            mode="manual", manual_theme="default", planet_rendering="front-view", planet_visits=True
        )
        browser = playwright.chromium.launch(
            executable_path=chromium_executable(),
            args=["--use-angle=swiftshader", "--enable-unsafe-swiftshader"],
        )
        page = open_wall(browser, server)
        errors: list[str] = []
        page.on("pageerror", lambda error: errors.append(str(error)))

        print("\na new planet is welcomed")
        first = server.upload("Océana", body_color="#1e6fd9", companions="moon")
        wait_for(page, f"{PLAN}.current?.kind === 'arrival'", 5_000)
        check(page.evaluate(f"{PLAN}.current?.id") == first, "the camera leaves for it at once")
        check(page.evaluate(READABLE) == {}, "the wall is quiet while the camera is on its way")
        page.mouse.click(SIZE["width"] / 2, SIZE["height"] / 2)
        page.wait_for_timeout(1000)
        check(page.evaluate(f"{PLAN}.current?.leaving") is False, "a click on the wall does not call it back")
        wait_for(page, NEAR, 40_000)
        start = page.evaluate(ON_THE_WALL, first)
        check(0.6 <= start["height"] <= 0.75, f"it fills two thirds of the height ({start['height']:.2f})")
        check(start["painted"] < 0.5, f"its painting starts now ({start['painted']:.2f})")
        words = page.evaluate(READABLE)
        check(words == {"welcome": "Océana joined the sky!"}, f"only its welcome can be read ({words})")
        wait_for(page, f"window.kidsGalaxy.kidPlanets.get('{first}').strokeReplayComplete", 20_000)
        end = page.evaluate(ON_THE_WALL, first)
        check(end["painted"] == 1, "every line is painted while the camera is there")
        check(page.evaluate(f"{PLAN}.current?.leaving") is False, "and there is time left to look")
        check(end["turnedAway"] < 30, f"the drawn side faces the room ({end['turnedAway']:.0f} degrees)")
        check(end["fullBody"], "every stroke has its full shape")
        check(end["left"] > end["wordsEnd"], f"the words stay off it ({end['wordsEnd']:.2f} < {end['left']:.2f})")
        wait_for(page, IN_THE_WIDE_VIEW, 40_000)
        back = page.evaluate(ON_THE_WALL, first)
        check(back["height"] < 0.2 and not back["fullBody"], "then the whole galaxy is shown again")
        words = page.evaluate(READABLE)
        check(
            words.get("kicker") == "Newest planet" and words.get("name") == "Océana",
            f"with the name of the newest planet ({words})",
        )

        print("\nevery planet has its turn")
        server.update_behavior(projector_language="fr")
        wait_for(page, "document.documentElement.lang === 'fr-CA'")
        page.evaluate(f"{PLAN}.rested = 1000")
        wait_for(page, NEAR, 40_000)
        words = page.evaluate(READABLE)
        check(
            words.get("kicker") == "En visite chez" and words.get("name") == "Océana",
            f"the wall says who is visited, in French too ({words})",
        )
        visit = page.evaluate(ON_THE_WALL, first)
        check(visit["painted"] == 1, "a planet is painted only once")
        check(visit["turnedAway"] < 30, f"the drawn side faces the room ({visit['turnedAway']:.0f} degrees)")

        print("\nthe manager decides")
        server.update_behavior(clean_wall=True)
        wait_for(page, "document.body.classList.contains('clean-wall')")
        check(page.evaluate(READABLE) == {}, "a clean wall has no words during a visit")
        server.update_behavior(clean_wall=False)
        wait_for(page, "!document.body.classList.contains('clean-wall')")
        page.evaluate(NAMELESS, first)
        check(page.evaluate(READABLE) == {}, "a planet without a name is visited without words")
        server.update_behavior(planet_visits=False)
        wait_for(page, IN_THE_WIDE_VIEW, 40_000)
        check(page.evaluate(IN_THE_WIDE_VIEW), "with the switch off, the camera goes back")
        page.evaluate(f"{PLAN}.rested = 1000")
        second = server.upload("Mia", body_color="#ad1457", style="ringed")
        wait_for(page, is_finished(second), 30_000)
        page.wait_for_timeout(1500)
        check(page.evaluate(IN_THE_WIDE_VIEW), "and stays there when a planet arrives")
        wait_for(page, f"window.kidsGalaxy.kidPlanets.get('{second}').strokeReplayComplete", 20_000)
        check(page.evaluate(ON_THE_WALL, second)["painted"] == 1, "which is painted all the same")

        print("\nwhoever moves the view has it to themselves")
        server.update_behavior(planet_visits=True)
        wait_for(page, f"{VISITS}.allowed")
        page.mouse.move(200, 200)
        page.mouse.down()
        page.mouse.move(260, 200, steps=4)
        check(page.evaluate(f"{VISITS}.allowed") is False, "the camera stays while somebody turns the view")
        page.mouse.up()
        page.evaluate(f"{PLAN}.rested = 1000; {VISITS}.handsOn -= 5")
        page.wait_for_timeout(1500)
        check(page.evaluate(IN_THE_WIDE_VIEW), "it does not go round by itself for a minute")
        noah = server.upload("Noah", body_color="#ff7043")
        wait_for(page, f"{PLAN}.current?.id === '{noah}'", 5_000)
        check(page.evaluate(f"{PLAN}.current.kind") == "arrival", "but a new planet is welcomed all the same")

        print("\nthe newest planet is named for as long as the manager chose")
        server.update_behavior(newest_name_seconds=4)
        wait_for(page, ON_ITS_WAY_BACK, 40_000)
        words = page.evaluate(READABLE)
        check(
            words.get("kicker") == "La dernière planète" and words.get("name") == "Noah",
            f"it is named when the camera turns back ({words})",
        )
        wait_for(page, WITHOUT_WORDS, 20_000)
        check(page.evaluate(READABLE) == {}, "then the sky has the wall to itself")
        wait_for(page, IN_THE_WIDE_VIEW, 40_000)
        page.evaluate(f"{VISITS}.handsOn = 0; {PLAN}.rested = 1000")
        wait_for(page, NEAR, 40_000)
        words = page.evaluate(READABLE)
        check(words.get("kicker") == "En visite chez", f"a planet that is visited is named ({words})")
        wait_for(page, ON_ITS_WAY_BACK, 40_000)
        check(page.evaluate(READABLE) == {}, "and after the visit the words are gone again")
        server.update_behavior(newest_name_seconds=0)
        wait_for(page, f"!{WITHOUT_WORDS}", 10_000)
        words = page.evaluate(READABLE)
        check(words.get("name") == "Noah", f"with 'always' the name comes back at once ({words})")
        wait_for(page, IN_THE_WIDE_VIEW, 40_000)

        print("\nthe name of a holiday calls its little moon")
        server.update_behavior(manual_theme="christmas")
        wait_for(page, "document.querySelector('#holiday-name').textContent === 'Noël'", 10_000)
        page.evaluate(f"{VISITS}.handsOn = 0; {PLAN}.rested = 1000; {GREETING}.age = Infinity")
        wait_for(page, NEAR, 40_000)
        page.click("#holiday-name")
        wait_for(page, ON_ITS_WAY_BACK, 5_000)
        check(page.evaluate(ON_ITS_WAY_BACK), "the camera leaves the planet for it")
        check(page.evaluate(f"{GREETING}.lift") < 0.01, "the moon waits until the whole wall is shown")
        wait_for(page, IN_THE_WIDE_VIEW, 40_000)
        page.evaluate(f"{PLAN}.rested = 1000")
        wait_for(page, f"{GREETING}.lift === 1", 40_000)
        check(page.evaluate(f"{GREETING}.lift") == 1, "then it greets once more")
        check(page.evaluate(IN_THE_WIDE_VIEW), "and the tour waits for it")
        server.update_behavior(manual_theme="default")
        wait_for(page, "document.querySelector('#holiday-name').hidden", 10_000)

        print("\non a full wall")
        for number in range(20 - page.evaluate("window.kidsGalaxy.kidPlanets.size")):
            server.upload(f"Planet {number}", body_color="#26a69a", style=("ringed", "classic")[number % 2])
            page.evaluate(f"{PLAN}.waiting.length = 0; {PLAN}.rested = 0")
        page.evaluate(f"{VISITS}.handsOn = 60")
        wait_for(page, IN_THE_WIDE_VIEW, 40_000)
        wait_for(page, "window.kidsGalaxy.kidPlanets.size === 20", 20_000)
        # The planets are painted one after the other. A slow computer needs its time for so many.
        page.wait_for_function(
            "() => [...window.kidsGalaxy.kidPlanets.values()].every((planet) => planet.isFinished)",
            timeout=180_000,
        )
        page.evaluate(f"{VISITS}.handsOn = 0; {PLAN}.rested = 0")
        lea = server.upload("Léa", body_color="#e91e63")
        wait_for(page, f"{PLAN}.current?.id === '{lea}'", 10_000)
        wait_for(page, NEAR, 60_000)
        check(page.evaluate(LARGEST_ON_THE_WALL) == lea, "it is the new planet that fills it")
        check(0.5 < page.evaluate(ON_THE_WALL, lea)["x"] < 0.85, "right of its welcome")
        wait_for(page, IN_THE_WIDE_VIEW, 60_000)

        print("\nthe way there is light")
        page.evaluate(f"{PLAN}.rested = 0")
        drawn = page.evaluate(DRAWN_ON_THE_WAY, second)
        check(
            drawn["way"] <= drawn["wide"],
            f"it is never more to draw than the wide view ({drawn['way']} of {drawn['wide']} triangles)",
        )
        check(
            drawn["near"] - drawn["wide"] < 1.2 * drawn["full"],
            f"near a planet with a ring its full body is drawn once, not for every shadow ({drawn['near']})",
        )
        check(
            drawn["start"] - drawn["wide"] > 0.8 * drawn["full"],
            f"the graphics card gets the full body before the camera moves ({drawn['start']})",
        )
        check(drawn["jump"] < 0.03, f"a late picture does not make the camera jump ({drawn['jump']:.3f})")
        check(not errors, f"no page error ({errors[:3]})")
        page.close()

        print("\nreduced motion")
        server.update_behavior(planet_visits=True, projector_language="en")
        # A full wall takes a slow computer half a minute to draw again.
        server.clear()
        alone = server.upload("Zoé", body_color="#26a69a")
        page = open_wall(browser, server, reduced_motion="reduce")
        wait_for(page, is_finished(alone), 30_000)
        before = page.evaluate(ON_THE_WALL, alone)["camera"]
        third = server.upload("Tom", body_color="#ffd600")
        wait_for(page, "document.getElementById('celebration').classList.contains('show')", 10_000)
        words = page.evaluate(READABLE)
        check(words.get("welcome") == "Tom joined the sky!", f"a new planet is still welcomed ({words})")
        wait_for(page, is_finished(third), 30_000)
        page.wait_for_timeout(1500)
        after = page.evaluate(ON_THE_WALL, third)
        # The view comes to rest from its first moments, before the room's settings.
        moved = math.dist(after["camera"], before)
        check(moved < 0.1, f"the camera stays where it is ({moved:.3f})")
        check(after["painted"] == 1, "and the planet appears finished")
        browser.close()

    if FAILURES:
        print(f"\n{len(FAILURES)} visit check(s) FAILED")
        return 1
    print("\nEvery planet gets its moment.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

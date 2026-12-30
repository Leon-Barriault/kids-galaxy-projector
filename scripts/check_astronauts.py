#!/usr/bin/env python3
"""The crew of three astronauts, as the graphics card draws them.

Every astronaut has a suit in its own colour and a golden visor, is whole from close by and
light on the wide wall, and stays with its planet after a restart. On the printed card it
has a corner of its own, also while it is behind the planet on the wall.
"""

from __future__ import annotations

# Checked before the third-party imports below, so a missing Playwright or
# Pillow reports one install command instead of a bare ModuleNotFoundError.
from _projector_deps import require as _require_projector_dependencies

_require_projector_dependencies()

import base64
import io
import sys
from pathlib import Path

from PIL import Image
from playwright.sync_api import sync_playwright

from check_projector import FAILURES, Server, check, chromium_executable, wait_for

ARTIFACTS = Path(__file__).resolve().parent.parent / "artifacts"
SIZE = 640

ASTRONAUT = """
  const { engine, kidPlanets } = window.kidsGalaxy;
  const planet = kidPlanets.get(id);
  const { object } = planet.companions.find(({ type }) => type === 'astronaut');
"""
STATE = (
    "(id) => {"
    + ASTRONAUT
    + """
  let draws = 0;
  let triangles = 0;
  object.traverse(({ isMesh, geometry }) => {
    if (!isMesh) return;
    draws += 1;
    triangles += geometry.index.count / 3;
  });
  return { name: object.userData.kidsGalaxyFriend, draws, triangles };
}"""
)
# Alone before a black sky, as large as the picture.
PORTRAIT = (
    "(id) => {"
    + ASTRONAUT
    + """
  const { galaxyScene, cameraController, lifecycle } = engine;
  lifecycle.pause();
  planet.showFullBody(true);
  const camera = cameraController.camera.clone();
  object.rotation.set(0, 0, 0);
  camera.position.copy(object.position).add({ x: 0, y: 0.1, z: 2.1 });
  camera.fov = 24;
  camera.aspect = innerWidth / innerHeight;
  camera.lookAt(object.position);
  camera.updateProjectionMatrix();
  const hidden = galaxyScene.scene.children.filter((one) => one !== object && !one.isLight && one.visible);
  hidden.forEach((one) => { one.visible = false; });
  galaxyScene.renderer.render(galaxyScene.scene, camera);
  hidden.forEach((one) => { one.visible = true; });
}"""
)
CARD = (
    "async (id) => {"
    + ASTRONAUT
    + """
  object.position.copy(planet.mesh.position).add({ x: 0, y: 0, z: -1.8 });
  const picture = await engine.snapshotPublisher.capture(planet);
  return new Promise((resolve) => {
    const reader = new FileReader();
    reader.onload = () => resolve(reader.result.split(',')[1]);
    reader.readAsDataURL(picture);
  });
}"""
)


def open_wall(browser, server: Server, planet_id: str, query: str = ""):
    page = browser.new_page(viewport={"width": SIZE, "height": SIZE})
    errors: list[str] = []
    page.on("console", lambda message: errors.append(message.text) if message.type == "error" else None)
    page.on("pageerror", lambda error: errors.append(str(error)))
    page.goto(f"{server.base}/{query}", wait_until="load")
    wait_for(page, f"window.kidsGalaxy?.kidPlanets.get('{planet_id}')?.isFinished", 20_000)
    wait_for(page, "window.kidsGalaxy.engine.behaviorController.current?.theme === 'default'", 12_000)
    return page, errors


def share(picture: Image.Image, box: tuple[float, float, float, float], is_colour) -> float:
    """How much of a part of the picture has a colour. The box is in shares of its size."""
    wide, high = picture.size
    left, top, right, bottom = box
    part = picture.crop((int(left * wide), int(top * high), int(right * wide), int(bottom * high)))
    values = part.convert("RGB").tobytes()
    pixels = list(zip(values[0::3], values[1::3], values[2::3]))
    return sum(1 for pixel in pixels if is_colour(*pixel)) / len(pixels)


def white(red: int, green: int, blue: int) -> bool:
    return min(red, green, blue) > 120 and max(red, green, blue) - min(red, green, blue) < 45


def orange(red: int, green: int, blue: int) -> bool:
    return red > 120 and green < red * 0.62 and blue < red * 0.45


def gold(red: int, green: int, blue: int) -> bool:
    return red > 90 and red * 0.45 < green < red * 0.95 and blue < green * 0.85


def main() -> int:
    FAILURES.clear()
    ARTIFACTS.mkdir(exist_ok=True)

    with Server() as server, sync_playwright() as pw:
        planet_id = server.upload("Crew", companions="astronaut")
        # On some holidays somebody else takes the place of the astronaut: that is in
        # check_seasonal_themes.py.
        server.update_behavior(mode="manual", manual_theme="default", planet_visits=False)
        browser = pw.chromium.launch(
            executable_path=chromium_executable(),
            args=["--use-gl=swiftshader", "--enable-unsafe-swiftshader"],
        )

        for number, suit in ((1, white), (2, white), (3, orange)):
            page, errors = open_wall(browser, server, planet_id, f"?astronaut={number}")
            print(f"\nastronaut {number}")
            wide = page.evaluate(STATE, planet_id)
            check(wide["name"] == f"astronaut {number}", "comes when it is wished for")
            check(wide["draws"] == 2, "is a suit and a visor, drawn in two")
            page.evaluate(PORTRAIT, planet_id)
            picture = Image.open(io.BytesIO(page.screenshot())).convert("RGB")
            picture.save(ARTIFACTS / f"astronaut-{number}.png")
            near = page.evaluate(STATE, planet_id)
            check(
                near["triangles"] > wide["triangles"] * 4,
                f"is whole from close by ({near['triangles']} triangles, {wide['triangles']} on the wide wall)",
            )
            whole = (0.0, 0.0, 1.0, 1.0)
            other = orange if suit is white else white
            own = share(picture, whole, suit)
            check(own > 0.08, f"wears its own colour ({own:.2f} of the picture)")
            check(own > share(picture, whole, other), "and more of it than of the other one")
            visor = share(picture, (0.3, 0.1, 0.7, 0.45), gold)
            check(visor > 0.04, f"has a golden visor ({visor:.2f} around the head)")
            check(errors == [], f"no browser errors ({errors[:2]})")
            page.close()

        print("\nthe planet")
        page, _errors = open_wall(browser, server, planet_id)
        names = [page.evaluate(STATE, planet_id)["name"]]
        page.close()
        page, errors = open_wall(browser, server, planet_id)
        names.append(page.evaluate(STATE, planet_id)["name"])
        check(errors == [], f"no browser errors ({errors[:2]})")
        check(names[0] in {"astronaut 1", "astronaut 2", "astronaut 3"}, f"has one of the crew ({names[0]})")
        check(names[0] == names[1], "has the same one after a restart")

        card = Image.open(io.BytesIO(base64.b64decode(page.evaluate(CARD, planet_id)))).convert("RGBA")
        wide, high = card.size
        corner = card.crop((int(wide * 0.68), int(high * 0.12), int(wide * 0.95), int(high * 0.45)))
        inked = corner.getchannel("A").tobytes()
        drawn = sum(1 for alpha in inked if alpha > 200) / len(inked)
        check(drawn > 0.04, f"the card shows the astronaut in its corner, though it is behind the planet ({drawn:.2f})")
        browser.close()

    if FAILURES:
        print(f"\n{len(FAILURES)} check(s) of the astronauts failed")
        return 1
    print("\nThe crew is ready for the wall and for the card.")
    return 0


if __name__ == "__main__":
    sys.exit(main())

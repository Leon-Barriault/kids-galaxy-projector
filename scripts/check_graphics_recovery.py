#!/usr/bin/env python3
"""The wall looks the same after the browser lost the graphics card.

Windows takes the graphics card away from a browser now and then: a driver
update, the computer waking up, too many programs at once. The wall gets it back
a moment later, with empty memory. Drawings and shapes are uploaded again, but
what the card had painted itself has to be painted again: the sky, the fire of the
sun and the light of the studio on the planets. This check takes the card away
with the browser's own test switch and compares the same moment before and after.
"""

from __future__ import annotations

import io

# Checked before the third-party imports below, so a missing Playwright or
# Pillow reports one install command instead of a bare ModuleNotFoundError.
from _projector_deps import require as _require_projector_dependencies

_require_projector_dependencies()

from PIL import Image, ImageChops, ImageStat
from playwright.sync_api import sync_playwright

from check_projector import FAILURES, Server, check, chromium_executable, wait_for

SIZE = {"width": 960, "height": 540}

# One moment of the wall, drawn again and again until the picture is taken.
HOLD_STILL = """
() => {
  const { engine } = window.kidsGalaxy;
  engine.lifecycle.frame = () => engine.galaxyScene.render(engine.cameraController.camera);
}
"""

TAKE_THE_CARD_AWAY = """
async () => {
  const canvas = window.kidsGalaxy.renderer.domElement;
  const next = (name) => new Promise((resolve) => canvas.addEventListener(name, resolve, { once: true }));
  const card = window.kidsGalaxy.renderer.getContext().getExtension('WEBGL_lose_context');
  const lost = next('webglcontextlost');
  card.loseContext();
  await lost;
  const back = next('webglcontextrestored');
  setTimeout(() => card.restoreContext(), 50);
  await back;
}
"""


def picture(page) -> Image.Image:
    page.wait_for_timeout(1500)
    shot = page.locator("#canvas-container canvas").screenshot(timeout=60_000)
    return Image.open(io.BytesIO(shot)).convert("RGB")


def difference(before: Image.Image, after: Image.Image, box: tuple[int, int, int, int]) -> float:
    """Mean difference of a part of the picture, 0 to 255."""
    parts = ImageChops.difference(before.crop(box), after.crop(box))
    return max(ImageStat.Stat(parts).mean)


def main() -> int:
    with Server() as server, sync_playwright() as playwright:
        server.update_behavior(mode="manual", planet_rendering="front-view")
        server.upload("Blue", body_color="#1e6fd9", companions="moon,satellite")
        server.upload("Ring", body_color="#f8bbd9", style="ringed", ring_color="#ffd54f")
        browser = playwright.chromium.launch(
            executable_path=chromium_executable(),
            args=["--use-angle=swiftshader", "--enable-unsafe-swiftshader"],
        )
        page = browser.new_page(viewport=SIZE)
        errors: list[str] = []
        page.on("pageerror", lambda error: errors.append(str(error)))
        page.goto(f"{server.base}/", wait_until="load")
        wait_for(page, "window.kidsGalaxy && window.kidsGalaxy.kidPlanets.size === 2", 20_000)
        wait_for(
            page,
            "[...window.kidsGalaxy.kidPlanets.values()].every((planet) => "
            "planet.mesh.material.userData.kidsGalaxyManifestStrokeSurface)",
            30_000,
        )
        page.wait_for_timeout(2000)

        print("\nthe graphics card goes away and comes back")
        page.evaluate(HOLD_STILL)
        before = picture(page)
        still = difference(before, picture(page), (0, 0, *before.size))
        check(still < 0.01, f"the wall holds still for the comparison ({still:.3f})")
        places = page.evaluate(
            """() => {
              const { kidPlanets, engine } = window.kidsGalaxy;
              const camera = engine.cameraController.camera;
              return [...kidPlanets.values()].map(({ mesh }) => {
                const at = mesh.position.clone().project(camera);
                return [(at.x + 1) / 2, (1 - at.y) / 2];
              });
            }"""
        )
        page.evaluate(TAKE_THE_CARD_AWAY)
        after = picture(page)

        width, height = before.size
        middle = (width // 2, height // 2)
        reach = height // 12
        parts = {
            "sky": (width - 200, height - 160, width, height),
            "sun": (middle[0] - reach, middle[1] - reach, middle[0] + reach, middle[1] + reach),
        }
        for index, (x, y) in enumerate(places, start=1):
            left, top = int(x * width), int(y * height)
            parts[f"planet {index}"] = (left - 14, top - 14, left + 14, top + 14)
        for name, box in parts.items():
            check(
                difference(before, after, box) < 1.0,
                f"the {name} looks the same (mean difference {difference(before, after, box):.2f} of 255)",
            )
        check(not errors, f"no page error ({errors[:3]})")
        browser.close()

    if FAILURES:
        print(f"\n{len(FAILURES)} graphics recovery check(s) FAILED")
        return 1
    print("\nThe wall recovers its whole picture.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

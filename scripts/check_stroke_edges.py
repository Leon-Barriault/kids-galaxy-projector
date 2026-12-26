#!/usr/bin/env python3
"""A brush stroke is clean from close by, and appears in the order it was drawn.

The arithmetic is checked in scripts/js/check_painted_strokes.mjs. This looks at
real pixels: a planet as large as two thirds of a 1080p wall, in both looks. The
edge of one long stroke is followed point by point, and its distance from the
smooth line through its neighbours is its roughness.
"""

from __future__ import annotations

# Checked before the third-party imports below, so a missing Playwright or
# Pillow reports one install command instead of a bare ModuleNotFoundError.
from _projector_deps import require as _require_projector_dependencies

_require_projector_dependencies()

import base64
import io
import json
import math

import httpx
from PIL import Image
from playwright.sync_api import sync_playwright

from check_projector import FAILURES, Server, check, chromium_executable, wait_for

BODY = "#f5f5f5"
RED = "#d50000"
BLUE = "#1565c0"
CANVAS = 1000
SIZE = 1080
PLANET = 720
# This drawing had 0.70 in the first look, and a staircase anyone could see.
ROUGHEST = 0.3


def drawing() -> bytes:
    """One long wavy stroke right across, and a second one lower down drawn after it."""

    def wave(middle: float) -> list[list[float]]:
        steps = [index / 60 for index in range(61)]
        return [
            [0.09 + 0.82 * step, middle + 0.045 * math.sin(step * 2 * math.pi)] for step in steps
        ]

    strokes = [
        {
            "stroke_id": name,
            "order": order,
            "color": colour,
            "width_px": 80,
            "width_normalized": 0.08,
            "points": wave(middle),
        }
        for order, (name, colour, middle) in enumerate(
            [("first", RED, 0.42), ("second", BLUE, 0.64)]
        )
    ]
    return json.dumps(
        {
            "version": 1,
            "coordinate_space": "normalized-canvas-v1",
            "canvas": {"width": CANVAS, "height": CANVAS},
            "background_color": BODY,
            "background_explicit": True,
            "strokes": strokes,
        }
    ).encode()


def upload(server: Server) -> str:
    png = io.BytesIO()
    Image.new("RGB", (64, 64), BODY).save(png, format="PNG")
    response = httpx.post(
        f"{server.base}/api/upload",
        files={
            "file": ("drawing.png", png.getvalue(), "image/png"),
            "manifest": ("drawing-manifest.json", drawing(), "application/json"),
        },
        data={"name": "Edges", "body_color": BODY},
        timeout=10,
    )
    response.raise_for_status()
    return response.json()["planet_id"]


# The planet alone, seen from the front, as large as in a visit. It is drawn off
# screen in one go, so the running wall is not in the picture.
CLOSE_BY = """
([id, size, planet, paintedUpTo]) => {
  const { renderer, kidPlanets, engine } = window.kidsGalaxy;
  const p = kidPlanets.get(id);
  const scene = engine.snapshotPublisher.createExportScene(p);
  const camera = engine.cameraController.camera.clone();
  camera.aspect = 1;
  camera.fov = 20;
  const distance = 1.05 / Math.sin(Math.atan((planet / size) * Math.tan((10 * Math.PI) / 180)));
  scene.children[0].rotation.set(0, 0, 0);
  camera.position.set(0, 0, distance);
  camera.lookAt(0, 0, 0);
  camera.updateProjectionMatrix();
  p.strokeReveal.uPaintedUpTo.value = paintedUpTo;
  const pixelRatio = renderer.getPixelRatio();
  const { width, height } = renderer.domElement;
  try {
    renderer.setPixelRatio(1);
    renderer.setSize(size, size, false);
    renderer.render(scene, camera);
    return renderer.domElement.toDataURL('image/png').split(',')[1];
  } finally {
    p.strokeReveal.uPaintedUpTo.value = 1;
    renderer.setPixelRatio(pixelRatio);
    renderer.setSize(width / pixelRatio, height / pixelRatio, false);
    engine.snapshotPublisher.disposeExportScene(scene);
  }
}
"""


def picture(page, planet_id: str, painted_up_to: float = 1.0) -> Image.Image:
    data = page.evaluate(CLOSE_BY, [planet_id, SIZE, PLANET, painted_up_to])
    return Image.open(io.BytesIO(base64.b64decode(data))).convert("RGB")


def paint_at(pixel: tuple[int, int, int]) -> float:
    """0 on the pale planet, 1 on a strong colour, in between on the edge of a stroke."""
    return (max(pixel) - min(pixel)) / max(1, max(pixel))


def upper_edge(image: Image.Image, column: int, rows: range) -> float | None:
    """The row where the planet turns into the stroke, between two pixels if need be."""
    before = paint_at(image.getpixel((column, rows.start)))
    for row in rows[1:]:
        now = paint_at(image.getpixel((column, row)))
        if before < 0.4 <= now:
            return row - 1 + (0.4 - before) / (now - before)
        before = now
    return None


def roughness(image: Image.Image) -> tuple[float, int]:
    """How far the edge of the upper stroke strays from the line through its neighbours."""
    middle = SIZE // 2
    columns = range(middle - 230, middle + 231)
    edge = [upper_edge(image, column, range(middle - 300, middle + 60)) for column in columns]
    reach = 8
    strays = []
    for index in range(reach, len(edge) - reach):
        nearby = edge[index - reach : index + reach + 1]
        if any(row is None for row in nearby):
            continue
        # A straight line through the neighbours, so a slope is not roughness.
        mean = sum(nearby) / len(nearby)
        strays.append(edge[index] - mean)
    if not strays:
        return math.inf, 0
    return math.sqrt(sum(stray * stray for stray in strays) / len(strays)), len(strays)


def share_of(image: Image.Image, colour: str) -> float:
    """Share of the planet that shows this colour, whatever the light does to it."""
    target = [int(colour[index : index + 2], 16) for index in (1, 3, 5)]
    strongest = target.index(max(target))
    side = SIZE // 6
    small = image.resize((side, side)).load()
    seen = [small[column, row] for row in range(side) for column in range(side)]
    painted = [pixel for pixel in seen if paint_at(pixel) > 0.45]
    return sum(pixel.index(max(pixel)) == strongest for pixel in painted) / len(seen)


def main() -> int:
    FAILURES.clear()
    with Server() as server:
        planet_id = upload(server)
        with sync_playwright() as playwright:
            browser = playwright.chromium.launch(
                executable_path=chromium_executable(),
                args=["--use-gl=swiftshader", "--enable-unsafe-swiftshader"],
            )
            page = browser.new_page(viewport={"width": 640, "height": 360})
            errors: list[str] = []
            page.on("pageerror", lambda error: errors.append(str(error)))
            page.on(
                "console",
                lambda message: errors.append(message.text) if message.type == "error" else None,
            )
            page.goto(f"{server.base}/", wait_until="load")

            for look, name in (("front-view", "like the drawing"), ("classic", "classic")):
                server.update_behavior(planet_rendering=look)
                wait_for(
                    page,
                    f"window.kidsGalaxy?.kidPlanets?.get('{planet_id}')?.fullBody && "
                    f"window.kidsGalaxy.kidPlanets.get('{planet_id}').mesh.material.userData"
                    f".kidsGalaxyPlanetRendering === '{look}'",
                    30_000,
                )
                print(f"\n{name}")
                image = picture(page, planet_id)
                image.save(f"artifacts/stroke-edges-{look}.png")
                rough, points = roughness(image)
                check(points > 300, f"the edge can be followed across the planet ({points} points)")
                check(
                    rough < ROUGHEST,
                    f"it is smooth from close by ({rough:.2f} pixels from its own line)",
                )

            print("\nin the order they were drawn")
            server.update_behavior(planet_rendering="front-view")
            wait_for(
                page,
                f"window.kidsGalaxy.kidPlanets.get('{planet_id}')?.mesh?.material?.userData"
                "?.kidsGalaxyPlanetRendering === 'front-view' && "
                f"window.kidsGalaxy.kidPlanets.get('{planet_id}').fullBody",
                30_000,
            )
            # A planet that just arrived holds its times; this one was here before.
            page.evaluate(
                """
                async (id) => {
                  const p = window.kidsGalaxy.kidPlanets.get(id);
                  const { armStrokeReplay } = await import('/static/projector/StrokeReplay.js');
                  armStrokeReplay(p);
                }
                """,
                planet_id,
            )
            shares = {
                moment: (share_of(shot, RED), share_of(shot, BLUE))
                for moment, shot in (
                    (moment, picture(page, planet_id, moment)) for moment in (0.0, 0.5, 1.0)
                )
            }
            full_red, full_blue = shares[1.0]
            check(
                full_red > 0.03 and full_blue > 0.03,
                f"both strokes end up on the planet ({shares[1.0]})",
            )
            check(max(shares[0.0]) < 0.002, f"it starts bare, without outlines ({shares[0.0]})")
            check(
                shares[0.5][0] > full_red * 0.95 and shares[0.5][1] < full_blue * 0.05,
                f"halfway the first stroke is there and the second is not ({shares[0.5]})",
            )
            check(not errors, f"browser console remains clean ({errors})")
            browser.close()

    if FAILURES:
        print(f"\n{len(FAILURES)} stroke edge check(s) failed")
        return 1
    print("\nStroke edge checks passed")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

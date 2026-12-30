#!/usr/bin/env python3
"""Take the pictures of the tablets from the real wall.

A child picks a shape and friends from these pictures, so they are the things the
wall shows, photographed one at a time on nothing. Run this again after a change to
the wall, then commit what changed:

    python scripts/capture_tablet_pictures.py
"""

from __future__ import annotations

import io
import json
import os
import shutil
import sys

from _projector_deps import require as _require_projector_dependencies

_require_projector_dependencies()

from PIL import Image, ImageChops, ImageMath
from playwright.sync_api import Page, Route, sync_playwright

from check_projector import REPO_ROOT, Server, chromium_executable

KID = REPO_ROOT / "android" / "app" / "src" / "main" / "res" / "drawable-nodpi"
BOTH_TABLETS = REPO_ROOT / "android" / "look" / "src" / "main" / "res" / "drawable-nodpi"
SKY = REPO_ROOT / "houston" / "static" / "manager" / "sky.webp"

#: Every shape in a colour of its own, without a drawing.
SHAPES = {
    "classic": {"body_color": "#4f9df0"},
    "ringed": {"body_color": "#f2a65a", "ring_color": "#c9a7ff"},
    "cratered": {"body_color": "#a9a4c9", "crater_color": "#6b6496"},
    "spiky": {"body_color": "#6cc05a", "mountain_color": "#8d6e63"},
}
#: Craters and mountains follow the name of a planet. These show theirs well.
NAMES = {"classic": "classic", "ringed": "ringed", "cratered": "c-cratered", "spiky": "a-spiky"}
#: Half the edge of a picture, where the planet's own radius is 1.05. PlanetShapes.kt
#: draws the pictures at the size these numbers give, so all planets are as large.
FRAMES = {"classic": 1.14, "ringed": 2.26, "cratered": 1.24, "spiky": 1.5}
FRIENDS = ("moon", "stars", "satellite", "astronaut")
SIZES = {"classic": 400, "ringed": 720, "cratered": 440, "spiky": 520}
FRIEND_SIZE = 400
#: Drawn this much larger, for smooth edges.
FINER = 2

STUDIO = """
async (frames) => {
  const THREE = await import('three');
  const { engine, renderer } = window.kidsGalaxy;
  const projector = document.querySelector('script[type=module]').src.replace('galaxy.js', 'projector/');
  const { studioEnvironment } = await import(`${projector}StudioEnvironment.js`);
  const { showFriend } = await import(`${projector}FriendShapes.js`);
  engine.lifecycle.pause();
  document.querySelectorAll('body > :not(#canvas-container):not(script)').forEach((one) => one.remove());

  const planetOf = (style) =>
    [...window.kidsGalaxy.kidPlanets.values()].find((one) => one.style === style);

  const shape = (style) => {
    const planet = planetOf(style);
    const group = new THREE.Group();
    planet.showFullBody(true);
    const body = planet.mesh.clone(true);
    body.position.set(0, 0, 0);
    body.rotation.set(0.08, 0, 0);
    body.scale.setScalar(1);
    body.children
      .filter((child) => child.userData.kidsGalaxyAtmosphereRim)
      .forEach((child) => body.remove(child));
    group.add(body);
    for (const decoration of planet.decorations) {
      const ring = decoration.clone(true);
      ring.position.set(0, 0, 0);
      ring.rotation.set(-Math.PI / 2 + 0.34, 0, 0);
      const tilt = new THREE.Quaternion().setFromAxisAngle(new THREE.Vector3(0, 0, 1), -0.2);
      ring.quaternion.premultiply(tilt);
      // The dust is as dense as in the wide view, where a grain is never under a pixel.
      ring.children.filter((layer) => layer.isPoints).forEach((dust) => { dust.material.size = 0.036; });
      group.add(ring);
    }
    return { object: group, half: frames[style] };
  };

  const friend = (kind) => {
    const object = planetOf('classic').createCompanion(kind);
    showFriend(object, true);
    object.traverse(({ material }) => {
      if (!material?.isMeshStandardMaterial) return;
      Object.assign(material, { envMap: studioEnvironment(renderer), envMapIntensity: 0.55 });
    });
    if (kind === 'satellite') {
      object.children[0].rotation.y = 0;
      object.rotation.set(0.1, 0.5, -0.35);
    }
    if (kind === 'astronaut') object.rotation.set(0.05, 0.3, 0);
    object.updateMatrixWorld(true);
    const { center, radius } = new THREE.Box3().setFromObject(object).getBoundingSphere(new THREE.Sphere());
    object.position.sub(center);
    // The moon fills its ball, and the rope of the astronaut may come near the edge.
    return { object, half: radius * ({ moon: 0.62, astronaut: 0.8 }[kind] ?? 0.92) };
  };

  window.photograph = (name, background) => {
    const { object, half } = name in frames ? shape(name) : friend(name);
    const scene = new THREE.Scene();
    scene.background = new THREE.Color(background);
    scene.add(object, new THREE.AmbientLight(0xb9c8ff, 0.5));
    const key = new THREE.DirectionalLight(0xfff1dc, 3.1);
    key.position.set(-3, 3.2, 3.4);
    const fill = new THREE.DirectionalLight(0x9db8ff, 0.7);
    fill.position.set(4, -1, 2);
    scene.add(key, fill);
    const camera = new THREE.PerspectiveCamera(22, 1, 0.01, 100);
    const distance = half / Math.sin((11 * Math.PI) / 180);
    camera.position.set(0, distance * 0.14, distance * 0.99);
    camera.lookAt(0, 0, 0);
    renderer.setRenderTarget(null);
    renderer.render(scene, camera);
  };
}
"""


def plain_drawing(colour: str) -> bytes:
    """A planet without a drawing. One dot in its own colour, because a drawing is never empty."""
    return json.dumps(
        {
            "version": 1,
            "coordinate_space": "normalized-canvas-v1",
            "canvas": {"width": 1000, "height": 1000},
            "background_color": colour,
            "background_explicit": True,
            "strokes": [
                {
                    "order": 0,
                    "color": colour,
                    "width_px": 20,
                    "width_normalized": 0.02,
                    "points": [[0.5, 0.96], [0.505, 0.962], [0.51, 0.96]],
                }
            ],
        }
    ).encode()


def with_steady_names(route: Route) -> None:
    """The server names a planet by chance. Take the name from above, so nothing moves."""
    answer = route.fetch()
    gallery = answer.json()
    for planet in gallery["planets"]:
        planet["id"] = planet["name"]
    route.fulfill(response=answer, json=gallery)


def photograph(page: Page, name: str, background: int) -> Image.Image:
    # The second picture has everything the graphics card had to fetch for the first.
    page.evaluate(
        """async ([name, background]) => {
          for (let picture = 0; picture < 2; picture += 1) {
            window.photograph(name, background);
            await new Promise((ready) => requestAnimationFrame(ready));
          }
          window.photograph(name, background);
        }""",
        [name, background],
    )
    return Image.open(io.BytesIO(page.screenshot())).convert("RGB")


def alone(page: Page, name: str) -> Image.Image:
    """Once on black and once on white: what differs is how much one sees through it."""
    black, white = photograph(page, name, 0x000000), photograph(page, name, 0xFFFFFF)
    through = ImageChops.subtract(white, black).split()
    alpha = ImageChops.invert(ImageChops.lighter(ImageChops.lighter(*through[:2]), through[2]))
    colours = [
        ImageMath.lambda_eval(
            lambda args: args["convert"](args["min"](args["c"] * 255 / args["max"](args["a"], 1), 255), "L"),
            c=channel,
            a=alpha,
        )
        for channel in black.split()
    ]
    return Image.merge("RGBA", (*colours, alpha))


def main() -> int:
    KID.mkdir(parents=True, exist_ok=True)
    BOTH_TABLETS.mkdir(parents=True, exist_ok=True)
    software = [] if os.environ.get("KIDS_GALAXY_GPU") else ["--use-angle=swiftshader"]
    with Server() as server, sync_playwright() as playwright:
        server.update_behavior(mode="manual", manual_theme="default", planet_rendering="front-view")
        for style, colours in SHAPES.items():
            drawing = plain_drawing(colours["body_color"])
            server.upload(NAMES[style], manifest=drawing, style=style, **colours)
        browser = playwright.chromium.launch(
            executable_path=chromium_executable(),
            args=[*software, "--enable-unsafe-swiftshader", "--ignore-gpu-blocklist"],
        )
        page = browser.new_page()
        page.route("**/api/planets?*", with_steady_names)
        page.route("**/api/events", lambda route: route.abort())
        # The astronaut that waves.
        page.goto(f"{server.base}/?astronaut=1")
        page.wait_for_function(
            "(count) => [...(window.kidsGalaxy?.kidPlanets.values() ?? [])]"
            ".filter((one) => one.isFinished).length === count",
            arg=len(SHAPES),
            timeout=120_000,
        )
        page.evaluate(STUDIO, FRAMES)
        for name in (*SHAPES, *FRIENDS):
            size = SIZES.get(name, FRIEND_SIZE)
            page.set_viewport_size({"width": size * FINER, "height": size * FINER})
            picture = alone(page, name).resize((size, size), Image.LANCZOS)
            kind = "shape" if name in SHAPES else "friend"
            picture.save(KID / f"{kind}_{name}.webp", quality=88, method=6)
            print(f"{kind} {name}", flush=True)
        browser.close()
    # Both tablets show the sky of the manager page.
    shutil.copyfile(SKY, BOTH_TABLETS / "look_sky.webp")
    return 0


if __name__ == "__main__":
    sys.exit(main())

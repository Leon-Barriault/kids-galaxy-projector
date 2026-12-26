#!/usr/bin/env python3
"""Take the pictures of the manager page from the real wall.

The Sky tab shows every theme, and both ways a drawing can lie on a planet. Run
this again after a change to the wall, then commit what changed:

    python scripts/capture_manager_pictures.py
"""

from __future__ import annotations

import io
import json
import math
import os
import sys

from _projector_deps import require as _require_projector_dependencies

_require_projector_dependencies()

import httpx
from PIL import Image
from playwright.sync_api import Page, sync_playwright

from check_projector import REPO_ROOT, Server, chromium_executable

PAGE = REPO_ROOT / "pi-server" / "static" / "manager"
THEMES = (
    *("default", "new-year", "family-day", "easter", "fete-nationale", "canada-day"),
    *("thanksgiving", "halloween", "remembrance-day", "christmas", "night-sky"),
)
LOOKS = ("classic", "front-view")
SKY = [
    {"colour": (30, 111, 217)},
    {"colour": (248, 187, 217), "style": "ringed", "ring_color": "#ffd54f"},
    {"colour": (123, 192, 67), "style": "spiky", "mountain_color": "#ff8f00"},
    {"colour": (255, 214, 0)},
    {"colour": (225, 245, 254), "style": "cratered", "crater_color": "#4fc3f7"},
    {"colour": (173, 20, 87), "companions": "moon"},
    {"colour": (62, 39, 35), "style": "cratered", "crater_color": "#ff5722"},
    {"colour": (26, 35, 126)},
]


def smile() -> bytes:
    """A face shows at a glance what each look does with a drawing."""

    def arc(cx: float, cy: float, rx: float, ry: float, start: float, end: float) -> list:
        steps = [start + (end - start) * i / 30 for i in range(31)]
        return [[round(cx + rx * math.cos(a), 4), round(cy + ry * math.sin(a), 4)] for a in steps]

    marks = [
        ("#263238", 0.05, arc(0.385, 0.4, 0.024, 0.024, 0, 2 * math.pi)),
        ("#263238", 0.05, arc(0.615, 0.4, 0.024, 0.024, 0, 2 * math.pi)),
        ("#d32f2f", 0.04, arc(0.5, 0.56, 0.17, 0.13, 0.05 * math.pi, 0.95 * math.pi)),
        ("#ff8a80", 0.06, arc(0.29, 0.54, 0.02, 0.02, 0, 2 * math.pi)),
        ("#ff8a80", 0.06, arc(0.71, 0.54, 0.02, 0.02, 0, 2 * math.pi)),
    ]
    return json.dumps(
        {
            "version": 1,
            "coordinate_space": "normalized-canvas-v1",
            "canvas": {"width": 1000, "height": 1000},
            "background_color": "#ffd600",
            "background_explicit": True,
            "strokes": [
                {
                    "order": order,
                    "color": colour,
                    "width_px": width * 1000,
                    "width_normalized": width,
                    "points": points,
                }
                for order, (colour, width, points) in enumerate(marks)
            ],
        }
    ).encode()


def wait_for_wall(page: Page, planets: int) -> None:
    page.wait_for_function(
        "(count) => window.kidsGalaxy?.kidPlanets.size === count", arg=planets, timeout=60_000
    )
    page.evaluate(
        "Promise.all([...window.kidsGalaxy.kidPlanets.values()].map((one) => one.surfaceReady))"
    )


def themes(browser) -> None:
    folder = PAGE / "themes"
    folder.mkdir(exist_ok=True)
    with Server() as server:
        for number, planet in enumerate(SKY):
            server.upload(f"{number}", **planet)
        server.update_behavior(mode="manual", manual_theme="default", clean_wall=True)
        page = browser.new_page(viewport={"width": 1280, "height": 800})
        page.goto(server.base)
        wait_for_wall(page, len(SKY))
        for theme in THEMES:
            server.update_behavior(manual_theme=theme)
            page.wait_for_function(
                "(name) => window.kidsGalaxy.engine.behaviorController.current?.theme === name",
                arg=theme,
                timeout=30_000,
            )
            page.wait_for_timeout(2_500)
            picture = Image.open(io.BytesIO(page.screenshot())).convert("RGB")
            picture.resize((480, 300), Image.LANCZOS).save(folder / f"{theme}.webp", quality=80)
            print(f"theme {theme}", flush=True)
        page.close()


def looks(browser) -> None:
    folder = PAGE / "looks"
    folder.mkdir(exist_ok=True)
    for look in LOOKS:
        with Server() as server:
            server.update_behavior(planet_rendering=look)
            planet = server.upload("", colour=(255, 214, 0), manifest=smile())
            page = browser.new_page(viewport={"width": 640, "height": 400})
            page.goto(server.base)
            picture = f"{server.base}/api/admin/planets/{planet}/preview.png"
            for _ in range(120):
                answer = httpx.get(picture, timeout=20)
                if answer.headers["X-Kids-Galaxy-Render-Source"] == "webgl":
                    break
                page.wait_for_timeout(500)
            else:
                raise RuntimeError("the wall did not send its picture of the planet")
            face = Image.open(io.BytesIO(answer.content)).convert("RGBA")
            face = face.crop(face.getchannel("A").point(lambda a: 255 * (a > 8)).getbbox())
            face.thumbnail((240, 240), Image.LANCZOS)
            face.save(folder / f"{look}.webp", quality=85)
            print(f"look {look}", flush=True)
            page.close()


def main() -> int:
    software = [] if os.environ.get("KIDS_GALAXY_GPU") else ["--use-angle=swiftshader"]
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(
            executable_path=chromium_executable(),
            args=[*software, "--enable-unsafe-swiftshader", "--ignore-gpu-blocklist"],
        )
        themes(browser)
        looks(browser)
        browser.close()
    return 0


if __name__ == "__main__":
    sys.exit(main())

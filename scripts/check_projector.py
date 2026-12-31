#!/usr/bin/env python3
"""Core real-browser smoke test for the current projector runtime.

The drawing manifest is the single rendering contract. Focused visual scripts
own detailed appearance assertions; this file protects composition, WebGL,
planet features, and live lifecycle behavior without pinning obsolete renderers.
"""

from __future__ import annotations

# Checked before the third-party imports below, so a missing Playwright or
# Pillow reports one install command instead of a bare ModuleNotFoundError.
from _projector_deps import require as _require_projector_dependencies

_require_projector_dependencies()

import contextlib
import io
import json
import os
import shutil
import socket
import subprocess
import sys
import tempfile
import time
from pathlib import Path

import httpx
from PIL import Image, ImageDraw
from playwright.sync_api import sync_playwright

REPO_ROOT = Path(__file__).resolve().parent.parent
SERVER_DIR = REPO_ROOT / "houston"


def chromium_executable() -> str | None:
    """Launch the full Chromium available on this host.

    KIDS_GALAXY_CHROMIUM points the checks at an installed Chrome instead -
    handy on a Windows or macOS workstation where Playwright's own build has
    not been downloaded.
    """
    override = os.environ.get("KIDS_GALAXY_CHROMIUM")
    if override:
        return override
    builds = sorted(Path("/opt/pw-browsers").glob("chromium-*/chrome-linux/chrome"))
    return str(builds[-1]) if builds else None


def free_port() -> int:
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        return sock.getsockname()[1]


def png_bytes(colour: tuple[int, int, int]) -> bytes:
    buffer = io.BytesIO()
    Image.new("RGB", (64, 64), colour).save(buffer, format="PNG")
    return buffer.getvalue()


def kid_style_png_bytes() -> bytes:
    """Representative archival PNG; the manifest remains rendering authority."""
    image = Image.new("RGB", (64, 64), (33, 150, 243))
    draw = ImageDraw.Draw(image)
    draw.line(
        [(1, 15), (13, 11), (26, 17), (39, 13), (52, 19), (63, 15)],
        fill=(76, 175, 80),
        width=10,
        joint="curve",
    )
    draw.line(
        [(3, 45), (17, 39), (31, 45), (46, 40), (62, 46)],
        fill=(255, 235, 59),
        width=8,
        joint="curve",
    )
    draw.ellipse((38, 24, 55, 36), fill=(255, 152, 0))
    buffer = io.BytesIO()
    image.save(buffer, format="PNG")
    return buffer.getvalue()


def _hex_colour(colour: tuple[int, int, int]) -> str:
    return "#{:02x}{:02x}{:02x}".format(*colour)


def drawing_manifest_bytes(background: str) -> bytes:
    """Small modern tablet-equivalent manifest used by shared browser fixtures."""
    payload = {
        "version": 1,
        "coordinate_space": "normalized-canvas-v1",
        "canvas": {"width": 64, "height": 64},
        "background_color": background.lower(),
        "background_explicit": True,
        "strokes": [
            {
                "order": 0,
                "color": "#7b1fa2",
                "width_px": 8,
                "width_normalized": 0.125,
                "points": [[0.12, 0.16], [0.5, 0.18], [0.88, 0.15]],
            },
            {
                "order": 1,
                "color": "#f57c00",
                "width_px": 7,
                "width_normalized": 0.109375,
                "points": [[0.18, 0.43], [0.5, 0.46], [0.82, 0.42]],
            },
            {
                "order": 2,
                "color": "#43a047",
                "width_px": 6,
                "width_normalized": 0.09375,
                "points": [[0.49, 0.58], [0.52, 0.74], [0.5, 0.9]],
            },
        ],
        "raster": {
            "background_fill": "solid",
            "stroke_cap": "round",
            "stroke_join": "round",
            "stroke_order": "oldest-to-newest",
        },
    }
    return json.dumps(payload).encode()


class Server:
    """Disposable local FastAPI server used by projector browser contracts."""

    #: A check can run the server another way, and send as another client.
    environment: dict[str, str] = {}
    headers: dict[str, str] = {}

    def __init__(self) -> None:
        self.port = free_port()
        self.root = Path(tempfile.mkdtemp(prefix="kg-projector-"))
        self.uploads = self.root / "uploads"
        self.state = self.root / "state"
        self.base = f"http://127.0.0.1:{self.port}"
        self._process: subprocess.Popen | None = None
        self._log = None

    def __enter__(self) -> "Server":
        env = {
            **os.environ,
            "PYTHONPATH": str(SERVER_DIR),
            "UPLOAD_DIR": str(self.uploads),
            "STATE_DIR": str(self.state),
            "STATIC_DIR": str(SERVER_DIR / "static"),
            "RATE_LIMIT_SECONDS": "0",
            "ENVIRONMENT": "development",
            "ADVERTISE": "false",
            "INSECURE_DEV": "1",
            **self.environment,
        }
        self._log = tempfile.NamedTemporaryFile(  # noqa: SIM115 - closed in __exit__
            mode="w+", suffix=".log", prefix="kg-server-", delete=False
        )
        self._process = subprocess.Popen(
            [sys.executable, "-m", "uvicorn", "main:app", "--port", str(self.port)],
            cwd=SERVER_DIR,
            env=env,
            stdout=self._log,
            stderr=subprocess.STDOUT,
        )
        deadline = time.time() + 30
        while time.time() < deadline:
            if self._process.poll() is not None:
                break
            try:
                answers = httpx.get(f"{self.base}/health", timeout=1).status_code == 200
            except httpx.HTTPError:
                answers = False
            if answers:
                self.prepare()
                return self
            time.sleep(0.2)

        self._log.flush()
        detail = Path(self._log.name).read_text(encoding="utf-8", errors="replace").strip()
        raise RuntimeError(
            "server did not start"
            + (f"; last output:\n{detail[-2000:]}" if detail else " and logged nothing")
        )

    def prepare(self) -> None:
        """Keep the camera in the wide view and the words on the wall for these checks.

        check_planet_visits.py lets the camera travel and the words go.
        """
        self.update_behavior(planet_visits=False, newest_name_seconds=0)

    def __exit__(self, *_exc: object) -> None:
        if self._process:
            self._process.terminate()
            self._process.wait(timeout=10)
        if self._log:
            self._log.close()
            # Windows keeps the file locked a moment after the server exits.
            with contextlib.suppress(PermissionError):
                Path(self._log.name).unlink(missing_ok=True)
            self._log = None
        shutil.rmtree(self.root, ignore_errors=True)

    def upload(
        self,
        name: str,
        colour: tuple[int, int, int] = (200, 30, 30),
        artwork: bytes | None = None,
        manifest: bytes | None = None,
        **design: str,
    ) -> str:
        """Upload a planet, optionally with a caller-supplied drawing manifest.

        The manifest is not optional at the API - /api/upload declares it
        File(...) - and the manifest stroke surface is installed outermost, so
        whatever is sent here is what the projector renders. A caller passing
        rich `artwork` and letting this build the default three-stroke manifest
        is therefore uploading a picture that will never be drawn: the generic
        manifest wins. Scripts whose fixture *is* the drawing need to pass both.
        """
        background = design.get("body_color") or _hex_colour(colour)
        response = httpx.post(
            f"{self.base}/api/upload",
            files={
                "file": (
                    "planet.png",
                    artwork if artwork is not None else png_bytes(colour),
                    "image/png",
                ),
                "manifest": (
                    "drawing-manifest.json",
                    manifest if manifest is not None else drawing_manifest_bytes(background),
                    "application/json",
                ),
            },
            data={"name": name, **design},
            headers=self.headers,
            timeout=10,
        )
        response.raise_for_status()
        return response.json()["planet_id"]

    def delete(self, planet_id: str) -> int:
        return httpx.delete(f"{self.base}/api/planets/{planet_id}", timeout=10).status_code

    def clear(self) -> int:
        return httpx.delete(f"{self.base}/api/planets", timeout=10).status_code

    def update_behavior(self, **overrides) -> dict:
        settings = httpx.get(f"{self.base}/api/behavior", timeout=10).json()["settings"]
        settings.update(overrides)
        response = httpx.put(f"{self.base}/api/behavior", json=settings, timeout=10)
        response.raise_for_status()
        return response.json()


FAILURES: list[str] = []


def check(condition: bool, description: str) -> None:
    print(f"  {'PASS' if condition else 'FAIL'}  {description}")
    if not condition:
        FAILURES.append(description)


def wait_for(page, expression: str, timeout_ms: int = 8000) -> None:
    try:
        page.wait_for_function(expression, timeout=timeout_ms)
    except Exception:  # noqa: BLE001 - check() reports the useful failure
        pass


def words_on_wall(page) -> dict:
    """The words a visitor can read on the wall now, by the id of their place."""
    return page.evaluate(
        """
        () => Object.fromEntries(
          ['badge', 'kicker', 'planet-name', 'status']
            .map((id) => document.getElementById(id))
            .filter((place) => place && place.checkVisibility() && place.innerText.trim())
            .map((place) => [place.id, place.innerText.trim()]),
        )
        """
    )


def frames_reaching_the_screen(page, frames: int = 20) -> dict:
    """Count render() calls by destination over a run of animation frames.

    The freeze this guards against kept requestAnimationFrame and the scene
    graph perfectly healthy while every frame was drawn into an off-screen
    target, so nothing reached the glass. `renderer.info.render.frame` cannot
    see it: that counter is incremented inside render() before the draw and
    advances identically whether the destination is the canvas or a texture.
    Sampling `getRenderTarget()` between frames cannot see it either, because a
    capture that binds a target and restores it afterwards reads as null from
    the outside on every sample.

    Wrapping render() for a moment answers the question directly - how many
    draws went to the screen, and how many went somewhere else. Screenshots used
    to answer it, at the cost of waiting on a compositor that is unreliable
    under CI's software renderer. The wrapper is removed again in a finally, so
    a failure part-way through cannot leave the projector instrumented.
    """
    return page.evaluate(
        """
        async (frameCount) => {
          const renderer = window.kidsGalaxy.renderer;
          const original = renderer.render;
          let toScreen = 0;
          let toTarget = 0;
          renderer.render = function (scene, camera) {
            if (this.getRenderTarget() === null) toScreen += 1;
            else toTarget += 1;
            return original.call(this, scene, camera);
          };
          try {
            await new Promise((resolve) => {
              let seen = 0;
              const tick = () => {
                seen += 1;
                if (seen >= frameCount) resolve();
                else requestAnimationFrame(tick);
              };
              requestAnimationFrame(tick);
            });
          } finally {
            renderer.render = original;
          }
          return { toScreen, toTarget };
        }
        """,
        frames,
    )


def seen_on_wall(page) -> dict:
    """How far towards the edge of the wall any planet gets during its whole turn, and how small."""
    return page.evaluate(
        """
        () => {
          const { kidPlanets, engine } = window.kidsGalaxy;
          const { camera } = engine.cameraController;
          camera.updateMatrixWorld(true);
          const slope = Math.tan((camera.fov * Math.PI) / 360);
          const seen = { reach: 0, smallest: Infinity };
          for (const planet of kidPlanets.values()) {
            for (let step = 0; step < 180; step += 1) {
              const turn = (Math.PI * 2) / planet.n;
              const at = engine.animator.positionOnOrbit(planet, (step / 180) * turn).clone();
              const half = Math.tan(Math.asin(1.05 / at.distanceTo(camera.position))) / slope;
              at.project(camera);
              seen.reach = Math.max(
                seen.reach, Math.abs(at.x) + half / camera.aspect, Math.abs(at.y) + half);
              seen.smallest = Math.min(seen.smallest, half * 1080);
            }
          }
          return seen;
        }
        """
    )


def planet_ids(page) -> list[str]:
    return page.evaluate("Array.from(window.kidsGalaxy.kidPlanets.keys())")


def core_render_state(page, planet_id: str) -> dict:
    return page.evaluate(
        """
        (id) => {
          const kg = window.kidsGalaxy;
          const p = kg.kidPlanets.get(id);
          const g = kg.engine.galaxyScene;
          const m = p.mesh.material;
          // Relief now lives in the vertices rather than in a displacementMap,
          // so it is measured off the geometry. A normal that has swung away
          // from radial is the load-bearing number: on a smooth sphere every
          // normal is radial, and a displacementMap leaves them that way because
          // three.js does not recompute normals after displacing.
          // The wide view shows a light body; the full one is for a close look.
          const body = p.fullBody;
          const relief = (() => {
            const position = body.attributes.position;
            const normal = body.attributes.normal;
            let minRadius = Infinity;
            let maxRadius = 0;
            let maxTilt = 0;
            for (let i = 0; i < position.count; i += 1) {
              const x = position.getX(i);
              const y = position.getY(i);
              const z = position.getZ(i);
              const r = Math.sqrt(x * x + y * y + z * z);
              if (r < minRadius) minRadius = r;
              if (r > maxRadius) maxRadius = r;
              if (!normal || r === 0) continue;
              const dot = (x * normal.getX(i) + y * normal.getY(i) + z * normal.getZ(i)) / r;
              const tilt = Math.acos(Math.min(1, Math.max(-1, dot)));
              if (tilt > maxTilt) maxTilt = tilt;
            }
            return { minRadius, maxRadius, maxNormalTiltDeg: (maxTilt * 180) / Math.PI };
          })();
          return {
            pipeline: kg.renderPipeline || [],
            qualityProfile: g.renderer.userData.kidsGalaxyQualityProfile,
            material: m.type,
            widthSegments: body.parameters.widthSegments,
            heightSegments: body.parameters.heightSegments,
            shownTriangles: p.mesh.geometry.index.count / 3,
            strokeLight: Boolean(m.normalMap) && m.normalMapType === 1,
            manifest: Boolean(p.drawingManifest),
            manifestSurface: Boolean(m.userData.kidsGalaxyManifestStrokeSurface),
            projectionMode: m.userData.kidsGalaxyDesignProjectionMode || '',
            strokeCount: m.userData.kidsGalaxyEmbossedStrokeCount || 0,
            layerLevels: m.userData.kidsGalaxyEmbossLayerLevels || [],
            background: p.mesh.userData.kidsGalaxyManifestBackground || '',
            beveledRelief: Boolean(body.userData?.kidsGalaxyBeveledRelief),
            reliefDepth: relief.maxRadius - relief.minRadius,
            reliefFraction: (relief.maxRadius - relief.minRadius) / relief.minRadius,
            maxNormalTiltDeg: relief.maxNormalTiltDeg,
            occlusionMap: Boolean(m.aoMap),
            // Paint is raised by moving vertices now. A displacement map on top
            // of already-displaced geometry would raise every stroke twice, so
            // its absence is the assertion, not its presence.
            displacement: Boolean(m.displacementMap),
            bump: Boolean(m.bumpMap),
            roughness: m.roughness,
            metalness: m.metalness,
            clearcoat: m.clearcoat || 0,
            roughnessMap: Boolean(m.roughnessMap),
            environmentLit: Boolean(m.envMap),
            // The projector page loads three as an ES module, so THREE is not a
            // global here and the constant has to be compared by value.
            // NeutralToneMapping is 7 in the vendored build; ACESFilmic was 4.
            toneMapping: g.renderer.toneMapping,
            toneMappingExposure: g.renderer.toneMappingExposure,
            shadows: g.renderer.shadowMap.enabled,
            sunCastsShadow: g.sunLight.castShadow,
            internalWidth: g.renderer.userData.kidsGalaxyInternalWidth,
            internalHeight: g.renderer.userData.kidsGalaxyInternalHeight,
          };
        }
        """,
        planet_id,
    )


def saturn_ring_state(page, planet_id: str) -> dict:
    return page.evaluate(
        """
        (id) => {
          const p = window.kidsGalaxy.kidPlanets.get(id);
          const ring = p.decorations.find((d) => d.userData?.kidsGalaxySaturnParticleRing);
          const layers = ring?.children || [];
          const speeds = layers
            .map((layer) => layer.userData?.kidsGalaxyRingAngularSpeed || 0)
            .filter((speed) => speed > 0);
          return {
            present: Boolean(ring),
            solid: ring?.userData?.kidsGalaxyRingIsSolid,
            differential: Boolean(ring?.userData?.kidsGalaxyDifferentialRotation),
            particles: ring?.userData?.kidsGalaxyRingParticleCount || 0,
            cassiniGap: ring?.userData?.cassiniGap || null,
            distinctSpeeds: new Set(speeds).size,
            ice: layers.some((layer) => layer.userData?.kidsGalaxyRingParticleKind === 'ice'),
            rock: layers.some((layer) => layer.userData?.kidsGalaxyRingParticleKind === 'rock'),
            dust: layers.some((layer) => layer.userData?.kidsGalaxySaturnDust),
          };
        }
        """,
        planet_id,
    )


def crater_state(page, planet_id: str) -> list[dict]:
    return page.evaluate(
        """
        (id) => {
          const p = window.kidsGalaxy.kidPlanets.get(id);
          const craters = [];
          p.mesh.traverse((object) => {
            if (!object.userData?.kidsGalaxyCrater) return;
            let bowl = false;
            let rim = false;
            object.traverse((child) => {
              bowl ||= Boolean(child.geometry?.userData?.kidsGalaxyCraterBowl);
              rim ||= Boolean(child.geometry?.userData?.kidsGalaxyCraterRim);
            });
            craters.push({
              radius: object.userData.radius,
              depth: object.userData.depth,
              bowl,
              rim,
            });
          });
          return craters;
        }
        """,
        planet_id,
    )


def main() -> int:
    FAILURES.clear()
    with Server() as server, sync_playwright() as pw:
        # The everyday sky, so that a holiday does not change what the check sees.
        server.update_behavior(mode="manual", manual_theme="default")
        ringed = server.upload(
            "Alpha",
            artwork=kid_style_png_bytes(),
            style="ringed",
            ring_color="#ffffff",
        )
        cratered = server.upload(
            "Beta",
            (40, 220, 40),
            style="cratered",
            crater_color="#73808f",
        )
        mountain = server.upload(
            "Gamma",
            (40, 40, 220),
            style="spiky",
            mountain_color="#d98242",
            companions="astronaut",
        )

        browser = pw.chromium.launch(
            executable_path=chromium_executable(),
            args=["--use-gl=swiftshader", "--enable-unsafe-swiftshader"],
        )
        print("\na picture that fails once")
        unlucky = browser.new_page()
        asked: list[str] = []

        def fail_the_first(route) -> None:
            asked.append(route.request.url)
            if len(asked) == 1:
                route.abort()
            else:
                route.continue_()

        unlucky.route("**/uploads/*.png", fail_the_first)
        unlucky.goto(f"{server.base}/", wait_until="load")
        wait_for(
            unlucky,
            "window.kidsGalaxy?.kidPlanets.size === 3 &&"
            " [...window.kidsGalaxy.kidPlanets.values()].every((planet) => planet.isFinished)",
            30_000,
        )
        check(asked.count(asked[0]) == 2, "the wall asked for it once more, and shows it")
        unlucky.close()

        page = browser.new_page(viewport={"width": 2560, "height": 1440})
        errors: list[str] = []
        # HTTP errors and browser-level network failures are different events in
        # Playwright. A navigation can abort the old page's EventSource without
        # ever producing an HTTP response, while Chrome still emits a generic
        # "Failed to load resource" console error. Record both so the final gate
        # can distinguish a deliberate reload abort from a broken asset/request.
        failed_requests: list[str] = []
        failed_network_requests: list[str] = []
        page.on(
            "console",
            lambda message: errors.append(message.text) if message.type == "error" else None,
        )
        page.on("pageerror", lambda error: errors.append(str(error)))
        page.on(
            "response",
            lambda response: failed_requests.append(f"{response.status} {response.url}")
            if response.status >= 400
            else None,
        )
        page.on(
            "requestfailed",
            lambda request: failed_network_requests.append(
                f"{request.method} {request.url}: {request.failure or 'unknown failure'}"
            ),
        )

        print("\nload and composition")
        page.goto(f"{server.base}/", wait_until="load")
        wait_for(page, "window.kidsGalaxy && window.kidsGalaxy.kidPlanets.size === 3", 12_000)
        wait_for(
            page,
            f"Boolean(window.kidsGalaxy.kidPlanets.get('{ringed}')?.mesh?.material?.userData?.kidsGalaxyManifestStrokeSurface)",
            12_000,
        )
        check(bool(page.evaluate("window.kidsGalaxy")), "projector initializes")
        ids = planet_ids(page)
        check(len(ids) == 3, f"three manifest drawings produce three planets (got {len(ids)})")
        check(len(set(ids)) == len(ids), "SSE priming does not duplicate planets")
        check(set(ids) == {ringed, cratered, mountain}, "stored planet identities are preserved")

        print("\nauthoritative manifest renderer")
        state = core_render_state(page, ringed)
        check(state["qualityProfile"] == "laptop-high", "renderer uses laptop-high profile")
        check(state["widthSegments"] >= 96, "planet sphere uses high-density geometry")
        check(state["heightSegments"] >= 72, "planet sphere has dense vertical tessellation")
        check(
            state["shownTriangles"] < 10_000 and state["strokeLight"],
            "the wide view draws a light body and still lights every stroke "
            f"({state['shownTriangles']} triangles)",
        )
        check(state["manifest"], "drawing manifest is loaded before rendering")
        check(state["manifestSurface"], "manifest stroke surface owns planet appearance")
        check(
            state["projectionMode"] == "manifest-front-view-mirrored",
            "a new room shows planets like the drawing",
        )
        check(state["strokeCount"] == 3, "all authored fixture strokes reach the renderer")
        check(len(state["layerLevels"]) == 3, "each authored stroke receives a relief layer")
        check(state["beveledRelief"], "strokes are raised as real beveled geometry")
        check(
            not state["displacement"] and not state["bump"],
            "no displacement or bump map stacked on already-displaced vertices",
        )
        check(
            state["reliefFraction"] >= 0.02,
            f"paint stands proud of the body ({state['reliefFraction'] * 100:.1f}% of radius)",
        )
        check(
            state["maxNormalTiltDeg"] >= 25,
            "bevel walls carry their own normals, so they shade as walls "
            f"(a smooth sphere reads 0 degrees; this reads {state['maxNormalTiltDeg']:.1f})",
        )
        check(state["occlusionMap"], "creases are shaded by an ambient occlusion map")

        print("\npainted-toy finish")
        check(0.3 <= state["roughness"] <= 0.7, f"body holds a soft sheen ({state['roughness']})")
        check(state["metalness"] == 0, "planet body is not metallic")
        check(state["clearcoat"] > 0, "planet carries a painted-toy coat")
        check(state["roughnessMap"], "raised paint is finished separately from the body")
        check(state["environmentLit"], "planet receives image-based light")
        # 7 is NeutralToneMapping. ACESFilmic (4) desaturates saturated colour on
        # its way to white, which is right for photographic footage and wrong for
        # a planet covered in flat poster paint.
        check(
            state["toneMapping"] == 7,
            f"scene tone maps with Khronos PBR Neutral, not ACES (got {state['toneMapping']})",
        )
        # Exposure is solved against the ACES setting it replaced rather than
        # picked, so drifting off it un-matches the brightness on purpose.
        check(
            abs(state["toneMappingExposure"] - 1.91) < 0.01,
            f"exposure holds the solved match ({state['toneMappingExposure']})",
        )
        check(state["pipeline"][0] == "saturn-planet-rings", "render pipeline still exposes its stable first stage")
        check(state["shadows"] and state["sunCastsShadow"], "renderer keeps real shadows")
        check(state["internalWidth"] <= 3840, "internal width stays within the 4K ceiling")
        check(state["internalHeight"] <= 2160, "internal height stays within the 4K ceiling")

        print("\nSaturn particle ring")
        ring = saturn_ring_state(page, ringed)
        check(ring["present"] and ring["solid"] is False, "ring is particulate rather than a solid annulus")
        check(ring["particles"] >= 10_000, "ring contains a dense particle field")
        check(ring["ice"] and ring["rock"] and ring["dust"], "ring contains ice, rock and dust")
        check(ring["differential"] and ring["distinctSpeeds"] >= 3, "ring layers rotate at distinct speeds")
        check(ring["cassiniGap"] and ring["cassiniGap"][1] > ring["cassiniGap"][0], "ring has a Cassini-style gap")

        print("\ndeep crater geometry")
        craters = crater_state(page, cratered)
        check(9 <= len(craters) <= 13, f"crater count remains naturally varied ({len(craters)})")
        depths = [item["depth"] for item in craters]
        radii = [item["radius"] for item in craters]
        check(max(radii) - min(radii) > 0.12, "craters include clearly different sizes")
        check(min(depths) >= 0.09 and max(depths) >= 0.15, "craters retain meaningful depth variation")
        check(all(item["bowl"] and item["rim"] for item in craters), "every crater owns bowl and rim geometry")

        print("\nlive lifecycle")
        before = page.evaluate(
            "Object.fromEntries(Array.from(window.kidsGalaxy.kidPlanets.entries())"
            ".map(([id, p]) => [id, [p.a, p.e, p.i, p.M0]]))"
        )
        fourth = server.upload("Delta", (220, 220, 40))
        wait_for(page, "window.kidsGalaxy.kidPlanets.size === 4")
        check(fourth in planet_ids(page), "live SSE upload appears without reload")
        words = words_on_wall(page)
        check(
            words.get("kicker") == "Newest planet" and words.get("planet-name") == "Delta",
            f"the wall names the newest planet ({words})",
        )
        check(server.delete(cratered) == 200, "DELETE returns 200 in development smoke server")
        wait_for(page, "window.kidsGalaxy.kidPlanets.size === 3")
        check(cratered not in planet_ids(page), "deleted planet leaves the sky")
        removed_planet_ids = {cratered}

        before = {key: value for key, value in before.items() if key != cratered}
        snapshots_drained = page.evaluate(
            "() => window.kidsGalaxy.engine.snapshotPublisher.whenIdle(30000)"
        )
        check(bool(snapshots_drained), "pending projector snapshots drain before reload")
        page.reload(wait_until="load")
        wait_for(page, "window.kidsGalaxy && window.kidsGalaxy.kidPlanets.size === 3")
        after = page.evaluate(
            "Object.fromEntries(Array.from(window.kidsGalaxy.kidPlanets.entries())"
            ".map(([id, p]) => [id, [p.a, p.e, p.i, p.M0]]))"
        )
        check(before[ringed] == after[ringed], "existing planet orbit remains deterministic after reload")
        check(before[mountain] == after[mountain], "second existing orbit remains deterministic after reload")

        print("\ngallery cap and clear")
        cap = page.evaluate("window.kidsGalaxy.GALLERY_SIZE")
        oldest_remaining = ringed
        ids_before_fillers = set(planet_ids(page))
        for index in range(cap):
            server.upload(f"Filler {index}")
        wait_for(page, f"window.kidsGalaxy.kidPlanets.size === {cap}", timeout_ms=20_000)
        ids = planet_ids(page)
        removed_planet_ids.update(ids_before_fillers - set(ids))
        check(len(ids) == cap, f"sky is capped at {cap} planets (got {len(ids)})")
        check(oldest_remaining not in ids, "oldest planet is evicted at the gallery cap")
        places = page.evaluate(
            "Array.from(window.kidsGalaxy.kidPlanets.values())"
            ".map((planet) => [planet.a.toFixed(4), planet.M0.toFixed(4)].join('@'))"
        )
        check(len(set(places)) == cap, f"every planet has a place of its own (got {len(set(places))})")
        # check_orbit_lanes.mjs measures that these orbits never let two planets touch.
        orbits = {place.split("@")[0] for place in places}
        check(len(orbits) == 3, f"the gallery shares three orbits (got {len(orbits)})")
        lines = page.evaluate("window.kidsGalaxy.engine.galaxyScene.orbitLines.lines.size")
        check(lines == 3, f"one line for each orbit (got {lines})")
        seen = seen_on_wall(page)
        check(
            seen["reach"] <= 1,
            f"every planet is on the wall for its whole turn (reaches {seen['reach']:.2f})",
        )
        check(
            seen["smallest"] >= 75,
            f"no planet is smaller than 75 pixels at 1080p ({seen['smallest']:.0f})",
        )
        removed_planet_ids.update(ids)
        check(server.clear() == 200, "clear-all returns 200 in development smoke server")
        wait_for(page, "window.kidsGalaxy.kidPlanets.size === 0")
        check(planet_ids(page) == [], "clear event empties the whole sky")
        words = words_on_wall(page)
        check(
            words
            == {
                "badge": "Kids Galaxy",
                "planet-name": "Waiting for a planet…",
                "status": "Draw on the tablet and launch into space!",
            },
            f"an empty sky says what to do ({words})",
        )
        server.upload("After The Clear")
        wait_for(page, "window.kidsGalaxy.kidPlanets.size === 1")
        check(len(planet_ids(page)) == 1, "planets can arrive again after clear")

        print("\nwall presentation")
        server.update_behavior(projector_language="fr")
        wait_for(page, "document.documentElement.lang === 'fr-CA'")
        words = words_on_wall(page)
        check(
            words
            == {
                "badge": "Kids Galaxy",
                "kicker": "La dernière planète",
                "planet-name": "After The Clear",
                "status": "Ta planète tourne autour du soleil et sur elle-même",
            },
            f"the same words appear in French, one sentence at a time ({words})",
        )
        server.update_behavior(projector_language="en")
        fonts = page.evaluate(
            "() => [...document.fonts].filter((font) => font.status === 'loaded')"
            ".map((font) => font.family.replaceAll('\"', ''))"
        )
        check(
            {"Baloo 2", "Nunito"} <= set(fonts),
            f"the wall writes with the two fonts the room serves ({fonts})",
        )
        page.evaluate(
            """
            () => {
              window.kidsGalaxy.engine.celebration.setPlanetName(
                'SupercalifragilisticexpialidociousPlanetNameWithoutSpaces',
                false,
              );
            }
            """
        )
        name_fit = page.evaluate(
            """
            () => {
              const name = document.getElementById('planet-name');
              return { scroll: name.scrollWidth, client: name.clientWidth };
            }
            """
        )
        check(
            name_fit["scroll"] <= name_fit["client"] + 2,
            "a long unspaced planet name stays inside the wall HUD",
        )
        server.update_behavior(calm_mode=True, clean_wall=True, mode="manual", manual_theme="night-sky")
        wait_for(
            page,
            "() => window.kidsGalaxy.engine.behaviorController.current?.calm_mode === true",
        )
        presentation = page.evaluate(
            """
            () => ({
              calm: window.kidsGalaxy.engine.behaviorController.current?.calm_mode === true,
              speed: window.kidsGalaxy.engine.behaviorController.current?.effective_planet_speed,
              clean: document.body.classList.contains('clean-wall'),
              hudHidden: document.getElementById('ui')?.hidden === true,
              theme: window.kidsGalaxy.engine.behaviorController.current?.theme,
            })
            """
        )
        check(presentation["calm"] is True, "calm mode reaches the wall")
        check(presentation["speed"] <= 0.25, f"calm mode slows planet motion ({presentation['speed']})")
        check(presentation["clean"] is True, "clean wall hides the HUD")
        check(presentation["hudHidden"] is True, "the wall HUD nodes are hidden")
        check(presentation["theme"] == "night-sky", "night sky theme reaches the wall")
        server.update_behavior(calm_mode=False, clean_wall=False, manual_theme="default")

        print("\nconsole")
        # Deleting, evicting, or clearing a planet can race more than its snapshot
        # publish. The renderer may also still be fetching that planet's uploaded
        # artwork/manifest when the server removes those files. Depending on which
        # side wins, Chrome reports a 404 response, an aborted request, or a
        # content-length mismatch when response headers were committed just before
        # the file disappeared. These are expected only when the URL is scoped to
        # a planet ID this test itself recorded as removed.
        #
        # The explicit page reload can also abort the old page's live EventSource
        # before any HTTP response exists. That is expected only for GET /api/events
        # with net::ERR_ABORTED; every other network-level failure remains fatal.
        #
        # Only those exact cases are forgiven, and only as many console errors as
        # there were such requests. A real JS error, an unrelated asset failure,
        # or a failed request for a live planet still fails this gate.
        raced_snapshots = [
            failure
            for failure in failed_requests
            if failure.startswith("404 ")
            and failure.endswith("/rendered-preview.png")
            and any(f"/planets/{planet_id}/" in failure for planet_id in removed_planet_ids)
        ]
        raced_removed_assets = [
            failure
            for failure in failed_requests
            if failure.startswith(f"404 {server.base}/uploads/")
            and any(f"/uploads/{planet_id}_" in failure for planet_id in removed_planet_ids)
        ]
        expected_http_failures = raced_snapshots + raced_removed_assets
        unexpected_requests = [f for f in failed_requests if f not in expected_http_failures]
        reload_event_aborts = [
            failure
            for failure in failed_network_requests
            if failure.startswith(f"GET {server.base}/api/events:")
            and "net::ERR_ABORTED" in failure
        ]
        raced_snapshot_aborts = [
            failure
            for failure in failed_network_requests
            if failure.startswith("PUT ")
            and failure.endswith("net::ERR_ABORTED")
            and "/rendered-preview.png:" in failure
            and any(f"/planets/{planet_id}/" in failure for planet_id in removed_planet_ids)
        ]
        raced_removed_asset_failures = [
            failure
            for failure in failed_network_requests
            if failure.startswith("GET ")
            and f" {server.base}/uploads/" in failure
            and (
                failure.endswith("net::ERR_ABORTED")
                or failure.endswith("net::ERR_CONTENT_LENGTH_MISMATCH")
            )
            and any(f"/uploads/{planet_id}_" in failure for planet_id in removed_planet_ids)
        ]
        expected_network_failures = (
            reload_event_aborts + raced_snapshot_aborts + raced_removed_asset_failures
        )
        unexpected_network_failures = [
            failure for failure in failed_network_requests if failure not in expected_network_failures
        ]
        resource_noise = sum(1 for error in errors if "Failed to load resource" in error)
        script_errors = [error for error in errors if "Failed to load resource" not in error]
        expected_resource_noise = len(expected_http_failures) + len(expected_network_failures)

        check(
            not script_errors
            and not unexpected_requests
            and not unexpected_network_failures
            and resource_noise <= expected_resource_noise,
            "no unexpected browser console errors "
            f"(script errors: {script_errors[:3]}; "
            f"unexpected requests: {unexpected_requests[:3]}; "
            f"unexpected network failures: {unexpected_network_failures[:3]}; "
            f"{resource_noise} resource error(s) against {len(raced_snapshots)} raced snapshot response(s), "
            f"{len(raced_removed_assets)} removed-asset response(s), "
            f"{len(raced_snapshot_aborts)} raced snapshot abort(s), "
            f"{len(raced_removed_asset_failures)} removed-asset network failure(s), and "
            f"{len(reload_event_aborts)} reload-aborted event stream(s))",
        )
        browser.close()

    print()
    if FAILURES:
        print(f"{len(FAILURES)} check(s) failed:")
        for failure in FAILURES:
            print(f"  - {failure}")
        return 1
    print("projector smoke test passed")
    return 0


if __name__ == "__main__":
    sys.exit(main())

#!/usr/bin/env python3
"""Real-browser acceptance checks for seasonal galaxy themes."""

from __future__ import annotations

import io

# Checked before the third-party imports below, so a missing Playwright or
# Pillow reports one install command instead of a bare ModuleNotFoundError.
from _projector_deps import require as _require_projector_dependencies

_require_projector_dependencies()

from PIL import Image, ImageStat
from playwright.sync_api import sync_playwright

from check_projector import Server, check, chromium_executable, wait_for

WALL = {"width": 1280, "height": 720}
# A piece of sky that no planet, word or asteroid ever covers.
SKY = {"x": 280, "y": 10, "width": 260, "height": 110}
QUIET_NIGHTS = {"night-sky", "remembrance-day"}

THEMES = {
    "halloween": {"rock", "pumpkin", "jack-o-lantern"},
    "easter": {"rock", "easter-egg", "golden-egg"},
    "christmas": {"rock", "snowball", "ornament"},
    "remembrance-day": {"rock"},
    "canada-day": {"rock", "red-rock", "white-rock", "maple-leaf"},
    "fete-nationale": {"rock", "blue-rock", "white-rock", "fleur-de-lis"},
    "thanksgiving": {"rock", "autumn-rock", "pumpkin", "maple-leaf"},
    "new-year": {"rock", "gold-orb", "silver-orb"},
    "family-day": {"rock", "snowball", "heart"},
    "valentine": {"rock", "heart"},
    "saint-patrick": {"rock", "clover", "gold-orb"},
    "birthday": {"rock", "gold-orb", "heart"},
    "night-sky": {"rock"},
}
# The name of every holiday stands on the wall, beside "Kids Galaxy".
NAMES = {
    "halloween": "Halloween",
    "easter": "Easter",
    "christmas": "Christmas",
    "remembrance-day": "Remembrance Day",
    "canada-day": "Canada Day",
    "fete-nationale": "Fête nationale",
    "thanksgiving": "Thanksgiving",
    "new-year": "New Year",
    "family-day": "Family Day",
    "valentine": "Valentine’s Day",
    "saint-patrick": "St. Patrick’s Day",
    "birthday": "Birthday",
    "night-sky": "",
}
# White planet names sit here.
CAPTION = {"x": 40, "y": 560, "width": 280, "height": 80}


def fnv1a(text: str) -> int:
    value = 2166136261
    for character in text:
        value ^= ord(character)
        value = (value * 16777619) & 0xFFFFFFFF
    return value


def upload_bunny_candidate(server: Server) -> str:
    """Create a spiky planet whose deterministic Easter slot is a bunny.

    The astronaut stays first so the Easter seed is index 0. The satellite is
    the Christmas gift fixture.
    """
    for index in range(8):
        planet_id = server.upload(
            f"Seasonal-{index}",
            style="spiky",
            mountain_color="#d98242",
            companions="astronaut,satellite",
        )
        if fnv1a(f"{planet_id}-easter-bunny-0") % 2 == 0:
            return planet_id
    raise RuntimeError("could not create a deterministic Easter bunny fixture")


def sky_state(page) -> dict:
    """The colour of the sky as it is seen, and what moves or has corners in it.

    The view drifts round the sun, and the Milky Way is not on every side. Every sky is
    looked at from the same place, or a slow computer compares two different corners.
    """
    state = page.evaluate(
        """
        () => new Promise((resolve) => {
          const { scene, renderer, engine } = window.kidsGalaxy;
          const { camera } = engine.cameraController;
          window.firstLook ??= camera.position.clone();
          camera.position.copy(window.firstLook);
          const squares = [];
          scene.traverseVisible(({ isPoints, material }) => {
            if (!isPoints || !material.isPointsMaterial || material.map) return;
            // A grain smaller than a pixel has no shape.
            const pixels = (material.size * renderer.domElement.height) / 2 / 20;
            if (pixels > 1) squares.push(pixels);
          });
          const answer = {
            squares,
            theme: scene.background.toArray(),
            twinkles: engine.galaxyScene.stars.children.some(
              ({ material }) => material.uniforms.uTwinkle.value > 0,
            ),
          };
          // The picture on the screen is this theme two frames from now.
          requestAnimationFrame(() => requestAnimationFrame(() => resolve(answer)));
        })
        """
    )
    seen = Image.open(io.BytesIO(page.screenshot(clip=SKY, timeout=60_000))).convert("RGB")
    state["colour"] = ImageStat.Stat(seen).mean
    return state


def put_on(page, server: Server, theme: str) -> None:
    server.update_behavior(mode="manual", manual_theme=theme)
    wait_for(
        page,
        f"() => window.kidsGalaxy.engine.behaviorController.current?.theme === '{theme}'",
    )
    page.wait_for_timeout(180)


def main_channel(colour: list[float]) -> int:
    return max(range(3), key=lambda channel: colour[channel])


def contrast_against_white(colour: list[float]) -> float:
    """WCAG contrast of white type on a sampled sky patch."""

    def channel(value: float) -> float:
        scaled = value / 255
        return scaled / 12.92 if scaled <= 0.04045 else ((scaled + 0.055) / 1.055) ** 2.4

    luminance = (
        0.2126 * channel(colour[0])
        + 0.7152 * channel(colour[1])
        + 0.0722 * channel(colour[2])
    )
    return 1.05 / (luminance + 0.05)


def caption_contrast(page) -> float:
    seen = Image.open(io.BytesIO(page.screenshot(clip=CAPTION, timeout=60_000))).convert("RGB")
    return contrast_against_white(ImageStat.Stat(seen).mean)


def scenery_after_a_turn(page) -> dict:
    """How far the scenery moves on the wall when the view goes a quarter round the sun."""
    return page.evaluate(
        """
        async () => {
          const { engine } = window.kidsGalaxy;
          const { stage } = engine.galaxyScene.holidayScene;
          const { camera } = engine.cameraController;
          const frames = (count) => new Promise((resolve) => {
            const next = () => (count-- > 0 ? requestAnimationFrame(next) : resolve());
            next();
          });
          const onTheWall = () => stage.localToWorld(camera.position.clone().set(14, -12, -48)).project(camera);
          await frames(2);
          const before = onTheWall();
          const { x, z } = camera.position;
          camera.position.set(z, camera.position.y, -x);
          await frames(3);
          const after = onTheWall();
          camera.position.set(x, camera.position.y, z);
          await frames(2);
          return { moved: before.distanceTo(after), turned: Math.hypot(x - z, z + x) };
        }
        """
    )


# A computer without a graphics card would take minutes for half a minute on the wall.
HURRY = """
(seconds) => {
  const { holidayScene } = window.kidsGalaxy.engine.galaxyScene;
  holidayScene.greeting.advance(seconds);
}
"""
LIFT = "window.kidsGalaxy.engine.galaxyScene.holidayScene.greeting.lift"


def little_moon(page) -> None:
    """It greets, leaves, and comes back when somebody presses the name of the holiday."""
    wait_for(page, f"() => {LIFT} === 1")
    check(True, "the little moon greets")
    page.evaluate(HURRY, 60)
    page.wait_for_timeout(200)
    check(page.evaluate(LIFT) == 0, "and leaves the sky to the planets")
    name = page.locator("#holiday-name")
    box = name.bounding_box()
    check(
        box["width"] >= 48 and box["height"] >= 36,
        f"the name is large enough to press ({box['width']:.0f} × {box['height']:.0f})",
    )
    page.mouse.move(box["x"] + box["width"] / 2, box["y"] + box["height"] / 2)
    page.mouse.click(box["x"] + box["width"] / 2, box["y"] + box["height"] / 2)
    wait_for(page, f"() => {LIFT} > 0")
    check(True, "a press on the name of the holiday brings it back")
    page.evaluate(HURRY, 60)


WORDS_ON_THE_WALL = """
() => {
  const [large, small] = ['wall-words', 'holiday-name'].map((id) => document.getElementById(id));
  const seen = (one) => one.checkVisibility({ opacityProperty: true }) ? one.innerText.trim() : '';
  const place = large.getBoundingClientRect();
  return {
    large: seen(large),
    small: seen(small),
    size: Number.parseFloat(getComputedStyle(large).fontSize) / Number.parseFloat(getComputedStyle(small).fontSize),
    onTheWall: place.left >= 0 && place.right <= innerWidth && place.top >= 0 && place.bottom < innerHeight / 3,
  };
}
"""


def words_for_today(server: Server, page) -> None:
    """One sky for one day, with a few words that greet and then stand beside the name."""
    words = "Bonne fête à Léa et à Noah, 5 ans déjà\u00a0!"
    server.update_behavior(manual_theme="default", today_only={"theme": "birthday", "words": words})
    wait_for(page, "() => window.kidsGalaxy.engine.behaviorController.current?.theme === 'birthday'")
    wait_for(page, f"() => {LIFT} === 1")
    wait_for(page, "() => document.getElementById('wall-words').style.getPropertyValue('--lift') === '1.000'")
    wall = page.evaluate(WORDS_ON_THE_WALL)
    check(wall["large"] == words, f"the words for today greet with the little moon ({wall['large']})")
    check(wall["size"] > 1.7, f"in large letters ({wall['size']:.1f} times the small ones)")
    check(wall["onTheWall"], "all of them are on the wall, above the planets")
    check(wall["small"] == "", "and only there")
    page.evaluate(HURRY, 60)
    page.wait_for_timeout(300)
    wall = page.evaluate(WORDS_ON_THE_WALL)
    check(wall["large"] == "" and wall["small"] == words, "then they stand small beside the name of the wall")
    page.locator("#holiday-name").dispatch_event("click")
    wait_for(page, f"() => {LIFT} === 1")
    page.wait_for_timeout(200)
    check(page.evaluate(WORDS_ON_THE_WALL)["large"] == words, "a press on them brings the large ones back")
    server.update_behavior(clean_wall=True)
    wait_for(page, "() => document.body.classList.contains('clean-wall')")
    wall = page.evaluate(WORDS_ON_THE_WALL)
    check(wall["large"] == "" and wall["small"] == "", "a clean wall has no words")
    server.update_behavior(clean_wall=False, today_only=None)
    wait_for(page, "() => window.kidsGalaxy.engine.behaviorController.current?.theme === 'default'")
    page.wait_for_timeout(300)
    wall = page.evaluate(WORDS_ON_THE_WALL)
    check(wall["large"] == "" and wall["small"] == "", "and nothing is left when the day is over")


def theme_state(page, planet_id: str) -> dict:
    return page.evaluate(
        """
        (id) => {
          const kg = window.kidsGalaxy;
          const controller = kg.engine.behaviorController;
          const environment = kg.engine.environment;
          const planet = kg.kidPlanets.get(id);
          const styles = [];
          environment.asteroidBelt?.traverse((object) => {
            if (object.userData?.kidsGalaxyThemedAsteroids) {
              styles.push(object.userData.kidsGalaxyAsteroidStyle);
            }
          });
          const astronaut = planet?.companions.find((record) => record.type === 'astronaut');
          const satellite = planet?.companions.find((record) => record.type === 'satellite');
          const red = (color) => color.r > 0.55 && color.g < 0.28 && color.b < 0.32 && color.r > color.g * 2;
          const white = (color) => color.r > 0.82 && color.g > 0.82 && color.b > 0.78;
          const roleMatches = (object, key, role, predicate) => {
            let found = false;
            let ok = true;
            object?.traverse((child) => {
              if (child.userData?.[key] !== role || !child.material?.color) return;
              found = true;
              ok = ok && predicate(child.material.color);
            });
            return found && ok;
          };
          const hasPartGeometry = (object, role, type) => {
            let found = false;
            object?.traverse((child) => {
              if (child.userData?.kidsGalaxyGiftPart === role && child.geometry?.type === type) {
                found = true;
              }
            });
            return found;
          };
          let leftPanel = false;
          let rightPanel = false;
          satellite?.object?.traverse((child) => {
            if (child.userData?.kidsGalaxyGiftPart !== 'panel') return;
            if (child.position.x < -0.1) leftPanel = true;
            if (child.position.x > 0.1) rightPanel = true;
          });
          let ornamentCapMeshes = 0;
          let ornamentCapCasts = false;
          let ornamentHook = false;
          let ornamentHighlightMeshes = 0;
          let ornamentHighlightCasts = false;
          let ornamentRoughness = null;
          let ornamentTransmission = null;
          let ornamentClearcoat = null;
          let ornamentUpright = 0;
          let ornamentSamples = 0;
          environment.asteroidBelt?.traverse((object) => {
            if (object.userData?.kidsGalaxyOrnamentCaps) {
              ornamentCapMeshes += 1;
              ornamentCapCasts = object.castShadow === true;
              ornamentHook = Boolean(object.geometry?.userData?.kidsGalaxyOrnamentHook);
            }
            if (object.userData?.kidsGalaxyOrnamentHighlights) {
              ornamentHighlightMeshes += 1;
              ornamentHighlightCasts = object.castShadow === true;
            }
            if (
              object.userData?.kidsGalaxyThemedAsteroids
              && object.userData?.kidsGalaxyAsteroidStyle === 'ornament'
            ) {
              ornamentRoughness = object.material?.roughness ?? null;
              ornamentTransmission = object.material?.transmission ?? 0;
              ornamentClearcoat = object.material?.clearcoat ?? 0;
              const scratch = object.matrix.clone();
              const sample = Math.min(object.count, 6);
              for (let index = 0; index < sample; index += 1) {
                object.getMatrixAt(index, scratch);
                ornamentSamples += 1;
                const yAxisX = scratch.elements[4];
                const yAxisY = scratch.elements[5];
                const yAxisZ = scratch.elements[6];
                if (Math.abs(yAxisX) < 1e-3 && Math.abs(yAxisZ) < 1e-3 && yAxisY > 0) {
                  ornamentUpright += 1;
                }
              }
            }
          });
          const santa = astronaut?.object;
          return {
            activeTheme: controller.current?.theme || '',
            beltTheme: environment.asteroidBelt?.userData?.kidsGalaxyTheme || '',
            styles: [...new Set(styles)].sort(),
            particleTheme: kg.engine.galaxyScene.seasonalParticles?.userData?.kidsGalaxySeasonalTheme || '',
            celebrationTheme: kg.engine.celebration.theme,
            arrivalCelebrate: kg.engine.celebration.arrivalEffect().celebrate,
            arrivalShape: kg.engine.celebration.arrivalEffect().shape || '',
            holidayTheme: kg.engine.galaxyScene.holidayScene.shown,
            holidayName: document.getElementById('holiday-name').innerText.trim(),
            holidayShapes: (() => {
              let shapes = 0;
              kg.engine.galaxyScene.holidayScene.stage.traverse(({ geometry }) => { if (geometry) shapes += 1; });
              return shapes;
            })(),
            terrainCount: planet?._themeTerrainFeatures?.length || 0,
            holidayDecorationCount: planet?._themeHolidayDecorations?.length || 0,
            christmasClusters:
              planet?._themeHolidayDecorations?.filter(
                (object) => object.userData?.kidsGalaxyChristmasTreeCluster,
              ).length || 0,
            bunny: Boolean(santa?.userData?.kidsGalaxyWhiteBunny),
            witch: Boolean(santa?.userData?.kidsGalaxyWitchOnBroom),
            santa: Boolean(santa?.userData?.kidsGalaxySanta),
            leprechaun: Boolean(santa?.userData?.kidsGalaxyLeprechaun),
            santaSuit: roleMatches(santa, 'kidsGalaxySantaPart', 'suit', red),
            santaFur: roleMatches(santa, 'kidsGalaxySantaPart', 'fur', white),
            santaBeard: roleMatches(santa, 'kidsGalaxySantaPart', 'beard', white),
            santaHat: roleMatches(santa, 'kidsGalaxySantaPart', 'hat', red),
            santaTrim: roleMatches(santa, 'kidsGalaxySantaPart', 'trim', white),
            santaPompom: roleMatches(santa, 'kidsGalaxySantaPart', 'pompom', white),
            gift: Boolean(satellite?.object?.userData?.kidsGalaxyGiftSatellite),
            giftWrap: hasPartGeometry(satellite?.object, 'wrap', 'BoxGeometry'),
            giftRibbon: hasPartGeometry(satellite?.object, 'ribbon', 'BoxGeometry'),
            giftBow: hasPartGeometry(satellite?.object, 'bow', 'TorusGeometry'),
            giftPanels: leftPanel && rightPanel,
            ornamentCapMeshes,
            ornamentCapCasts,
            ornamentHook,
            ornamentHighlightMeshes,
            ornamentHighlightCasts,
            ornamentRoughness,
            ornamentTransmission,
            ornamentClearcoat,
            ornamentUpright,
            ornamentSamples,
          };
        }
        """,
        planet_id,
    )


def main() -> int:
    with Server() as server:
        planet_id = upload_bunny_candidate(server)
        server.update_behavior(
            mode="manual",
            manual_theme="default",
            asteroid_belt_enabled=True,
            ambient_effects=True,
            calm_mode=False,
        )

        with sync_playwright() as playwright:
            browser = playwright.chromium.launch(
                executable_path=chromium_executable(),
                args=["--use-gl=swiftshader", "--enable-unsafe-swiftshader"],
            )
            page = browser.new_page(viewport=WALL)
            # The projector keeps a live EventSource connection open by design,
            # so Playwright's network-idle state may never be reached. Wait for
            # DOM readiness and then for the actual projector composition state.
            page.goto(server.base, wait_until="domcontentloaded")
            page.wait_for_function(
                "() => Boolean(window.kidsGalaxy?.engine?.behaviorController?.current)",
                timeout=30_000,
            )
            page.wait_for_function(
                f"() => window.kidsGalaxy.kidPlanets.has('{planet_id}')",
                timeout=30_000,
            )

            baseline = theme_state(page, planet_id)
            check(baseline["terrainCount"] > 0, "spiky fixture starts with kid-authored mountain terrain")
            baseline_terrain = baseline["terrainCount"]
            everyday = sky_state(page)
            check(main_channel(everyday["colour"]) == 2, f"an everyday sky is blue ({everyday['colour']})")
            check(everyday["twinkles"] is True, "the stars of an everyday sky twinkle")

            for theme, expected_styles in THEMES.items():
                server.update_behavior(mode="manual", manual_theme=theme)
                wait_for(
                    page,
                    f"() => window.kidsGalaxy.engine.behaviorController.current?.theme === '{theme}'",
                )
                wait_for(
                    page,
                    f"() => window.kidsGalaxy.engine.environment.asteroidBelt?.userData?.kidsGalaxyTheme === '{theme}'",
                )
                page.wait_for_timeout(180)
                state = theme_state(page, planet_id)

                check(state["activeTheme"] == theme, f"{theme}: behavior controller applies theme")
                check(state["beltTheme"] == theme, f"{theme}: asteroid belt rebuilds for theme")
                check(
                    set(state["styles"]) == expected_styles,
                    f"{theme}: mixed space objects are {sorted(expected_styles)}",
                )
                check(
                    state["particleTheme"] == theme,
                    f"{theme}: registry ambient particles are active",
                )
                check(
                    state["celebrationTheme"] == theme,
                    f"{theme}: arrival effect follows active theme",
                )

                sky = sky_state(page)
                check(not sky["squares"], f"{theme}: no particle is a square ({sky['squares']})")
                if theme not in QUIET_NIGHTS:
                    check(
                        abs(sky["colour"][0] - everyday["colour"][0])
                        + abs(sky["colour"][1] - everyday["colour"][1])
                        + abs(sky["colour"][2] - everyday["colour"][2])
                        > 8,
                        f"{theme}: the sky is distinct from an everyday sky ({sky['colour']})",
                    )
                if theme in QUIET_NIGHTS:
                    check(sky["twinkles"] is False, f"{theme}: the stars are still")
                    # A slow computer draws fewer points after a while, and larger stars.
                    # So the two nights are compared as they are now.
                    put_on(page, server, "default")
                    tonight = sky_state(page)["colour"]
                    put_on(page, server, theme)
                    check(
                        sum(sky["colour"]) < sum(tonight),
                        f"{theme}: the night is darker than an everyday sky ({sky['colour']}, {tonight})",
                    )

                if theme == "remembrance-day":
                    check(
                        state["arrivalCelebrate"] is False,
                        "Remembrance Day suppresses festive arrival bursts",
                    )
                else:
                    check(
                        state["arrivalCelebrate"] is True,
                        f"{theme}: arrival remains celebratory",
                    )

                if theme == "christmas":
                    wait_for(
                        page,
                        f"() => window.kidsGalaxy.kidPlanets.get('{planet_id}')?.companions"
                        ".find((record) => record.type === 'astronaut')?.object?.userData"
                        "?.kidsGalaxySanta === true",
                    )
                    wait_for(
                        page,
                        f"() => window.kidsGalaxy.kidPlanets.get('{planet_id}')?.companions"
                        ".find((record) => record.type === 'satellite')?.object?.userData"
                        "?.kidsGalaxyGiftSatellite === true",
                    )
                    state = theme_state(page, planet_id)
                    check(
                        state["terrainCount"] == baseline_terrain,
                        "Christmas preserves the child's mountain terrain",
                    )
                    check(
                        state["christmasClusters"] > 0,
                        "Christmas adds tree clusters as separate decorations",
                    )
                    check(state["santaSuit"] is True, "Christmas astronaut wears a red suit")
                    check(state["santaFur"] is True, "Christmas suit has white fur trim")
                    check(state["santaBeard"] is True, "Christmas astronaut has a white beard")
                    check(state["santaHat"] is True, "Christmas astronaut wears a red tuque")
                    check(state["santaTrim"] is True, "Christmas tuque has white trim")
                    check(state["santaPompom"] is True, "Christmas tuque has a white pompom")
                    check(state["giftWrap"] is True, "Christmas satellite carries a wrapped gift")
                    check(state["giftRibbon"] is True, "Christmas gift is tied with a ribbon")
                    check(state["giftBow"] is True, "Christmas gift has a bow")
                    check(state["giftPanels"] is True, "Christmas gift stays between the satellite panels")
                    check(
                        state["ornamentCapMeshes"] == 1 and state["ornamentCapCasts"] is True,
                        "ornament caps are one shadow-casting instanced mesh",
                    )
                    check(state["ornamentHook"] is True, "ornament caps include a top hook")
                    check(
                        state["ornamentHighlightMeshes"] == 1
                        and state["ornamentHighlightCasts"] is False,
                        "ornament highlights are one instanced mesh and do not cast shadows",
                    )
                    check(
                        state["ornamentRoughness"] is not None and state["ornamentRoughness"] < 0.15,
                        "ornaments are glossy glass",
                    )
                    check(
                        state["ornamentClearcoat"] is not None and state["ornamentClearcoat"] >= 0.8,
                        "ornaments keep a glass clearcoat",
                    )
                    check(
                        state["ornamentTransmission"] == 0,
                        "ornaments do not enable refractive transmission",
                    )
                    check(
                        state["ornamentSamples"] > 0
                        and state["ornamentUpright"] == state["ornamentSamples"],
                        "ornaments hang upright so the hook stays on top",
                    )
                else:
                    check(state["santa"] is False, f"{theme}: astronaut is not dressed as Santa")
                    check(state["gift"] is False, f"{theme}: satellite is not a gift")
                    check(
                        state["ornamentCapMeshes"] == 0,
                        f"{theme}: no Christmas ornament caps",
                    )

                if theme == "easter":
                    wait_for(
                        page,
                        f"() => window.kidsGalaxy.kidPlanets.get('{planet_id}')?.companions"
                        ".find((record) => record.type === 'astronaut')?.object?.userData"
                        "?.kidsGalaxyWhiteBunny === true",
                    )
                    state = theme_state(page, planet_id)
                    check(state["bunny"] is True, "Easter activates the existing white bunny companion")

                if theme == "halloween":
                    check(state["witch"] is True, "Halloween still replaces astronaut with witch")

                check(
                    state["leprechaun"] is (theme == "saint-patrick"),
                    f"{theme}: a leprechaun flies in the place of the astronaut only on St. Patrick's Day",
                )

                check(
                    state["holidayName"] == NAMES[theme],
                    f"{theme}: the wall names the holiday ('{state['holidayName']}')",
                )
                if NAMES[theme]:
                    check(state["holidayTheme"] == theme, f"{theme}: the scenery follows the theme")
                    check(state["holidayShapes"] > 0, f"{theme}: the scenery is on the wall")
                    if theme == "christmas":
                        little_moon(page)
                    turn = scenery_after_a_turn(page)
                    check(
                        turn["turned"] > 10 and turn["moved"] < 0.02,
                        f"{theme}: the scenery keeps its place while the view turns ({turn['moved']:.3f})",
                    )
                    contrast = caption_contrast(page)
                    check(
                        contrast >= 4.5,
                        f"{theme}: white names stay readable on this sky (contrast {contrast:.1f})",
                    )
                else:
                    check(
                        state["holidayShapes"] == 0,
                        f"{theme}: quiet sky has no holiday decorations",
                    )

            words_for_today(server, page)

            # A holiday can be told with the belt and the fly-bys off, which is the room
            # default, and with calm sky both on and off.
            for calm in (True, False):
                server.update_behavior(
                    mode="manual",
                    asteroid_belt_enabled=False,
                    flyby_asteroids_enabled=False,
                    calm_mode=calm,
                    ambient_effects=True,
                )
                for theme, name in NAMES.items():
                    server.update_behavior(mode="manual", manual_theme=theme)
                    wait_for(
                        page,
                        f"() => window.kidsGalaxy.engine.behaviorController.current?.theme === '{theme}'",
                    )
                    page.wait_for_timeout(180)
                    state = theme_state(page, planet_id)
                    label = f"{theme} calm={calm}"
                    if name:
                        check(state["holidayTheme"] == theme, f"{label}: the scenery stays without the belt")
                    else:
                        check(state["holidayShapes"] == 0, f"{label}: a quiet sky has no scenery")
                    check(
                        state["particleTheme"] == theme,
                        f"{label}: ambient particles stay active",
                    )

            server.update_behavior(
                mode="manual",
                manual_theme="easter",
                asteroid_belt_enabled=False,
                calm_mode=True,
            )
            wait_for(
                page,
                "() => window.kidsGalaxy.engine.behaviorController.current?.theme === 'easter'",
            )
            page.wait_for_timeout(200)
            easter_sky = sky_state(page)
            server.update_behavior(mode="manual", manual_theme="christmas")
            wait_for(
                page,
                "() => window.kidsGalaxy.engine.behaviorController.current?.theme === 'christmas'",
            )
            page.wait_for_timeout(200)
            christmas_sky = sky_state(page)
            check(
                abs(easter_sky["colour"][0] - christmas_sky["colour"][0])
                + abs(easter_sky["colour"][1] - christmas_sky["colour"][1])
                + abs(easter_sky["colour"][2] - christmas_sky["colour"][2])
                > 12,
                "Easter and Christmas skies are different colours "
                f"({easter_sky['colour']} vs {christmas_sky['colour']})",
            )
            server.update_behavior(mode="manual", manual_theme="halloween")
            wait_for(
                page,
                "() => window.kidsGalaxy.engine.behaviorController.current?.theme === 'halloween'",
            )
            page.wait_for_timeout(200)
            halloween_sky = sky_state(page)
            check(
                abs(easter_sky["colour"][0] - halloween_sky["colour"][0])
                + abs(easter_sky["colour"][1] - halloween_sky["colour"][1])
                + abs(easter_sky["colour"][2] - halloween_sky["colour"][2])
                > 12,
                "Easter and Halloween skies are different colours "
                f"({easter_sky['colour']} vs {halloween_sky['colour']})",
            )
            check(
                easter_sky["colour"][0] < easter_sky["colour"][1]
                or easter_sky["colour"][0] < easter_sky["colour"][2],
                "Easter sky is no longer a purple wash "
                f"({easter_sky['colour']})",
            )
            server.update_behavior(mode="manual", manual_theme="default")
            wait_for(
                page,
                "() => window.kidsGalaxy.engine.behaviorController.current?.theme === 'default'",
            )
            page.wait_for_timeout(150)
            restored = theme_state(page, planet_id)
            check(
                restored["terrainCount"] == baseline_terrain,
                "leaving seasonal themes keeps original mountain terrain intact",
            )
            check(
                restored["holidayDecorationCount"] == 0,
                "holiday decorations are removed when returning to default",
            )
            check(restored["bunny"] is False, "Easter bunny returns to the normal astronaut")
            check(restored["witch"] is False, "Halloween witch returns to the normal astronaut")
            check(restored["santa"] is False, "Christmas Santa returns to the normal astronaut")
            check(restored["leprechaun"] is False, "the leprechaun returns to the normal astronaut")
            check(restored["gift"] is False, "Christmas gift returns to the normal satellite")
            check(restored["ornamentCapMeshes"] == 0, "Christmas ornament caps leave with the theme")

            browser.close()

    return 1 if __import__("check_projector").FAILURES else 0


if __name__ == "__main__":
    raise SystemExit(main())

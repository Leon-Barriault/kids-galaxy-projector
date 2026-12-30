/**
 * The holiday around the galaxy.
 *
 * The sky, the weather and a visitor now and then are there all day. A little moon that is
 * dressed for the holiday greets whoever opens the wall, and leaves again. The scenery
 * belongs to the picture and not to the sky: it keeps its place on the wall while the view
 * drifts round the sun. The kids' planets stay the hero, so everything here is behind every
 * orbit, and the corner with the words stays free.
 */
import * as THREE from 'three';

import { Greeting } from './holidays/Greeting.js';
import { BELOW_THE_EDGE, moonPlace, standAt, TOY_SIZE } from './holidays/HolidayMoon.js';
import { HOLIDAY_SCENERY } from './holidays/index.js';
import { seeded, toyClock, toyMaterial } from './holidays/ToyKit.js';
import { prefersReducedMotion, wallPrefersCalmMotion } from './MotionPolicy.js';
import { normalizeTheme } from './ThemeRegistry.js';

/** How fast the wind and the lights go under a calm sky. */
const CALM_PACE = 0.45;
/** A holiday that arrives this soon after the page belongs to its first pictures. */
const OPENING_SECONDS = 10;
/** After a late picture everything goes on from where it was, without a jump. */
const LONGEST_STEP_SECONDS = 0.1;
/** So far from the wide view, the camera is on its way to a planet and has left the little moon. */
const LEFT_BEHIND = 7;

export class HolidayScene {
  /**
   * @param {any} scene
   * @param {any} renderer
   * @param {{ paint?: (look?: { wings?: number }) => any }} [parts] the material of the toys
   */
  constructor(scene, renderer, { paint } = {}) {
    this.scene = scene;
    this.clock = toyClock();
    this.paint = paint ?? ((look) => toyMaterial(renderer, this.clock, look));
    this.material = null;
    this.stage = new THREE.Group();
    this.stage.userData.kidsGalaxyHolidayScene = true;
    this.moon = new THREE.Group();
    this.moon.scale.setScalar(TOY_SIZE);
    /** Lights, weather and visitors: they belong to the whole wall. */
    this.air = new THREE.Group();
    this.stage.add(this.moon, this.air);
    this.greeting = new Greeting(() => prefersReducedMotion());
    this.living = [];
    this.passages = [];
    /** Half the width and height of the view, one unit away. */
    this.edge = [0.5435, 0.3057];
    this.shown = '';
    /** What the manager wrote for today. It greets together with the little moon. */
    this.words = '';
    this.calm = true;
    /** How far the camera is on its way to a planet. 0 is the wide view. */
    this.away = 0;
    /** Seconds since the page was opened, and the slower time of the scenery. */
    this.awake = 0;
    this.time = 0;
    this.last = 0;
    this.since = 0;
    scene.add(this.stage);
  }

  /** What the wall shows now, or null on a day without a holiday. */
  get group() {
    return this.shown ? this.stage : null;
  }

  applyBehavior(behavior) {
    const theme = normalizeTheme(behavior?.theme);
    this.calm = wallPrefersCalmMotion(behavior);
    const wanted = behavior?.ambient_effects === false || !HOLIDAY_SCENERY[theme] ? '' : theme;
    const words = behavior?.wall_words || '';
    const hasNewWords = words !== '' && words !== this.words;
    const hasNewSky = wanted !== this.shown;
    this.words = words;
    if (hasNewSky) this.dress(wanted);
    if (hasNewWords || (hasNewSky && this.shown)) {
      this.greeting.begin({ atOnce: this.awake < OPENING_SECONDS });
    }
  }

  /** The greeting comes back, because somebody asked for it. */
  greet() {
    if (this.shown || this.words) this.greeting.begin();
  }

  dress(theme) {
    this.clear();
    this.shown = theme;
    if (!theme) return;
    try {
      this.build(theme);
    } catch (error) {
      // The planets are worth more than a decoration.
      console.error('The holiday scene could not be built', error);
      this.clear();
      this.shown = '';
    }
  }

  build(theme) {
    this.material ??= this.paint();
    const today = new Date();
    const kit = {
      clock: this.clock,
      material: this.material,
      wings: (beats) => this.paint({ wings: beats }),
      random: seeded(theme.length),
      // From the autumn on, the new year is the next one.
      year: today.getFullYear() + (today.getMonth() > 6 ? 1 : 0),
    };
    const { shapes, living = [], sun = 1, sky = [], weather = [], passages = [] } = HOLIDAY_SCENERY[theme](kit);
    this.clock.uSun.value = sun;
    shapes.forEach((shape) => {
      const mesh = new THREE.Mesh(shape, this.material);
      mesh.frustumCulled = false;
      this.moon.add(mesh);
    });
    this.living = living.map(({ mesh, at, move }) => {
      mesh.frustumCulled = false;
      mesh.applyMatrix4(standAt(at));
      this.moon.add(mesh);
      return { mesh, home: mesh.position.clone(), move };
    });
    this.passages = passages;
    [...sky, ...weather, ...passages.map(({ visitor }) => visitor)].forEach((thing) => this.air.add(thing));
    this.since = this.time;
    this.stage.userData.kidsGalaxyHolidayTheme = theme;
  }

  clear() {
    this.stage.traverse((thing) => {
      thing.geometry?.dispose();
      if (thing.isInstancedMesh) thing.dispose();
      if (thing.material && thing.material !== this.material) thing.material.dispose();
    });
    this.moon.clear();
    this.air.clear();
    this.living = [];
    this.passages = [];
  }

  update(t) {
    const seconds = Math.min(LONGEST_STEP_SECONDS, Math.max(0, t - this.last));
    this.last = t;
    this.awake += seconds;
    this.time += seconds * (this.calm ? CALM_PACE : 1);
    this.clock.uTime.value = this.time;
    // Nobody misses the greeting because the camera visits a planet.
    if (this.away === 0) this.greeting.advance(seconds);
    if (!this.shown) return;
    const here = this.time - this.since;
    this.moon.visible = this.lift > 0;
    if (this.moon.visible) this.living.forEach(({ mesh, home, move }) => move(mesh, here, home));
    this.passages.forEach((passage) => passage.update(here, this.edge, this.lift));
  }

  /** How far the greeting is there: it sinks while the camera leaves, and rises when it returns. */
  get lift() {
    return this.greeting.lift * (1 - this.away);
  }

  /**
   * Keep the place on the wall, whatever its shape and wherever the view looks from.
   *
   * @param {any} camera the one of the wide view
   * @param {any} [viewer] the one that takes this picture
   */
  standBefore(camera, viewer = camera) {
    this.away = Math.min(1, camera.position.distanceTo(viewer.position) / LEFT_BEHIND);
    if (!this.shown) return;
    this.stage.position.copy(camera.position);
    this.stage.quaternion.copy(camera.quaternion);
    const high = Math.tan(THREE.MathUtils.degToRad(camera.fov / 2));
    this.edge = [high * camera.aspect, high];
    moonPlace(this.edge, this.moon.position);
    this.moon.position.y -= (1 - this.lift) * BELOW_THE_EDGE;
  }

  dispose() {
    this.clear();
    this.material?.dispose();
    this.scene.remove(this.stage);
  }
}

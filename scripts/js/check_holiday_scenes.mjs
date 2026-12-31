/**
 * The holidays dress the wall and never get in its way.
 *
 * Builds every scene as the wall does, only without a graphics card, and measures the
 * promises of HolidayScene.js: planets pass in front of everything, the words keep their
 * corner, the scenery stays in its place while the view drifts, visitors keep far away and
 * come now and then, nothing stays behind after the holiday, and no scene is too heavy for
 * a small computer. The little moon greets for half a minute, and comes back when asked.
 */
import * as THREE from 'three';

import { GALLERY_EYE, GALLERY_TARGET, galleryFov } from './GalleryView.js';
import { HolidayScene } from './HolidayScene.js';
import { Greeting } from './holidays/Greeting.js';
import { HOLIDAY_SCENERY } from './holidays/index.js';
import { ORBITS, PlanetAnimator } from './PlanetAnimator.js';
import { RING_OUTER_RADIUS } from './SaturnPlanetRings.js';

let failures = 0;
const check = (name, ok, detail = '') => {
  if (!ok) failures += 1;
  console.log(`  ${ok ? 'ok  ' : 'FAIL'} ${name}${detail ? ` (${detail})` : ''}`);
};

/** What one scene may ask of a small graphics card, next to twenty planets. */
const MOST_TRIANGLES = 160_000;
const MOST_MEGABYTES = 9;
const MOST_DRAWS = 14;
/** The words begin at the left edge. The scenery begins behind the middle of the wall. */
const WORDS_END_AT = -0.06;
const SHAPES = [['16:9', 16 / 9], ['4:3', 4 / 3], ['21:9', 21 / 9]];
const TURN = Math.PI * 2;

const dressedFor = (theme) => {
  const wall = new HolidayScene(new THREE.Scene(), null, { paint: () => new THREE.MeshBasicMaterial() });
  wall.applyBehavior({ theme, ambient_effects: true });
  return wall;
};

function gallery(aspect, drift = 0) {
  const camera = new THREE.PerspectiveCamera(galleryFov(aspect), aspect, 0.1, 1000);
  const target = new THREE.Vector3(...GALLERY_TARGET);
  camera.position.set(...GALLERY_EYE).sub(target).applyAxisAngle(new THREE.Vector3(0, 1, 0), drift).add(target);
  camera.lookAt(target);
  camera.updateMatrixWorld(true);
  return camera;
}

/** Every point of every shape, in the world. Sparks fly in the shader: the place of their burst counts. */
function eachPoint(root, visit) {
  root.updateWorldMatrix(true, true);
  const point = new THREE.Vector3();
  const one = new THREE.Matrix4();
  root.traverseVisible((thing) => {
    if (thing.isPoints && thing.material.uniforms.uTo) visit(point.copy(thing.material.uniforms.uTo.value).applyMatrix4(thing.matrixWorld));
    const places = thing.isMesh && thing.geometry.attributes.position;
    if (!places) return;
    for (let copy = 0; copy < (thing.isInstancedMesh ? thing.count : 1); copy += 1) {
      one.copy(thing.matrixWorld);
      if (thing.isInstancedMesh) one.multiply(new THREE.Matrix4().fromArray(thing.instanceMatrix.array, copy * 16));
      for (let index = 0; index < places.count; index += 1) visit(point.fromBufferAttribute(places, index).applyMatrix4(one));
    }
  });
}

const [ACROSS, DOWN] = [64, 36];
const cellOf = ({ x, y }) => Math.min(ACROSS - 1, Math.floor(((x + 1) / 2) * ACROSS)) + ACROSS * Math.min(DOWN - 1, Math.floor(((1 - y) / 2) * DOWN));
const onWall = ({ x, y, z }) => Math.abs(x) < 1 && Math.abs(y) < 1 && z < 1;

/** For every part of the wall: how far away a planet or its ring can be there. */
function planetsOnWall(camera) {
  const animator = new PlanetAnimator();
  const far = new Float32Array(ACROSS * DOWN);
  const seen = new THREE.Vector3();
  const [right, up] = [0, 1].map((axis) => new THREE.Vector3().setFromMatrixColumn(camera.matrixWorld, axis));
  const slots = ORBITS.reduce((sum, { places }) => sum + places, 0);
  for (let slot = 0; slot < slots; slot += 1) {
    const orbit = animator.orbitParamsFor(`planet-${slot}`, slots, slot);
    for (let step = 0; step < 120; step += 1) {
      const middle = animator.positionOnOrbit({ ...orbit, M0: (step / 120) * TURN, n: 0 }, 0).clone();
      const distance = middle.distanceTo(camera.position) + RING_OUTER_RADIUS;
      for (let ring = 0; ring < 5; ring += 1) {
        for (let corner = 0; corner < 16; corner += 1) {
          const [reach, angle] = [(ring / 4) * RING_OUTER_RADIUS, (corner / 16) * TURN];
          seen.copy(middle).addScaledVector(right, Math.cos(angle) * reach).addScaledVector(up, Math.sin(angle) * reach).project(camera);
          if (onWall(seen)) far[cellOf(seen)] = Math.max(far[cellOf(seen)], distance);
        }
      }
    }
  }
  return far;
}

/** The wall lives on for a while, ten pictures a second. */
const live = (wall, seconds, each = () => {}) => {
  for (let step = 0; step < seconds * 10; step += 1) {
    wall.update(wall.last + 0.1);
    each(wall.greeting.lift);
  }
};

/** How many points of the little moon can be seen. */
function seenOfMoon(wall, camera) {
  let points = 0;
  const seen = new THREE.Vector3();
  wall.standBefore(camera);
  eachPoint(wall.moon, (point) => { if (onWall(seen.copy(point).project(camera))) points += 1; });
  return points;
}

const views = SHAPES.flatMap(([name, aspect]) => [0, 0.8, 2.4].map((drift) => {
  const camera = gallery(aspect, drift);
  return { name, camera, planets: planetsOnWall(camera), farthest: 0 };
}));
views.forEach((view) => { view.farthest = Math.max(...view.planets); });

for (const theme of Object.keys(HOLIDAY_SCENERY)) {
  console.log(`\n${theme}`);
  const wall = dressedFor(theme);
  check('dresses the wall', wall.shown === theme && wall.moon.children.length > 0);

  let [draws, triangles, bytes] = [0, 0, 0];
  wall.stage.traverse(({ geometry, isPoints, isInstancedMesh, count }) => {
    if (!geometry) return;
    draws += 1;
    const lists = [...Object.values(geometry.attributes), geometry.index].filter(Boolean);
    bytes += lists.reduce((sum, { array }) => sum + array.byteLength, 0);
    const copies = geometry.isInstancedBufferGeometry ? geometry.instanceCount : isInstancedMesh ? count : 1;
    if (!isPoints) triangles += ((geometry.index?.count ?? geometry.attributes.position.count) / 3) * copies;
  });
  check('is light enough', triangles <= MOST_TRIANGLES && bytes <= MOST_MEGABYTES * 1e6 && draws <= MOST_DRAWS,
    `${Math.round(triangles / 1000)} thousand triangles, ${(bytes / 1e6).toFixed(1)} MB, ${draws} shapes`);

  let [leftmost, hidden, highest] = [1, '', -1];
  const seen = new THREE.Vector3();
  for (const { name, camera, planets } of views) {
    wall.standBefore(camera);
    wall.update(12);
    eachPoint(wall.moon, (point) => {
      const distance = point.distanceTo(camera.position);
      seen.copy(point).project(camera);
      if (!onWall(seen)) return;
      leftmost = Math.min(leftmost, seen.x);
      highest = Math.max(highest, seen.y);
      if (distance < planets[cellOf(seen)]) hidden = `${name} at ${seen.x.toFixed(2)}, ${seen.y.toFixed(2)}`;
    });
  }
  check('every planet passes in front of it', hidden === '', hidden);
  check('leaves the corner to the words', leftmost > WORDS_END_AT, `begins at ${Math.round(((leftmost + 1) / 2) * 100)} % of the wall`);

  const places = [0, Math.PI / 2].map((drift) => {
    const camera = gallery(16 / 9, drift);
    wall.standBefore(camera);
    wall.moon.updateWorldMatrix(true, true);
    return wall.moon.localToWorld(new THREE.Vector3(0, 11.5, 0)).project(camera);
  });
  check('keeps its place while the view drifts', places[0].distanceTo(places[1]) < 1e-6);

  check('tells the holiday without the little moon', wall.air.children.length > 0);

  let nearest = Infinity;
  let visits = 0;
  for (let time = 0; time < 100; time += 4) {
    wall.passages.forEach((passage) => {
      passage.update(time, wall.edge, 0);
      if (!passage.visitor.visible) return;
      visits += 1;
      const camera = gallery(16 / 9, Math.PI / 2);
      eachPoint(passage.visitor, (point) => {
        if (onWall(seen.copy(point).project(camera))) nearest = Math.min(nearest, point.distanceTo(camera.position));
      });
    });
  }
  const { farthest } = views[0];
  if (wall.passages.length) check('visitors stay behind the farthest planet', visits > 0 && nearest > farthest && nearest < 200, `${nearest.toFixed(0)} behind ${farthest.toFixed(0)}`);

  if (wall.passages.length) {
    let busy = 0;
    for (let time = 0; time < 1200; time += 1) {
      const someone = wall.passages.map((passage) => {
        passage.update(time, wall.edge, 0);
        return passage.visitor.visible && (passage.visitor.children.length === 0 || passage.visitor.children.some(({ visible }) => visible));
      });
      if (someone.includes(true)) busy += 1;
    }
    check('visitors come now and then', busy > 200 && busy < 720, `${Math.round(busy / 12)} % of the time`);
  }
  if (theme === 'remembrance-day') check('is quiet: a few petals and no visitor', wall.passages.length === 0 && wall.air.children.length === 1);

  let kept = 0;
  wall.stage.traverse(({ geometry }) => {
    if (!geometry) return;
    kept += 1;
    const forget = () => { kept -= 1; geometry.removeEventListener('dispose', forget); };
    geometry.addEventListener('dispose', forget);
  });
  wall.applyBehavior({ theme: 'default', ambient_effects: true });
  check('leaves nothing behind', kept === 0 && wall.group === null && wall.moon.children.length + wall.air.children.length === 0, `${kept} shapes stay`);
}

console.log('\nThe little moon greets and leaves');
const [WIDE] = [gallery(16 / 9)];
const opened = dressedFor('christmas');
check('is there on the first picture of the page', opened.greeting.lift === 1);
let onTheWall = 0;
live(opened, 60, (lift) => { if (lift > 0) onTheWall += 0.1; });
check('leaves after half a minute', onTheWall > 25 && onTheWall < 35, `${onTheWall.toFixed(0)} s`);
check('is not drawn any more', opened.moon.visible === false && opened.group !== null);

const later = new HolidayScene(new THREE.Scene(), null, { paint: () => new THREE.MeshBasicMaterial() });
live(later, 60);
later.applyBehavior({ theme: 'halloween', ambient_effects: true });
check('rises when a holiday begins during the day', later.greeting.lift < 0.01);
for (const [name, aspect] of SHAPES) {
  check(`starts below the edge of a ${name} wall`, seenOfMoon(later, gallery(aspect)) === 0);
}
const heights = [];
live(later, 4, (lift) => heights.push(lift));
check('rises without a jump', heights.every((lift, index) => index === 0 || Math.abs(lift - heights[index - 1]) < 0.08));
check('stands in its place then', heights[heights.length - 1] === 1 && seenOfMoon(later, WIDE) > 1000);

live(opened, 1);
opened.greet();
live(opened, 4);
check('comes back when somebody asks', opened.greeting.lift === 1 && opened.moon.visible);
live(opened, 25);
const before = opened.greeting.lift;
opened.greet();
check('does not jump when it is asked again', Math.abs(opened.greeting.lift - before) < 0.01);
live(opened, 24);
check('and stays a while longer', opened.greeting.lift === 1);
live(opened, 12);
check('then leaves again', opened.moon.visible === false);

const visitor = WIDE.clone();
visitor.position.z -= 20;
opened.greet();
opened.standBefore(WIDE, visitor);
live(opened, 60);
check('waits while the camera visits a planet', opened.greeting.lift < 0.01 && !opened.greeting.isOver);
opened.standBefore(WIDE);
live(opened, 4);
check('and greets when the wide view is back', opened.greeting.lift === 1);
opened.standBefore(WIDE, visitor);
live(opened, 0.1);
check('is out of sight when the camera leaves during its greeting', opened.moon.visible === false);

const still = new Greeting(() => true);
still.begin();
const steps = [];
for (let step = 0; step < 400; step += 1) {
  steps.push(still.lift);
  still.advance(0.1);
}
check('stands still for whoever asks for less motion', steps[0] === 1 && steps[399] === 0 && steps.every((lift) => lift === 0 || lift === 1));

const plain = dressedFor('default');
plain.greet();
live(plain, 1);
check('stays away on a day without a holiday', plain.lift === 0 && plain.group === null && plain.moon.children.length === 0);

console.log('\nThe words for today');
const party = dressedFor('default');
live(party, 60);
const words = { theme: 'default', ambient_effects: true, wall_words: 'Bonne fête, Léa !' };
party.applyBehavior(words);
live(party, 4);
check('greet on an everyday sky too', party.lift === 1 && party.group === null);
live(party, 40);
party.applyBehavior({ ...words });
check('do not greet again with every answer of the room', party.lift === 0);
party.greet();
live(party, 4);
check('come back when somebody asks', party.lift === 1);
live(party, 40);
party.applyBehavior({ ...words, wall_words: '' });
live(party, 4);
check('leave without a greeting', party.lift === 0);
party.greet();
check('and there is nothing left to show again', party.lift === 0);

console.log('\nEvery holiday');
const without = dressedFor('christmas');
without.applyBehavior({ theme: 'christmas', ambient_effects: false });
check('a wall without effects has no scenery', without.group === null);
const { error } = console;
console.error = () => {};
const broken = new HolidayScene(new THREE.Scene(), null, { paint: () => { throw new Error('no graphics card'); } });
broken.applyBehavior({ theme: 'christmas', ambient_effects: true });
broken.update(1);
console.error = error;
check('a scene that cannot be built leaves the planets alone', broken.group === null);

if (failures) {
  console.error(`\n${failures} holiday scene check(s) failed.`);
  process.exit(1);
}
console.log('\nHoliday scene checks passed.');

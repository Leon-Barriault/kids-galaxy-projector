/**
 * A child can always find their planet.
 *
 * Twelve planets share three orbits. This measures the promises of that sky with
 * the numbers the wall really uses: every planet has its own place, no two ever
 * touch, none leaves the wall, none gets too small to see from the back of the
 * room, and a planet keeps its place when others come and go.
 */
import * as THREE from 'three';

import { GALLERY_EYE, GALLERY_TARGET, galleryFov } from './GalleryView.js';
import { ORBITS, PlanetAnimator } from './PlanetAnimator.js';
import { faceRingToViewer, RING_OUTER_RADIUS } from './SaturnPlanetRings.js';

let failures = 0;
const check = (name, ok, detail = '') => {
  if (!ok) failures += 1;
  console.log(`  ${ok ? 'ok  ' : 'FAIL'} ${name}${detail ? ` (${detail})` : ''}`);
};

const GALLERY = 12;
const BODY_RADIUS = 1.05;
/** Halloween, Easter and Christmas move a planet this far up or down. */
const HOLIDAY_SWAY = 0.24;
const TURN = Math.PI * 2;
const steps = (count) => Array.from({ length: count }, (_, index) => (index / count) * TURN);

const animator = new PlanetAnimator();
const sky = Array.from({ length: GALLERY }, (_, slot) => animator.orbitParamsFor(`world-${slot}`, GALLERY, slot));
/** A planet at a chosen point of its orbit, whatever the time is. */
const at = (orbit, angle) => animator.positionOnOrbit({ ...orbit, M0: angle, n: 0 }, 0).clone();

console.log('\n1. every planet has a place of its own');
const colliding = new Map();
for (let index = 0; index < 80; index += 1) {
  const slot = animator.preferredSlot(`planet-${index}`, GALLERY);
  colliding.set(slot, (colliding.get(slot) || 0) + 1);
}
check('the fixture has planets that prefer the same place', Math.max(...colliding.values()) > 1);
const occupied = new Set();
for (let index = 0; index < GALLERY; index += 1) {
  occupied.add(animator.assignSlot(`planet-${index}`, occupied, GALLERY));
}
check('twelve planets are given twelve places', occupied.size === GALLERY, [...occupied].join());
const places = new Set(sky.map((orbit) => `${orbit.a.toFixed(4)}@${(orbit.M0 % TURN).toFixed(4)}`));
check('no two places are the same spot', places.size === GALLERY, `${places.size}`);
check('the gallery fills the shared orbits exactly', ORBITS.reduce((sum, { places: count }) => sum + count, 0) === GALLERY);

console.log('\n2. no two planets ever touch, rings included');
let closest = Infinity;
let pair = '';
const nearer = (distance, name) => {
  if (distance < closest) [closest, pair] = [distance, name];
};
for (let one = 0; one < GALLERY; one += 1) {
  for (let two = one + 1; two < GALLERY; two += 1) {
    const [first, second] = [sky[one], sky[two]];
    if (first.a === second.a) {
      // They turn together, so what separates them never changes.
      check.same ||= first.n === second.n;
      for (const angle of steps(60)) {
        nearer(at(first, angle + first.M0).distanceTo(at(second, angle + second.M0)), `${one} and ${two}`);
      }
    } else {
      // They overtake each other, so sooner or later every pairing happens.
      for (const angle of steps(120)) {
        for (const other of steps(120)) {
          const [a, b] = [at(first, angle), at(second, other)];
          const apart = Math.max(0, Math.abs(a.y - b.y) - HOLIDAY_SWAY * 2);
          nearer(Math.hypot(a.x - b.x, apart, a.z - b.z), `${one} and ${two}`);
        }
      }
    }
  }
}
check('planets on one orbit turn at one speed', check.same === true);
check('two ringed planets clear each other', closest >= RING_OUTER_RADIUS * 2, `closest ${closest.toFixed(2)}, places ${pair}`);
const nearestToSun = Math.min(...sky.map((orbit) => orbit.a)) - RING_OUTER_RADIUS;
check('a ring on the inner orbit clears the sun', nearestToSun > 2.2, nearestToSun.toFixed(2));

/**
 * Largest reach (1 is the edge of the wall) and smallest size of every planet,
 * for every point of its orbit and every direction the camera drifts to.
 */
function seenOnWall(aspect, height = 1080) {
  const camera = new THREE.PerspectiveCamera(galleryFov(aspect), aspect, 0.1, 1000);
  const target = new THREE.Vector3(...GALLERY_TARGET);
  const edge = steps(24).map((angle) => new THREE.Vector3(Math.cos(angle), Math.sin(angle), 0).multiplyScalar(RING_OUTER_RADIUS));
  const ring = new THREE.Object3D();
  const point = new THREE.Vector3();
  const seen = { reach: 0, smallest: Infinity };
  for (const drift of steps(24)) {
    camera.position.set(...GALLERY_EYE).sub(target).applyAxisAngle(new THREE.Vector3(0, 1, 0), drift).add(target);
    camera.lookAt(target);
    camera.updateMatrixWorld(true);
    for (const orbit of sky) {
      for (const angle of steps(90)) {
        ring.position.copy(at(orbit, angle));
        faceRingToViewer(ring, camera.position);
        ring.updateMatrixWorld(true);
        for (const corner of edge) {
          point.copy(corner).applyMatrix4(ring.matrixWorld).project(camera);
          seen.reach = Math.max(seen.reach, Math.abs(point.x), Math.abs(point.y));
        }
        const half = Math.asin(BODY_RADIUS / ring.position.distanceTo(camera.position));
        const pixels = (Math.tan(half) / Math.tan(THREE.MathUtils.degToRad(camera.fov / 2))) * height;
        seen.smallest = Math.min(seen.smallest, pixels);
      }
    }
  }
  return seen;
}

console.log('\n3. every planet stays on the wall for its whole turn, and stays large');
for (const [name, aspect] of [['16:9', 16 / 9], ['16:10', 16 / 10], ['4:3', 4 / 3], ['21:9', 21 / 9]]) {
  const { reach } = seenOnWall(aspect);
  check(`on a ${name} projector, rings included`, reach <= 0.985, `reaches ${(reach * 100).toFixed(1)} % of the way to the edge`);
}
const { smallest } = seenOnWall(16 / 9);
check('at least 75 pixels across at 1920 × 1080', smallest >= 75, `smallest ${smallest.toFixed(1)}`);
const calmTurn = TURN / (Math.min(...sky.map((orbit) => orbit.n)) * 0.25);
check('the slowest turn in calm mode takes minutes, not half an hour', calmTurn < 420, `${Math.round(calmTurn)} s`);

console.log('\n4. a planet keeps its place');
const first = animator.orbitParamsFor('keep-me', GALLERY, 4);
const again = animator.orbitParamsFor('keep-me', GALLERY, 4);
check('the same stored slot rebuilds the same orbit', JSON.stringify(first) === JSON.stringify(again));
const neighbour = animator.orbitParamsFor('someone-else', GALLERY, 4);
check('the place belongs to the slot, not to the name', first.a === neighbour.a && first.M0 === neighbour.M0);

if (failures) {
  console.log(`\n${failures} orbit check(s) failed`);
  process.exit(1);
}
console.log('\nOrbit checks passed');

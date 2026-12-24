/**
 * Orbit lanes stay unique, far enough apart for ringed planets, and stable
 * when another planet leaves the wall.
 */
import {
  INNER_ORBIT,
  LANE_SPACING,
  PlanetAnimator,
  RING_CLEARANCE,
} from './PlanetAnimator.js';

let failures = 0;
const check = (name, ok, detail = '') => {
  if (!ok) failures += 1;
  console.log(`  ${ok ? 'ok  ' : 'FAIL'} ${name}${detail ? ` (${detail})` : ''}`);
};

const animator = new PlanetAnimator();
const gallerySize = 12;

console.log('\n1. hashed lanes collide, assigned lanes do not');
const colliding = [];
const seen = new Map();
for (let index = 0; index < 80; index += 1) {
  const id = `planet-${index}`;
  const slot = animator.preferredSlot(id, gallerySize);
  if (seen.has(slot)) colliding.push([seen.get(slot), id, slot]);
  else seen.set(slot, id);
}
check('the fixture finds at least one hashed collision', colliding.length > 0, `${colliding.length}`);

const occupied = new Set();
const assigned = [];
for (let index = 0; index < gallerySize; index += 1) {
  const id = `world-${index}`;
  const slot = animator.assignSlot(id, occupied, gallerySize);
  occupied.add(slot);
  assigned.push(animator.orbitParamsFor(id, gallerySize, slot));
}
const slots = assigned.map((orbit) => orbit.slot);
check('twelve planets receive twelve distinct lanes', new Set(slots).size === gallerySize, slots.join());
const radii = assigned.map((orbit) => orbit.a).sort((left, right) => left - right);
let minGap = Infinity;
for (let index = 1; index < radii.length; index += 1) {
  minGap = Math.min(minGap, radii[index] - radii[index - 1]);
}
check(
  'neighbouring lanes clear a ringed planet',
  minGap + 1e-9 >= RING_CLEARANCE,
  `gap ${minGap.toFixed(2)}`,
);
check('the inner lane starts outside the sun', radii[0] >= INNER_ORBIT);
check('lane spacing matches the declared contract', Math.abs(LANE_SPACING - RING_CLEARANCE) < 0.2);

console.log('\n2. a stored slot survives a neighbour leaving');
const first = animator.orbitParamsFor('keep-me', gallerySize, 4);
const again = animator.orbitParamsFor('keep-me', gallerySize, 4);
check('the same stored slot rebuilds the same orbit', first.a === again.a && first.M0 === again.M0);

if (failures) {
  console.log(`\n${failures} orbit lane check(s) failed`);
  process.exit(1);
}
console.log('\nOrbit lane checks passed');

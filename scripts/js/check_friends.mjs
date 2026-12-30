/**
 * The friends that fly round a planet: the crew of three astronauts.
 *
 * Builds each of them without a graphics card. A friend is one shape, it never touches its
 * planet, every planet shares it, and on the wide wall it is light: twelve planets with two
 * friends each may not slow a small computer down.
 */
import * as THREE from 'three';

import { createAstronaut, CREW, crewMember } from './Astronauts.js';
import { copyOfFriend, letGoOfFriend, showFriend, toyFriend } from './FriendShapes.js';
import { ball, part } from './holidays/ToyKit.js';

let failures = 0;
const check = (name, ok, detail = '') => {
  if (!ok) failures += 1;
  console.log(`  ${ok ? 'ok  ' : 'FAIL'} ${name}${detail ? ` (${detail})` : ''}`);
};

/** The nearest friend flies 1.65 from the middle of its planet, and a planet reaches 1.05. */
const ROOM = 1.65 - 1.05;
const TALLEST = 0.5;
const [MOST_TRIANGLES, MOST_FROM_AFAR] = [42_000, 6_000];
const CHILDREN = 60;

/** The visor of an astronaut is painted. Here nobody looks at it. */
const paint = new Proxy({}, { get: (_all, name) => (/^create/.test(String(name)) ? () => ({ addColorStop() {} }) : () => {}), set: () => true });
globalThis.document ??= { createElement: () => ({ getContext: () => paint }) };

const meshes = (friend) => {
  const all = [];
  friend.traverse((one) => { if (one.isMesh) all.push(one); });
  return all;
};
const triangles = (friend) => meshes(friend).reduce((sum, { geometry }) => sum + geometry.index.count / 3, 0);

function reach(friend) {
  friend.updateMatrixWorld(true);
  const at = new THREE.Vector3();
  const box = new THREE.Box3();
  let round = 0;
  for (const { geometry, matrixWorld } of meshes(friend)) {
    const places = geometry.attributes.position;
    for (let point = 0; point < places.count; point += 1) {
      at.fromBufferAttribute(places, point).applyMatrix4(matrixWorld);
      box.expandByPoint(at);
      round = Math.max(round, Math.hypot(at.x, at.z));
    }
  }
  return { box, round, high: Math.max(-box.min.y, box.max.y) };
}

/** How much of a friend has a colour. */
function share(friend, isColour) {
  const { color } = friend.geometry.attributes;
  let many = 0;
  for (let point = 0; point < color.count; point += 1) {
    if (isColour(color.getX(point), color.getY(point), color.getZ(point))) many += 1;
  }
  return many / color.count;
}

function measure(name, make, drawn) {
  console.log(`\n${name}`);
  const friend = make();
  const [afar, light] = [reach(friend), triangles(friend)];
  showFriend(friend, true);
  const [near, full] = [reach(friend), triangles(friend)];
  check(`is drawn in ${drawn}`, meshes(friend).length === drawn);
  check('never touches its planet, whichever way it turns', near.round < ROOM && afar.round < ROOM, near.round.toFixed(2));
  check('is as tall as a friend', near.high <= TALLEST && near.box.max.y - near.box.min.y >= 0.4, `${(near.box.max.y - near.box.min.y).toFixed(2)}`);
  check('is whole from close by', full <= MOST_TRIANGLES && full > light, `${full} triangles`);
  check('is light on the wide wall', light <= MOST_FROM_AFAR, `${light} triangles`);
  check('has the same outline there', [near.box, afar.box].every(({ min, max }) => [min, max].every((point) => Number.isFinite(point.x)))
    && near.box.min.distanceTo(afar.box.min) < 0.09 && near.box.max.distanceTo(afar.box.max) < 0.09,
  `${near.box.min.distanceTo(afar.box.min).toFixed(3)}, ${near.box.max.distanceTo(afar.box.max).toFixed(3)}`);
  const other = make();
  showFriend(other, true);
  check('is one shape for every planet, and none of them frees it',
    other.geometry === friend.geometry && meshes(friend).every(({ geometry }) => geometry.userData.kidsGalaxyShared));
  check('has a paint of its own', other.material !== friend.material);
  return friend;
}

const crew = CREW.map((_member, index) => measure(`astronaut ${index + 1}`, () => crewMember(index, null), 2));
const orange = (r, g, b) => r > 0.4 && g < r * 0.6 && b < 0.2;
check('two wear white, and one wears orange', crew.map((friend) => share(friend, orange) > 0.2).join() === 'false,false,true');

console.log('\non the planets');
const animator = { hashId: (text) => [...text].reduce((sum, letter) => (Math.imul(sum ^ letter.charCodeAt(0), 16777619)) >>> 0, 2166136261) };
const astronautOf = (id) => createAstronaut({ id, animator, scene: { renderer: null } }).userData.kidsGalaxyFriend;
const met = new Set(Array.from({ length: CHILDREN }, (_, index) => astronautOf(`planet-${index}`)));
check('all three astronauts can be met', met.size === 3);
check('a planet has the same astronaut after every start', astronautOf('planet-7') === astronautOf('planet-7'));

console.log('\nin the memory of the graphics card');
const left = [];
/** A friend that nobody else shows. */
const lonely = () => toyFriend('lonely', () => part(ball(0.3), 0xffffff), {}, null);
const [one, two] = [lonely(), lonely()];
const light = one.geometry;
light.addEventListener('dispose', () => left.push('light'));
showFriend(one, true);
one.geometry.addEventListener('dispose', () => left.push('whole'));
check('a close look at one planet takes nothing from the other one', left.length === 0 && two.geometry === light);
const card = copyOfFriend(one);
showFriend(one, false);
check('the whole shape stays while the card is painted', left.length === 0, left.join());
letGoOfFriend(card);
check('then it leaves the graphics card', left.join() === 'whole', left.join());
letGoOfFriend(one);
check('a planet that goes leaves the shape to the other one', left.join() === 'whole', left.join());
letGoOfFriend(two);
check('after the holiday nothing of it stays', left.join() === 'whole,light', left.join());
check('and next time it is there again', lonely().geometry === light);

if (failures) {
  console.log(`\n${failures} check(s) of the friends failed`);
  process.exit(1);
}
console.log('\nThe friends are ready to fly.');

/**
 * The friends that fly round a planet: the crew of three astronauts, and whoever takes
 * the place of a friend on a holiday.
 *
 * Builds each of them without a graphics card. A friend is one shape, it never touches its
 * planet, every planet shares it, and on the wide wall it is light: twenty planets with two
 * friends each may not slow a small computer down. After the holiday the friend that the
 * child chose is back.
 */
import * as THREE from 'three';

import { createAstronaut, CREW, crewMember } from './Astronauts.js';
import { createCardFriend } from './CardFriends.js';
import { copyOfFriend, letGoOfFriend, showFriend, toyFriend } from './FriendShapes.js';
import { dressFriends, HOLIDAY_FRIENDS } from './HolidayFriends.js';
import { ball, part } from './holidays/ToyKit.js';
import { THEME_NAMES } from './ThemeRegistry.js';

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

/** A planet, as far as its friends can see. */
function planet(id, companions) {
  const animator = { hashId: (text) => [...text].reduce((sum, letter) => (Math.imul(sum ^ letter.charCodeAt(0), 16777619)) >>> 0, 2166136261) };
  const scene = { renderer: null, all: new Set(), add(object) { this.all.add(object); } };
  const entity = {
    id,
    animator,
    scene,
    gone: [],
    createCompanion(type) {
      const friend = type === 'astronaut' ? createAstronaut(entity) : new THREE.Group();
      friend.userData.chosen = type;
      return friend;
    },
    disposeObject(object) {
      object.traverse(letGoOfFriend);
      scene.all.delete(object);
      entity.gone.push(object);
    },
  };
  entity.companions = companions.map((type) => {
    const object = entity.createCompanion(type);
    scene.add(object);
    return { type, object };
  });
  return entity;
}

const crew = CREW.map((_member, index) => measure(`astronaut ${index + 1}`, () => crewMember(index, null), 2));
const orange = (r, g, b) => r > 0.4 && g < r * 0.6 && b < 0.2;
check('two wear white, and one wears orange', crew.map((friend) => share(friend, orange) > 0.2).join() === 'false,false,true');

for (const [theme, places] of Object.entries(HOLIDAY_FRIENDS)) {
  check(`${theme} is a sky of this wall, and only these friends change`,
    THEME_NAMES.includes(theme) && Object.keys(places).join() === 'astronaut,satellite');
  for (const { name, create } of Object.values(places)) {
    measure(`${name}, ${theme}`, () => create({ renderer: null, seed: 1 }), 1);
  }
}
check('Remembrance Day and the night sky stay quiet', !HOLIDAY_FRIENDS['remembrance-day'] && !HOLIDAY_FRIENDS['night-sky']);

console.log('\ncolours');
const look = (theme, type) => HOLIDAY_FRIENDS[theme][type].create({ renderer: null, seed: 0 });
const red = (r, g, b) => r > 0.4 && g < 0.12 && b < 0.12;
const white = (r, g, b) => Math.min(r, g, b) > 0.75;
const green = (r, g, b) => g > r * 1.6 && g > b * 1.5;
const santa = look('christmas', 'astronaut');
check('Santa wears red, with white fur and a white beard', share(santa, red) > 0.1 && share(santa, white) > 0.3);
check('the leprechaun wears green', share(look('saint-patrick', 'astronaut'), green) > 0.3);
check('the pot is full of gold', share(look('saint-patrick', 'satellite'), (r, g, b) => r > 0.7 && g > 0.4 && b < 0.4) > 0.2);
check('Cupid has a red heart', share(look('valentine', 'astronaut'), red) > 0.02);

console.log('\non the planets');
const names = (many, type, theme) => new Set(Array.from({ length: many }, (_, index) => {
  const entity = planet(`planet-${index}`, [type]);
  if (theme) dressFriends(entity, theme);
  return entity.companions[0].object.userData.kidsGalaxyFriend;
}));
check('all three astronauts can be met', names(CHILDREN, 'astronaut').size === 3);
check('not every child finds the same egg or the same gift', names(CHILDREN, 'satellite', 'easter').size === 6 && names(CHILDREN, 'satellite', 'christmas').size === 4);
const again = () => planet('planet-7', ['astronaut']).companions[0].object.userData.kidsGalaxyFriend;
check('a planet has the same astronaut after every start', again() === again());

const visited = planet('planet-3', ['moon', 'astronaut', 'satellite', 'stars']);
const before = visited.companions.map(({ object }) => object);
visited.companions[1].object.visible = false;
dressFriends(visited, 'christmas');
const guests = visited.companions.map(({ object }) => object.userData.kidsGalaxyHolidayFriend ?? '');
check('Santa and a gift take their places, the moon and the stars stay', guests.join() === ',santa,gift,', guests.join());
check('a friend that waits stays hidden', visited.companions[1].object.visible === false && visited.companions[2].object.visible);
check('the friends of the child are put away', visited.gone.length === 2 && visited.gone.includes(before[1]) && visited.gone.includes(before[2]));
check('they cast a shadow', meshes(visited.companions[1].object).every(({ castShadow, receiveShadow }) => castShadow && receiveShadow));
const guest = visited.companions[1].object;
dressFriends(visited, 'christmas');
check('nobody changes clothes twice', visited.companions[1].object === guest);
dressFriends(visited, 'halloween');
check('the next holiday brings its own', visited.companions[1].object.userData.kidsGalaxyHolidayFriend === 'witch');
dressFriends(visited, 'default');
check('after the holiday the friends of the child are back',
  visited.companions.every(({ type, object }) => object.userData.chosen === type && !object.userData.kidsGalaxyHolidayFriend));
check('nobody stays behind', visited.scene.all.size === 4 && visited.companions.every(({ object }) => visited.scene.all.has(object)));

console.log('\non the printed card');
/** The edge of a card is 2.69 from the middle, and 0.25 of that stays white. */
const EDGE = 2.69;
const all = planet('planet-5', ['moon', 'astronaut', 'satellite', 'stars']);
all.companions.forEach(({ object }) => { object.position.set(0, 0, -1.8); object.visible = false; });
for (const theme of ['default', ...Object.keys(HOLIDAY_FRIENDS)]) {
  dressFriends(all, theme);
  const onCard = all.companions.map((record, index) => createCardFriend(record, index, EDGE));
  const boxes = onCard.map((friend) => new THREE.Box3().setFromObject(friend, true));
  check(`${theme}: every friend can be seen, beside the planet and on the paper`, onCard.every(({ visible }) => visible)
    && boxes.every(({ min, max }) => Math.hypot(Math.max(min.x, -max.x, 0), Math.max(min.y, -max.y, 0)) > 1.1
      && Math.max(-min.x, -min.y, max.x, max.y) < EDGE - 0.25));
  check(`${theme}: none of them stands before another one`, boxes.every((box, index) => boxes.every((next, other) => other <= index || !box.intersectsBox(next))));
}
const astronaut = createCardFriend(all.companions[1], 1, EDGE);
check('the card shows all of a friend, the wall keeps the light shape',
  triangles(astronaut) > MOST_FROM_AFAR && triangles(all.companions[1].object) <= MOST_FROM_AFAR);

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

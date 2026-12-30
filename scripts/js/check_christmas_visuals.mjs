/**
 * The trees on the planets and the ornaments of the asteroid belt at Christmas, without
 * a browser.
 *
 * All trees of a planet are one shape. The baubles stay one instanced cap plus a
 * non-shadow glint — the sun's shadow cube is the frame-time budget, so ornaments must
 * not grow a mesh per bauble or turn on transmission. Santa and the gifts are in
 * check_friends.mjs.
 */
import * as THREE from 'three';

import { christmasGrove } from './ChristmasGrove.js';
import {
  createOrnamentCapGeometry,
  createOrnamentHighlightGeometry,
  createOrnamentMaterial,
  themeBodyAttachments,
  themeBodyEuler,
} from './ThemeAsteroidFactory.js';

let failures = 0;
const check = (name, ok, detail = '') => {
  if (!ok) failures += 1;
  console.log(`  ${ok ? 'ok  ' : 'FAIL'} ${name}${detail ? ` (${detail})` : ''}`);
};

console.log('\nTrees round the mountains');
const PLANET = 1.05;
const mountains = [[0.8, 0.2, 0.55], [-0.7, 0.45, 0.5], [0.2, 0.9, -0.35], [-0.2, -0.85, 0.48], [0.65, -0.48, -0.58], [-0.75, -0.2, -0.62]]
  .map((way, index) => ({ direction: new THREE.Vector3(...way).normalize(), width: 0.6, depth: 0.34, height: 0.3, seed: 2_147_000_000 + index * 7919 }));
const wood = () => christmasGrove(/** @type {any} */ ({ mountainDefinitions: () => mountains, scene: { renderer: null } }));
const grove = wood();
const { position, color, light } = grove.geometry.attributes;
const [at, nearest, farthest] = [new THREE.Vector3(), [], []];
let lamps = 0;
mountains.forEach((_mountain, index) => { nearest[index] = Infinity; farthest[index] = 0; });
let [deepest, highest, green] = [Infinity, 0, 0];
for (let point = 0; point < position.count; point += 1) {
  at.fromBufferAttribute(position, point);
  const angles = mountains.map(({ direction }) => at.angleTo(direction));
  const mountain = angles.indexOf(Math.min(...angles));
  nearest[mountain] = Math.min(nearest[mountain], angles[mountain]);
  farthest[mountain] = Math.max(farthest[mountain], angles[mountain]);
  deepest = Math.min(deepest, at.length());
  highest = Math.max(highest, at.length());
  if (color.getY(point) > color.getX(point) * 1.5) green += 1;
  if (light.getX(point) + light.getY(point) + light.getZ(point) > 0.2) lamps += 1;
}
const triangles = grove.geometry.index.count / 3;
check('all trees of a planet are drawn in one go', grove.isMesh && grove.children.length === 0 && grove.userData.kidsGalaxyChristmasGrove === true);
check('they are light', triangles > 3000 && triangles < 20_000, `${triangles} triangles`);
check('every mountain has trees', farthest.every((angle) => angle > 0));
check('nobody plants a tree on a mountain of the child', nearest.every((angle) => angle > 0.04), nearest.map((angle) => angle.toFixed(2)).join(' '));
check('they stand on the ground', deepest > PLANET * 0.93 && deepest < PLANET && highest > PLANET + 0.2 && highest < PLANET + 0.6, `${deepest.toFixed(2)} to ${highest.toFixed(2)}`);
check('they are green, with lights', green / position.count > 0.3 && lamps > 100);
check('a planet has the same trees after every start', wood().geometry.attributes.position.array.join() === position.array.join());
check('the planet frees them after Christmas', !grove.geometry.userData.kidsGalaxyShared);

console.log('\nGlass ornaments');
const glass = createOrnamentMaterial();
check('glass is a physical material', glass.isMeshPhysicalMaterial === true);
check('glass roughness is low', glass.roughness < 0.15, `${glass.roughness}`);
check('glass clearcoat is on', glass.clearcoat >= 0.8, `${glass.clearcoat}`);
check('glass does not transmit', glass.transmission === 0);
check('glass specular stays bright', glass.specularIntensity >= 1);

const radius = 0.16;
const cap = createOrnamentCapGeometry(radius);
cap.computeBoundingBox();
check('cap carries a hook', cap.userData.kidsGalaxyOrnamentHook === true);
check(
  'hook rises above the bauble',
  cap.boundingBox.max.y > radius * 1.25,
  `max y ${cap.boundingBox.max.y.toFixed(3)}`,
);
const highlight = createOrnamentHighlightGeometry(radius);
highlight.computeBoundingBox();
check(
  'highlight sits on the front of the bauble',
  highlight.boundingBox.max.z > radius * 0.9,
  `max z ${highlight.boundingBox.max.z.toFixed(3)}`,
);

const attachments = themeBodyAttachments('ornament', radius);
check('ornament adds a cap and a highlight', attachments.length === 2);
check('cap is the only shadow caster', attachments[0].castShadow === true && attachments[0].marker === 'kidsGalaxyOrnamentCaps');
check(
  'highlight does not cast',
  attachments[1].castShadow === false && attachments[1].material.isMeshBasicMaterial === true,
);
check('cap metal reads as metal', attachments[0].material.metalness > 0.7);
const pumpkin = themeBodyAttachments('pumpkin', radius);
check('pumpkin stems stay one shadow-casting attachment', pumpkin.length === 1 && pumpkin[0].castShadow === true && pumpkin[0].marker === 'kidsGalaxyPumpkinStems');
check('rocks gain no attachment', themeBodyAttachments('rock', radius).length === 0);

const upright = themeBodyEuler('ornament', 0.5, [1, 2, 3]);
const tilted = themeBodyEuler('ornament', 0, [1, 2, 3]);
check('ornaments have no pitch or roll', upright[0] === 0 && upright[2] === 0 && tilted[0] === 0 && tilted[2] === 0);
check('ornament yaw stays small', Math.abs(upright[1]) < 0.01 && Math.abs(tilted[1]) < 0.5);
check('other bodies keep their tumble', themeBodyEuler('rock', 0.2, [1, 2, 3]).join(',') === '1,2,3');

if (failures) {
  console.log(`\n${failures} Christmas visual check(s) failed`);
  process.exit(1);
}
console.log('\nChristmas visual checks passed.');

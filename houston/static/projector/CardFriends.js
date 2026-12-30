/**
 * The moon, the satellite and the stars as the printed card has always shown them.
 *
 * The wall has its own, more real ones in CompanionModels.js. A card that a family
 * prints again must look like the one they already have, so the card keeps these.
 */
import * as THREE from 'three';

import { copyOfFriend } from './FriendShapes.js';
import { createPolishedFeatureMaterial } from './PlanetSurface.js';

function cardMoon() {
  return new THREE.Mesh(
    new THREE.SphereGeometry(0.24, 24, 20),
    createPolishedFeatureMaterial(0xbfc5d1, { roughness: 0.72, clearcoat: 0.12 }),
  );
}

function cardStars() {
  const group = new THREE.Group();
  const positions = [
    [-0.18, 0.06, 0],
    [0.16, 0.16, 0.04],
    [0.08, -0.15, -0.03],
    [-0.05, 0.26, 0.02],
  ];
  positions.forEach((position, index) => {
    const star = new THREE.Mesh(
      new THREE.OctahedronGeometry(index === 0 ? 0.1 : 0.075, 0),
      new THREE.MeshBasicMaterial({ color: index % 2 === 0 ? 0xffef72 : 0xffbd4a }),
    );
    star.position.set(...position);
    group.add(star);
  });
  return group;
}

function cardSatellite() {
  const group = new THREE.Group();
  const add = (width, height, depth, x, color, roughness, metalness) => {
    const part = new THREE.Mesh(
      new THREE.BoxGeometry(width, height, depth),
      new THREE.MeshStandardMaterial({ color, roughness, metalness }),
    );
    part.position.x = x;
    group.add(part);
  };
  add(0.2, 0.18, 0.28, 0, 0xd6dbe3, 0.35, 0.65);
  add(0.36, 0.025, 0.2, -0.29, 0x2878d0, 0.45, 0.3);
  add(0.36, 0.025, 0.2, 0.29, 0x2878d0, 0.45, 0.3);
  group.scale.setScalar(0.9);
  // Its wings are flat. It leans, so that they can be seen.
  group.rotation.x = 0.8;
  const satellite = new THREE.Group();
  satellite.add(group);
  return satellite;
}

/** A friend in its holiday clothes, and an astronaut, go on the card as they are. */
function friendOnPaper({ type, object }) {
  if (type === 'astronaut' || object.userData.kidsGalaxyHolidayFriend) return copyOfFriend(object);
  const friend = { moon: cardMoon, stars: cardStars, satellite: cardSatellite }[type]();
  friend.traverse((part) => {
    part.userData.kidsGalaxyCardOnly = part.isMesh;
  });
  return friend;
}

/** The corners of the card. There a friend is beside the planet, and outside its ring. */
const CORNERS = Object.freeze([[1, 1], [-1, -1], [-1, 1], [1, -1]]);
/** How far a corner is from the middle, as a share of the way to the edge of the card. */
const [ASIDE, HIGH] = [0.58, 0.42];

/**
 * The friend as the card shows it.
 *
 * On the wall it flies round the planet. A picture of that moment could show it before the
 * drawing, or not at all while it is behind the planet. On paper every friend has a corner
 * of its own and looks at us, so the card is the same each time.
 *
 * @param {{ type: string, object: any }} record
 * @param {number} index its place among the friends of the planet
 * @param {number} edge how far the edge of the card is from its middle
 */
export function createCardFriend(record, index, edge) {
  const friend = friendOnPaper(record);
  const [side, up] = CORNERS[index % CORNERS.length];
  friend.position.set(side * ASIDE * edge, up * HIGH * edge, 0.3);
  friend.rotation.set(0.1, side * -0.4, side * -0.08);
  return friend;
}

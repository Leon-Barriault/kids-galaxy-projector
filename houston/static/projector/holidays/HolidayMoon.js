/**
 * The little moon at the foot of the wall that greets in the dress of a holiday.
 *
 * It rises in the corner on the right, below the galaxy and behind every orbit: a planet
 * passes in front of it and is never hidden, and the words on the left stay free. Ground
 * and toys become one shape. Places are given on the ground: x to the right, z towards the
 * viewer, with 0 at the top of the moon.
 */
import * as THREE from 'three';

import { join, part, put, seeded, UP } from './ToyKit.js';

export const MOON_RADIUS = 11.5;
/** How much larger than life the moon and its toys are. */
export const TOY_SIZE = 1.5;
/** The middle of the little moon: this deep, and this far from the corner on the right. */
const DEPTH = 48;
const FROM_CORNER = Object.freeze([-12.5, -11.5]);
/** So far down nothing of it can be seen, not even the highest tree. */
export const BELOW_THE_EDGE = 17;
/** The part that can be seen: the rest is a plain ball. */
const SEEN = Object.freeze({ left: -12, right: 12, back: -5, front: 11 });
const STEPS = Object.freeze([108, 72]);
/** Toys near the edge lean out like on a small planet, but only half as much. */
const UPRIGHT = 0.55;

const direction = new THREE.Vector3();
const lean = new THREE.Quaternion();
const turn = new THREE.Quaternion();

function towards(x, z) {
  const [across, along] = [x / MOON_RADIUS, z / MOON_RADIUS];
  return direction.set(Math.sin(across), Math.cos(across) * Math.cos(along), Math.cos(across) * Math.sin(along));
}

/** Low hills, always the same ones. */
export function hills(x, z, high = 0.22) {
  return high * (Math.sin(x * 0.62 + 1.3) * Math.cos(z * 0.55) + 0.5 * Math.sin(x * 1.37 - z * 0.9 + 0.4) + 0.3 * Math.sin(z * 1.9 + x * 0.7));
}

/** The place on the ground, for whatever moves over it. */
export function groundAt(x, z, target) {
  return target.copy(towards(x, z)).multiplyScalar(MOON_RADIUS + hills(x, z));
}

/** The middle of the moon in front of the viewer. @param {number[]} edge half the width and height of the view, one unit away */
export function moonPlace(edge, target) {
  return target.set(edge[0] * DEPTH + FROM_CORNER[0], FROM_CORNER[1] - edge[1] * DEPTH, -DEPTH);
}

/** Where a toy stands on the wall: -1 is the edge on the left, 1 the edge on the right and the top. */
export function onTheWall({ x, z }, edge) {
  const middle = moonPlace(edge, new THREE.Vector3());
  const { x: across, y: up, z: near } = groundAt(x, z, new THREE.Vector3()).multiplyScalar(TOY_SIZE).add(middle);
  return [across / -near / edge[0], up / -near / edge[1]];
}

/**
 * Where something stands on the moon, and how it leans.
 *
 * @param {{ x: number, z: number, yaw?: number, size?: number, sink?: number, upright?: number }} place
 * @param {number} [high] of the hills
 */
export function standAt({ x, z, yaw = 0, size = 1, sink = 0, upright = UPRIGHT }, high) {
  const up = towards(x, z).clone();
  const foot = up.clone().multiplyScalar(MOON_RADIUS + hills(x, z, high) - sink);
  lean.setFromUnitVectors(UP, up.lerp(UP, upright).normalize());
  lean.multiply(turn.setFromAxisAngle(UP, yaw));
  return new THREE.Matrix4().compose(foot, lean, new THREE.Vector3(size, size, size));
}

/**
 * @param {{ paint: (x: number, z: number, high: number) => any, high?: number,
 *   toys: { x: number, z: number, foot?: number }[], lamps?: { x: number, z: number, reach: number, tint: number, glow?: number }[] }} scene
 */
function groundOf({ paint, high = 0.22, toys, lamps = [] }) {
  const [across, along] = STEPS;
  const points = (across + 1) * (along + 1);
  const position = new Float32Array(points * 3);
  const color = new Float32Array(points * 3);
  const light = new Float32Array(points * 3);
  const index = [];
  const shone = lamps.map((lamp) => ({ ...lamp, tint: new THREE.Color(lamp.tint) }));
  for (let row = 0; row <= along; row += 1) {
    for (let column = 0; column <= across; column += 1) {
      const to = (row * (across + 1) + column) * 3;
      const x = SEEN.left + ((SEEN.right - SEEN.left) * column) / across;
      const z = SEEN.back + ((SEEN.front - SEEN.back) * row) / along;
      const up = hills(x, z, high);
      towards(x, z).multiplyScalar(MOON_RADIUS + up).toArray(position, to);
      const own = paint(x, z, up / high).clone();
      // Whatever stands on the ground keeps some light away from it.
      let shade = 1;
      for (const toy of toys) {
        if (!toy.foot) continue;
        const near = Math.hypot(x - toy.x, z - toy.z) / toy.foot;
        if (near < 2.4) shade = Math.min(shade, 0.42 + 0.58 * THREE.MathUtils.smoothstep(near, 0.55, 1.75));
      }
      own.multiplyScalar(shade).toArray(color, to);
      for (const { x: lampX, z: lampZ, reach, tint, glow = 1 } of shone) {
        const share = glow * Math.exp(-(((x - lampX) ** 2 + (z - lampZ) ** 2) / reach ** 2) * 2.2) * shade;
        light[to] += (own.r * 0.8 + 0.09) * tint.r * share;
        light[to + 1] += (own.g * 0.8 + 0.09) * tint.g * share;
        light[to + 2] += (own.b * 0.8 + 0.09) * tint.b * share;
      }
      if (row < along && column < across) {
        const here = row * (across + 1) + column;
        index.push(here, here + across + 1, here + 1, here + 1, here + across + 1, here + across + 2);
      }
    }
  }
  const geometry = new THREE.BufferGeometry();
  geometry.setAttribute('position', new THREE.BufferAttribute(position, 3));
  geometry.setAttribute('color', new THREE.BufferAttribute(color, 3));
  geometry.setAttribute('light', new THREE.BufferAttribute(light, 3));
  geometry.setAttribute('finish', new THREE.BufferAttribute(new Float32Array(points * 3), 3));
  geometry.setIndex(index);
  geometry.computeVertexNormals();
  return geometry;
}

/**
 * The moon and everything that stands still on it, as shapes for one material.
 *
 * @param {{ paint: any, high?: number, lamps: any[], toys: any[] }} scene a toy is its parts and its place
 */
export function buildMoon(scene) {
  const rest = part(new THREE.SphereGeometry(MOON_RADIUS - 0.5, 48, 32), 0xffffff, { paint: () => scene.paint(0, 0, -1) });
  const toys = scene.toys.map(({ parts, ...place }) => put(parts, standAt(place, scene.high)));
  return [groundOf(scene), join([rest, ...toys])];
}

/** Many small things, spread out by chance but never on top of a toy. */
export function scatter(many, seed, toys, make, { from = [-10.5, -2.4], to = [10.5, 7.4], clear = 1.05 } = {}) {
  const random = seeded(seed);
  const placed = [];
  for (let attempt = 0; attempt < many * 12 && placed.length < many; attempt += 1) {
    const x = from[0] + random() * (to[0] - from[0]);
    const z = from[1] + random() * (to[1] - from[1]);
    if (toys.some((toy) => toy.foot && Math.hypot(toy.x - x, toy.z - z) < toy.foot * clear)) continue;
    placed.push({ x, z, yaw: random() * Math.PI * 2, ...make(random, placed.length) });
  }
  return placed;
}

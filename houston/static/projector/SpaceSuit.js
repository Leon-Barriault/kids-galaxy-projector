/**
 * A spacewalk suit, sewn out of simple shapes: soft cloth that folds where the body bends,
 * the backpack that keeps a person alive, hoses, lamps and a safety rope.
 *
 * It is as tall as a person: about 1.9 from the boots to the lamps, with the belt at 0.
 */
import * as THREE from 'three';

import { edgeOfTheVisor, HEAD, HELMET, onTheVisor } from './GoldenVisor.js';
import { mapleLeafShape } from './holidays/AutumnToys.js';
import { ball, colour, cutOut, facets, onTheWay, part, pill, post, put, ring, softBox, string } from './holidays/ToyKit.js';

const TURN = Math.PI * 2;
const SIDES = [-1, 1];
const [SHELL, HARD, GREY, STEEL, DARK, RUBBER] = [0xc9cdd7, 0xadb3c0, 0x8a93a4, 0x6f798a, 0x1e2430, 0x505a6b];
const [RED, BLUE, BRASS] = [0xd8343f, 0x2f6fd6, 0xe0a83a];
const FLAT = [Math.PI / 2, 0, 0];

/** Something between the numbers of a list, from its first at 0 to its last at 1. */
function between(list, share) {
  const place = Math.min(0.9999, Math.max(0, share)) * (list.length - 1);
  const first = Math.floor(place);
  return THREE.MathUtils.lerp(list[first], list[first + 1], THREE.MathUtils.smoothstep(place - first, 0, 1));
}

const lineThrough = (way) => new THREE.CatmullRomCurve3(way.map((point) => new THREE.Vector3(...point)), false, 'centripetal');

/** A tube along a way. `wide(share, round)` says how wide it is at a point of its skin. */
function tube(line, wide, { along, around, flat = [1, 1] }) {
  const [steps, sides] = [facets(along, 8), facets(around, 7)];
  const geometry = new THREE.TubeGeometry(line, steps, 1, sides, false);
  const { position, uv } = geometry.attributes;
  const [at, middle] = [new THREE.Vector3(), new THREE.Vector3()];
  for (let point = 0; point < position.count; point += 1) {
    const [share, round] = [uv.getX(point), uv.getY(point)];
    // The points of one round have one middle.
    if (point % (sides + 1) === 0) line.getPointAt(share, middle);
    at.fromBufferAttribute(position, point).sub(middle).multiplyScalar(wide(share, round));
    position.setXYZ(point, middle.x + at.x * flat[0], middle.y + at.y, middle.z + at.z * flat[1]);
  }
  geometry.computeVertexNormals();
  closeTheSeam(geometry, steps, sides);
  return geometry;
}

/** The first and the last line of points of a tube are in the same place, so they get the same light. */
function closeTheSeam({ attributes: { normal } }, along, around) {
  const [first, last] = [new THREE.Vector3(), new THREE.Vector3()];
  for (let step = 0; step <= along; step += 1) {
    const [a, b] = [step * (around + 1), step * (around + 1) + around];
    first.fromBufferAttribute(normal, a).add(last.fromBufferAttribute(normal, b)).normalize();
    normal.setXYZ(a, first.x, first.y, first.z);
    normal.setXYZ(b, first.x, first.y, first.z);
  }
}

/** How thick cloth lies: in puffs, with thin wrinkles that cross them. Both go from 0 to 1. */
function foldsOf(folds, seed) {
  const swing = (turns, share, round) => Math.sin((round * turns + seed * (turns + 0.7) + share * 2.3) * TURN);
  return {
    puff(share, round) {
      const place = share * folds + 0.2 * swing(1, share, round) + 0.12 * swing(2, share, round) + 0.05 * swing(3, share, round);
      return Math.sqrt(1 - (2 * (place - Math.floor(place)) - 1) ** 2);
    },
    wrinkle(share, round) {
      const one = Math.sin((share * folds * 1.9 + round * 3 + 0.35 * swing(2, share, round) + seed * 5) * TURN);
      const other = Math.sin((share * folds * 1.3 - round * 4 + 0.4 * swing(1, share, round) + seed * 9) * TURN);
      return Math.max(0, one * other) ** 2;
    },
  };
}

/**
 * Cloth round a part of the body. The folds are deep where it bends, and no light falls
 * into them.
 *
 * @param {number[][]} way
 * @param {{ tint: number, thick: number[], bends: number[], folds: number, deep: number, along: number, around: number,
 *   flat?: number[], seed?: number, stripes?: [number, number, number][] }} look `thick` and
 *   `bends` are lists along the way
 */
function cloth(way, { tint, thick, bends, folds, deep, along, around, flat, seed = 0, stripes = [] }) {
  const { puff, wrinkle } = foldsOf(folds, seed);
  const geometry = tube(lineThrough(way), (share, round) => {
    const bend = between(bends, share);
    return between(thick, share)
      * (1 - bend * deep * (1 - puff(share, round)) - (0.012 + bend * 0.045) * wrinkle(share, round));
  }, { along, around, flat });
  const [plain, shade] = [colour(tint), new THREE.Color()];
  return part(geometry, tint, {
    paint: (_at, _facing, share, round) => {
      const stripe = stripes.find(([from, to]) => share > from && share < to);
      const bend = between(bends, share);
      const dark = 0.62 * bend * (1 - puff(share, round)) ** 1.6 + (0.1 + 0.22 * bend) * wrinkle(share, round);
      return shade.copy(stripe ? colour(stripe[2]) : plain).multiplyScalar(1 - Math.min(0.75, dark));
    },
  });
}

/** A hose with ribs. */
function hose(way, thick, tint) {
  const ribs = 36;
  return part(tube(lineThrough(way), (share) => thick * (Math.round(share * ribs) % 2 ? 1.16 : 0.9), { along: ribs, around: 9 }), tint);
}

/** The planet with a ring that stands beside "Kids Galaxy". */
const sign = (where) => put([
  part(ball(0.13, 18, 14), 0xffa63d, { shine: 0.4 }),
  part(ring(0.2, 0.022, 26), 0x4fb8ff, { turn: [1.25, 0.32, 0], shine: 0.6 }),
], where);

function torso({ tint, trim }) {
  return [
    cloth([[0, -0.3, 0], [0, -0.1, 0.005], [0, 0.12, 0.01], [0, 0.32, 0], [0, 0.5, 0]], {
      tint, thick: [0.12, 0.215, 0.205, 0.245, 0.235, 0.12], bends: [0.8, 1, 0.75, 0.3, 0.22, 0.6], folds: 6, deep: 0.2, along: 50, around: 34, flat: [1.16, 0.88],
    }),
    // The belt joins the two halves of the suit.
    part(ring(0.2, 0.02, 36), STEEL, { at: [0, -0.02, 0], turn: FLAT, size: [1.2, 0.92, 1], shine: 0.7 }),
    part(ring(0.205, 0.011, 36), trim, { at: [0, 0.012, 0], turn: FLAT, size: [1.2, 0.92, 1], shine: 0.4 }),
    part(ring(0.135, 0.026, 32), STEEL, { at: [0, 0.505, 0.005], turn: FLAT, shine: 0.8 }),
    sign({ at: [0, 0.385, 0.212], turn: [-0.1, 0, 0], size: [0.27, 0.27, 0.14] }),
  ].flat();
}

/** The box on the chest, its knobs, and the hoses that bring air and water. */
function chest() {
  const lean = [-0.1, 0, 0];
  const knob = (x, y, tint) => part(post(0.018, 0.02, 0.03, 12), tint, { at: [x, y, 0.315], turn: [Math.PI / 2 - 0.1, 0, 0], shine: 0.6 });
  const plug = (x, y, tint) => [
    part(post(0.036, 0.04, 0.035, 18), tint, { at: [x, y, 0.225], turn: FLAT, shine: 0.9 }),
    part(ring(0.032, 0.007, 16), STEEL, { at: [x, y, 0.246], shine: 1 }),
  ].flat();
  return [
    part(softBox(0.24, 0.16, 0.1, 0.022), SHELL, { at: [0, 0.18, 0.25], turn: lean }),
    part(softBox(0.1, 0.045, 0.02, 0.008), DARK, { at: [-0.045, 0.215, 0.302], turn: lean, shine: 0.9 }),
    part(softBox(0.075, 0.012, 0.012, 0.004), 0x66f0c8, { at: [-0.045, 0.218, 0.312], turn: lean, glow: 0.7 }),
    part(softBox(0.09, 0.03, 0.02, 0.006), GREY, { at: [0.06, 0.15, 0.3], turn: lean }),
    knob(0.045, 0.215, RED), knob(0.09, 0.215, DARK), knob(-0.075, 0.15, DARK), knob(-0.02, 0.15, BRASS),
    ...SIDES.flatMap((side) => [
      plug(side * 0.155, 0.33, side < 0 ? BLUE : RED),
      plug(side * 0.175, 0.225, side < 0 ? RED : BLUE),
      hose([[side * 0.155, 0.33, 0.25], [side * 0.24, 0.29, 0.3], [side * 0.33, 0.16, 0.14], [side * 0.28, 0.08, -0.16]], 0.021, GREY),
      hose([[side * 0.175, 0.225, 0.25], [side * 0.26, 0.15, 0.27], [side * 0.31, 0.03, 0.1], [side * 0.25, -0.03, -0.16]], 0.019, HARD),
    ].flat()),
  ].flat();
}

/** Air, water, power and radio. Its small jets bring an astronaut home. */
function backpack({ trim }) {
  const groove = (wide, high, x, y) => part(softBox(wide, high, 0.012, 0.004), GREY, { at: [x, y, -0.388] });
  return [
    part(softBox(0.47, 0.6, 0.21, 0.045), SHELL, { at: [0, 0.27, -0.28] }),
    part(softBox(0.41, 0.09, 0.2, 0.035), HARD, { at: [0, 0.6, -0.27] }),
    groove(0.36, 0.008, 0, 0.42), groove(0.36, 0.008, 0, 0.14), groove(0.008, 0.27, -0.12, 0.28),
    sign({ at: [0.045, 0.28, -0.385], turn: [0, Math.PI, 0], size: [0.42, 0.42, 0.2] }),
    part(softBox(0.52, 0.17, 0.24, 0.04), HARD, { at: [0, -0.09, -0.27] }),
    part(softBox(0.4, 0.035, 0.014, 0.005), trim, { at: [0, -0.09, -0.392] }),
    ...SIDES.flatMap((side) => [
      part(softBox(0.05, 0.5, 0.12, 0.02), HARD, { at: [side * 0.255, 0.27, -0.28] }),
      ...[0.5, 0.05].map((high) => part(post(0.012, 0.022, 0.03, 12), DARK, {
        at: [side * 0.29, high, -0.28], turn: [0, 0, side * -Math.PI / 2], shine: 0.5,
      })),
    ].flat()),
    part(post(0.004, 0.006, 0.3, 6), STEEL, { at: [-0.17, 0.78, -0.3] }),
    part(ball(0.012, 8, 6), 0xff4f5e, { at: [-0.17, 0.935, -0.3], glow: 0.8 }),
  ].flat();
}

/** The white shell round the golden visor, with two lamps on each side and a camera. */
function helmet() {
  const rim = Array.from({ length: 40 }, (_, step) => onTheVisor(...edgeOfTheVisor((step / 40) * TURN), HELMET * 1.035).toArray());
  const lamps = [[0.022, 0.024], [-0.026, 0.017]].flatMap(([high, reach]) => [
    part(ring(reach, 0.0045, 16), DARK, { at: [0, high, 0.051] }),
    part(post(reach, reach, 0.008, 16), 0xfff6dc, { at: [0, high, 0.05], turn: FLAT, glow: 1.6 }),
  ].flat());
  return put([
    part(ball(HELMET, 42, 34), SHELL, { size: [1, 1.03, 1.02], shine: 0.55 }),
    part(string(rim, 0.0115, { around: 7, along: 80, closed: true }), GREY, { shine: 0.5 }),
    ...SIDES.flatMap((side) => [
      part(post(0.045, 0.045, 0.03, 20), HARD, { at: [side * HELMET, 0, -0.01], turn: [0, 0, Math.PI / 2] }),
      part(post(0.026, 0.026, 0.045, 16), STEEL, { at: [side * HELMET, 0, -0.01], turn: [0, 0, Math.PI / 2], shine: 0.8 }),
      put([part(softBox(0.062, 0.098, 0.1, 0.016), HARD), lamps], { at: [side * 0.212, 0.1, 0.05], turn: [0, side * 0.14, side * -0.12] }),
    ].flat()),
    part(softBox(0.05, 0.04, 0.08, 0.01), DARK, { at: [0.12, 0.2, 0.05] }),
    part(post(0.014, 0.014, 0.02, 14), STEEL, { at: [0.12, 0.2, 0.095], turn: FLAT, shine: 1 }),
  ], { at: [...HEAD] });
}

/** Four fingers and a thumb in a stiff glove. An open hand waves. */
function glove({ tint }, side, isOpen) {
  const finger = (x, index) => part(pill(0.0145, 0.055 - Math.abs(index - 1.4) * 0.006, 8), index % 2 ? HARD : tint, {
    at: [x * (isOpen ? 1.25 : 1), 0.128, isOpen ? 0.004 : 0.02], turn: isOpen ? [0.12, 0, x * -5] : [0.75, 0, 0],
  });
  return [
    part(post(0.074, 0.07, 0.03, 20), STEEL, { shine: 0.8 }),
    part(post(0.066, 0.074, 0.05, 20), HARD, { at: [0, 0.03, 0] }),
    part(ball(0.056, 16, 12), tint, { at: [0, 0.078, 0.004], size: [1.02, 0.95, 0.62] }),
    part(ball(0.042, 14, 10), RUBBER, { at: [0, 0.078, 0.018], size: [1, 0.9, 0.62] }),
    ...[-0.036, -0.012, 0.012, 0.036].map(finger),
    part(pill(0.016, 0.045, 8), HARD, { at: [side * -0.062, 0.085, 0.014], turn: [0.2, 0, side * 0.85] }),
  ].flat();
}

/** @param {{ tint: number, trim: number }} look @param {number[][]} way from the shoulder over the elbow to the wrist */
function arm(look, way, isOpen = false) {
  const [shoulder, elbow, wrist] = way;
  const { tint, trim } = look;
  return [
    part(ball(0.118, 22, 18), tint, { at: [shoulder[0] * 0.94, shoulder[1], shoulder[2]], size: [1, 1.05, 1.02] }),
    cloth(way, {
      tint, thick: [0.1, 0.114, 0.104, 0.098, 0.1, 0.088, 0.068], bends: [0.3, 0.25, 0.8, 1, 0.85, 0.4, 0.4], folds: 8, deep: 0.3, along: 50, around: 24, seed: wrist[1], stripes: [[0.17, 0.215, trim], [0.235, 0.255, trim]],
    }),
    put(glove(look, Math.sign(shoulder[0]), isOpen), onTheWay(elbow, wrist)),
  ].flat();
}

/** @param {{ tint: number, trim: number }} look @param {number[][]} way from the hip over the knee to the ankle @param {number} tip how far the toes point down */
function leg({ tint, trim }, way, tip) {
  return [
    cloth(way, {
      tint, thick: [0.128, 0.146, 0.134, 0.122, 0.128, 0.114, 0.092], bends: [0.55, 0.3, 0.75, 1, 0.85, 0.35, 0.6], folds: 9, deep: 0.28, along: 52, around: 26, seed: way[2][2], stripes: [[0.17, 0.215, trim], [0.235, 0.252, trim]],
    }),
    put([
      part(post(0.094, 0.1, 0.05, 24), HARD, { at: [0, 0.03, 0] }),
      part(ball(0.1, 22, 16), SHELL, { at: [0, -0.03, 0.05], size: [0.92, 0.78, 1.5] }),
      part(ball(0.102, 22, 10), STEEL, { at: [0, -0.088, 0.052], size: [0.96, 0.34, 1.52] }),
      part(ring(0.088, 0.011, 24), GREY, { at: [0, -0.022, 0.075], turn: [-0.35, 0, 0], size: [1.03, 0.9, 1.6] }),
    ], { at: way[2], turn: [tip, 0, 0] }),
  ].flat();
}

/** The flag on a shoulder. */
function flag(shoulder) {
  const side = Math.sign(shoulder[0]);
  return put([
    part(softBox(0.094, 0.056, 0.01, 0.004), DARK, { at: [0, 0, -0.003] }),
    part(softBox(0.088, 0.05, 0.012, 0.004), 0xffffff),
    ...SIDES.map((end) => part(softBox(0.023, 0.05, 0.014, 0.004), 0xd8202c, { at: [end * 0.033, 0, 0] })),
    part(cutOut(mapleLeafShape(0.03), 0.004, 0.002, { smooth: 2, soft: 1 }), 0xd8202c, { at: [0, 0, 0.008] }),
  ], { at: [shoulder[0] * 0.94 + side * 0.044, shoulder[1] + 0.03, shoulder[2] + 0.121], turn: [-0.24, side * 0.35, 0], size: 1.1 });
}

/** It keeps an astronaut from floating away. */
function rope() {
  const [near, far] = [[0.262, -0.02, 0.07], [0.98, -0.12, -0.5]];
  const hook = (at, turn) => part(ring(0.028, 0.007, 18), BRASS, { at, turn: [0, turn, 0], shine: 1 });
  return [
    hook(near, 0.6),
    part(string([near, [0.36, -0.12, 0.17], [0.52, -0.26, 0.1], [0.78, -0.3, -0.16], far], 0.0105, { around: 6, along: 34 }), 0xe6d9b4),
    hook(far, 1.1),
  ].flat();
}

/**
 * @param {{ tint: number, trim: number }} look the colours of the cloth and of its stripes
 * @param {{ arms: number[][][], legs: number[][][], toes: number[], waves?: boolean, onRope?: boolean }} pose
 */
export function spaceSuit(look, { arms, legs, toes, waves = false, onRope = false }) {
  return [
    ...torso(look), ...chest(), ...backpack(look), ...helmet(), ...flag(arms[0][0]),
    ...arm(look, arms[0]), ...arm(look, arms[1], waves),
    ...legs.flatMap((way, side) => leg(look, way, toes[side])),
    ...(onRope ? rope() : []),
  ];
}

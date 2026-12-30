/** Cupid: on Valentine's Day he flies over the little moon and round the planets. */
import { heartShape, plumpHeart } from './PartyToys.js';
import { ball, cutOut, part, post, put, ring, shaped, string, turned } from './ToyKit.js';

const [SKIN, ROSY] = [0xf4bc92, 0xf58d7c];
const [CURLS, CURLS_LIGHT] = [0xf2ab32, 0xffc95a];
const [DRESS, SASH, RED, GOLD] = [0xfffaf4, 0xff7fa6, 0xe8274b, 0xffc93c];
const SIDES = [-1, 1];
const LIMB = Object.freeze({ around: 10, along: 8 });

/** A white dress with a sash, chubby legs and golden sandals. One leg is up: he flies. */
function body() {
  const legs = SIDES.flatMap((side) => {
    const foot = side < 0 ? [side * 0.24, 0.1, 0.04] : [side * 0.24, 0.26, -0.3];
    return [
      part(string([[side * 0.16, 0.6, 0], [side * 0.22, 0.36, 0.08], foot], 0.105, LIMB), SKIN),
      part(ball(0.112, 12, 10), SKIN, { at: foot }),
      part(ball(0.13, 14, 10), GOLD, { at: [foot[0], foot[1] - 0.06, foot[2] + 0.05], size: [0.85, 0.75, 1.3], shine: 0.8 }),
    ].flat();
  });
  return [
    part(turned([[0.44, 0.5], [0.43, 0.56], [0.31, 0.88], [0.34, 1.1], [0.23, 1.3], [0, 1.36]], 26, 14), DRESS),
    part(ball(0.42, 20, 8), DRESS, { at: [0, 0.52, 0], size: [1, 0.1, 1] }),
    part(ring(0.305, 0.05, 24), SASH, { at: [0, 0.9, 0], turn: [Math.PI / 2, 0, 0] }),
    part(cutOut(heartShape(0.24), 0.04, 0.03), RED, { at: [0, 0.89, 0.35], shine: 0.7 }),
    ...legs,
  ].flat();
}

/** Puffy feathers: how far each one is lifted, how long and how wide it is. */
const FEATHERS = [[1.12, 0.46, 0.2], [0.78, 0.6, 0.22], [0.42, 0.62, 0.21], [0.08, 0.5, 0.19], [-0.28, 0.36, 0.16]];

const wings = () => SIDES.flatMap((side) => FEATHERS.flatMap(([lift, long, wide], index) => part(ball(1, 16, 12), index % 2 ? 0xffffff : 0xffe1ea, {
  at: [side * (0.1 + Math.cos(lift) * long), Math.sin(lift) * long, index * -0.03],
  turn: [0, side * -0.2, side * lift],
  size: [long, wide, 0.085],
})));

/** A love letter without words. */
export const wingedHeart = () => [
  ...part(plumpHeart(1.15), RED, { shine: 0.85 }),
  ...put(wings(), { at: [0, 0.14, -0.1], size: [1.2, 1.1, 1.2] }),
];

function face() {
  const smile = shaped(ball(0.1, 16, 12), (at) => { at.y = Math.min(0.01, at.y); });
  return [
    part(ball(0.42, 26, 20), SKIN, { at: [0, 1.7, 0.02], size: [1.03, 0.97, 0.98] }),
    ...SIDES.flatMap((side) => [
      part(ball(0.085, 12, 10), SKIN, { at: [side * 0.42, 1.67, 0], size: [0.7, 1, 0.8] }),
      part(ball(0.095, 12, 10), ROSY, { at: [side * 0.25, 1.6, 0.325], size: [1, 0.8, 0.5] }),
      part(ball(0.056, 12, 10), 0x3a2430, { at: [side * 0.145, 1.725, 0.395], size: [0.9, 1.3, 0.6], shine: 1 }),
      part(ball(0.018, 8, 6), 0xffffff, { at: [side * 0.145 + 0.018, 1.752, 0.428], glow: 0.4 }),
    ].flat()),
    part(ball(0.05, 12, 10), ROSY, { at: [0, 1.655, 0.43] }),
    part(smile, 0x9c2f35, { at: [0, 1.55, 0.385], size: [1.1, 0.8, 0.6] }),
  ].flat();
}

/** Rows of curls from the forehead to the neck: how high, how far out, how many, and how much of the face is free. */
const ROWS = [[0.36, 0.33, 7, 0.4], [0.12, 0.43, 9, 0], [-0.16, 0.43, 6, 0.75]];

function curls() {
  const rows = ROWS.flatMap(([up, out, many, free], row) => Array.from({ length: many }, (_, curl) => {
    const angle = Math.PI / 2 + free + (curl / (many - (free ? 1 : 0))) * (Math.PI - free) * 2;
    return part(ball(0.15, 12, 10), (curl + row) % 2 ? CURLS : CURLS_LIGHT, {
      at: [Math.cos(angle) * out, 1.8 + up, -0.05 + Math.sin(angle) * out * 0.92],
    });
  }).flat());
  return [
    part(ball(0.44, 24, 18), CURLS, { at: [0, 1.79, -0.09], size: [1.02, 0.98, 0.95] }),
    // One curl never lies flat.
    part(ball(0.12, 12, 10), CURLS_LIGHT, { at: [0.05, 2.28, 0.1], size: [0.8, 1.2, 0.8] }),
    ...rows,
  ].flat();
}

/** One hand holds the bow, the other one the string. The arrow hits with a heart, so it never hurts. */
function bowAndArrow(aim) {
  const [high, near] = [1.12, 0.46];
  const [grip, hold] = [[aim * 1.02, high, near], [aim * 0.02, high, near]];
  const [low, top] = SIDES.map((side) => [aim * 0.66, high + side * 0.78, near]);
  const belly = [low, [aim * 0.92, high - 0.5, near], [aim * 1.05, high, near], [aim * 0.92, high + 0.5, near], top];
  const quarter = aim * (Math.PI / 2);
  return [
    part(string([[aim * 0.28, 1.16, 0.06], [aim * 0.62, 1.08, 0.34], grip], 0.095, LIMB), SKIN),
    part(string([[aim * -0.28, 1.16, 0.06], [aim * -0.5, 0.94, 0.3], hold], 0.095, LIMB), SKIN),
    ...[grip, hold].map((hand) => part(ball(0.12, 12, 10), SKIN, { at: hand })),
    part(string(belly, 0.042, { around: 8, along: 22 }), GOLD, { shine: 1 }),
    ...[low, top].map((tip) => part(ball(0.06, 10, 8), RED, { at: tip, shine: 0.7 })),
    ...[low, top].map((tip) => part(string([tip, hold], 0.012, { around: 4, along: 2 }), 0xffffff)),
    part(post(0.03, 0.03, 1.5, 8), 0xf0d9a8, { at: [aim * 0.72, high, near], turn: [0, 0, quarter] }),
    part(cutOut(heartShape(0.42), 0.07, 0.05), RED, { at: [aim * 1.5, high, near], turn: [0, 0, quarter], shine: 0.8 }),
    part(cutOut(heartShape(0.2), 0.03, 0.02), SASH, { at: [aim * -0.02, high, near], turn: [0, 0, -quarter] }),
  ].flat();
}

/** He looks at us. @param {{ aim?: 1 | -1 }} [wish] where his arrow goes: 1 is to the right */
export function cupid({ aim = 1 } = {}) {
  return put([...body(), ...put(wings(), { at: [0, 1.12, -0.28] }), ...face(), ...curls(), ...bowAndArrow(aim)], { turn: [0.1, 0, aim * 0.14] });
}

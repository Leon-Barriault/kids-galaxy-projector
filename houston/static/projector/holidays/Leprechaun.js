/** The leprechaun: he guards the pot of gold, and on St. Patrick's Day he flies round the planets. */
import * as THREE from 'three';

import { heartShape } from './PartyToys.js';
import { ball, cutOut, part, pill, post, put, shaped, softBox, string, turned, UP } from './ToyKit.js';

const [COAT, COAT_DARK, BREECHES] = [0x23a04c, 0x167a38, 0x135f2f];
const [BEARD, BEARD_LIGHT] = [0xe5661c, 0xf58a35];
const [SKIN, ROSY] = [0xffcda4, 0xffa48c];
const [LEATHER, CREAM, GOLD] = [0x231a18, 0xfff6e2, 0xffc93c];
const TURN = Math.PI * 2;
const SIDES = [-1, 1];

/** Stand something that is upright on the end of an arm. */
function atTheEndOf(from, to) {
  const [start, end] = [new THREE.Vector3(...from), new THREE.Vector3(...to)];
  const turn = new THREE.Quaternion().setFromUnitVectors(UP, end.clone().sub(start).normalize());
  return new THREE.Matrix4().compose(end, turn, new THREE.Vector3(1, 1, 1));
}

const buckle = (size) => [
  part(softBox(size, size * 0.86, 0.06, 0.025), GOLD, { shine: 1 }),
  part(softBox(size * 0.54, size * 0.42, 0.07, 0.015), LEATHER, { at: [0, 0, 0.008] }),
].flat();

function legs() {
  const shoe = () => shaped(ball(0.17, 18, 12), (at) => {
    at.y = Math.max(-0.08, at.y) + Math.max(0, at.z - 0.1) * 0.5;
  });
  return SIDES.flatMap((side) => [
    part(post(0.115, 0.1, 0.34, 14), CREAM, { at: [side * 0.2, 0.32, 0] }),
    ...[0.27, 0.36].map((high) => part(post(0.117, 0.113, 0.045, 14), COAT, { at: [side * 0.2, high, 0] })),
    part(ball(0.18, 14, 10), BREECHES, { at: [side * 0.2, 0.52, 0], size: [1, 1.1, 1] }),
    part(shoe(), LEATHER, { at: [side * 0.21, 0.09, 0.09], size: [0.95, 0.85, 1.5], shine: 0.6 }),
    part(softBox(0.15, 0.13, 0.05, 0.02), GOLD, { at: [side * 0.21, 0.21, 0.2], turn: [-0.7, 0, 0], shine: 1 }),
  ].flat());
}

function coat() {
  const shirt = new THREE.Shape([[-0.24, 0.2], [0, -0.26], [0.24, 0.2]].map(([x, y]) => new THREE.Vector2(x, y)));
  return [
    part(turned([[0.48, 0.52], [0.52, 0.6], [0.47, 0.85], [0.4, 1.12], [0.24, 1.32], [0, 1.36]], 26, 12), COAT),
    part(post(0.525, 0.535, 0.075, 26), COAT_DARK, { at: [0, 0.55, 0] }),
    part(cutOut(shirt, 0.03, 0.02), CREAM, { at: [0, 1.14, 0.385], turn: [-0.33, 0, 0] }),
    part(post(0.485, 0.505, 0.13, 26), LEATHER, { at: [0, 0.8, 0] }),
    put(buckle(0.26), { at: [0, 0.8, 0.49] }),
    ...[0.97, 1.09].map((high) => part(ball(0.036, 10, 8), GOLD, { at: [0, high, 0.545 - high * 0.09], shine: 1 })),
  ].flat();
}

/** One hand lifts a coin, the other rests on the belt. */
function arms() {
  const arm = (way) => [
    part(string(way, 0.12, { around: 10, along: 8 }), COAT),
    put([
      part(post(0.15, 0.145, 0.09, 16), CREAM),
      part(ball(0.12, 14, 12), SKIN, { at: [0, 0.12, 0] }),
    ], atTheEndOf(way[1], way[2])),
  ].flat();
  return [
    arm([[0.32, 1.16, 0], [0.62, 1.12, 0.06], [0.78, 1.42, 0.14]]),
    arm([[-0.32, 1.16, 0], [-0.7, 0.98, 0.04], [-0.53, 0.84, 0.24]]),
    part(post(0.2, 0.2, 0.045, 24), GOLD, { at: [0.88, 1.74, 0.2], turn: [Math.PI / 2, 0, 0], shine: 1 }),
    part(post(0.145, 0.145, 0.06, 20), 0xffdf80, { at: [0.88, 1.74, 0.2], turn: [Math.PI / 2, 0, 0], shine: 1 }),
  ].flat();
}

function face() {
  const smile = shaped(ball(0.11, 16, 12), (at) => { at.y = Math.min(0.012, at.y); });
  return [
    part(ball(0.36, 24, 18), SKIN, { at: [0, 1.66, 0.02], size: [1.02, 1, 0.98] }),
    ...SIDES.flatMap((side) => [
      part(shaped(ball(0.11, 12, 10), (at) => { at.x += Math.max(0, at.y) * side * 0.6; }), SKIN, {
        at: [side * 0.39, 1.68, 0], size: [0.55, 1.15, 0.7],
      }),
      part(ball(0.075, 12, 10), ROSY, { at: [side * 0.215, 1.625, 0.31], size: [1, 0.8, 0.5] }),
      part(ball(0.052, 12, 10), LEATHER, { at: [side * 0.13, 1.745, 0.345], size: [0.9, 1.25, 0.6], shine: 1 }),
      part(ball(0.016, 8, 6), 0xffffff, { at: [side * 0.13 + 0.016, 1.768, 0.374], glow: 0.4 }),
      part(ball(0.03, 8, 6), BEARD, { at: [side * 0.145, 1.85, 0.33], turn: [0, 0, -side * 0.3], size: [2.5, 1, 1] }),
      part(pill(0.062, 0.12, 8), BEARD_LIGHT, { at: [side * 0.115, 1.55, 0.42], turn: [0, 0, side * (Math.PI / 2 - 0.35)] }),
    ].flat()),
    part(ball(0.085, 14, 12), ROSY, { at: [0, 1.645, 0.405] }),
    part(smile, 0x7a2020, { at: [0, 1.485, 0.4], size: [1.1, 0.85, 0.6] }),
  ].flat();
}

/** Hair and beard go all the way round, so he is a leprechaun from behind too. */
function beard() {
  const chin = shaped(ball(0.36, 24, 16), (at) => {
    if (at.y < 0) at.x *= 1 + at.y * 0.9;
    at.y *= at.y < 0 ? 1.3 : 0.75;
  });
  return [
    part(ball(0.385, 24, 18), BEARD, { at: [0, 1.66, -0.07], size: [1.03, 1, 0.92] }),
    part(chin, BEARD, { at: [0, 1.46, 0.1], size: [1.06, 1, 0.95] }),
  ].flat();
}

/** The leaf of a clover. Four hearts bring luck. */
function cloverLeaf(leaves, green, greener) {
  const parts = [];
  for (let leaf = 0; leaf < leaves; leaf += 1) {
    const heart = cutOut(heartShape(0.62), 0.02, 0.035, { smooth: 4 });
    heart.translate(0, 0.33, 0);
    parts.push(part(heart, leaf % 2 ? green : greener, { turn: [0, 0, (leaf / leaves) * TURN], shine: 0.25 }));
  }
  return parts;
}

function hat() {
  return put([
    part(post(0.56, 0.56, 0.06, 30), COAT_DARK),
    part(post(0.4, 0.35, 0.6, 26), COAT, { at: [0, 0.32, 0] }),
    part(post(0.372, 0.365, 0.16, 26), LEATHER, { at: [0, 0.11, 0] }),
    put(buckle(0.25), { at: [0, 0.12, 0.365] }),
    put(cloverLeaf(3, 0x8af09a, 0x6fe084), { at: [0.27, 0.27, 0.3], turn: [-0.1, 0.7, 0.2], size: 0.24 }),
  ], { at: [0, 1.93, -0.02], turn: [-0.06, 0, -0.09] });
}

/** He stands on the ground and looks at us. */
export function leprechaun() {
  return [...legs(), ...coat(), ...arms(), ...beard(), ...face(), ...hat()];
}

/** He flies on a leaf that brings luck. */
export function flyingLeprechaun() {
  const way = [[0, 0, 0], [0, 0.42, -0.1], [0.1, 0.84, -0.34]];
  const leaf = [
    put(cloverLeaf(4, 0x5cd873, 0x49c463), { turn: [0, 0, TURN / 8] }),
    part(string(way, 0.05, { around: 6, along: 6 }), 0x3aa654),
    part(ball(0.056, 8, 6), 0x3aa654, { at: way[2] }),
  ];
  return [...leprechaun(), ...put(leaf, { at: [0, -0.02, 0.06], turn: [-Math.PI / 2, 0, 0], size: 1.35 })];
}

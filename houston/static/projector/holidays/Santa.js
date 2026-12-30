/** Santa with his sack: at Christmas he flies round the planets. */
import * as THREE from 'three';

import { ball, cone, onTheWay, part, pill, post, put, ring, shaped, softBox, string, turned } from './ToyKit.js';
import { candyCane, gift } from './WinterToys.js';

const [RED, RED_DARK, FUR, FUR_SHADE] = [0xd8202c, 0xa8141f, 0xffffff, 0xe9eef7];
const [SKIN, ROSY, BOOT, GOLD, MITTEN, SACK] = [0xf6bd95, 0xf5806f, 0x23202e, 0xffcf45, 0x2f8a50, 0xb0793f];
const SIDES = [-1, 1];
const LIMB = Object.freeze({ around: 12, along: 9 });

/** Soft white fur: a ring of tufts. */
const furRing = (radius, tuft, many, where) => put(Array.from({ length: many }, (_, step) => {
  const angle = (step / many) * Math.PI * 2;
  return part(ball(tuft, 10, 8), step % 2 ? FUR : FUR_SHADE, { at: [Math.cos(angle) * radius, 0, Math.sin(angle) * radius] });
}), where);

/** He floats, with one boot up behind him. */
function legs() {
  return SIDES.flatMap((side) => {
    const [knee, foot] = side < 0
      ? [[-0.26, 0.1, 0.14], [-0.3, -0.24, 0.02]]
      : [[0.28, 0.14, 0.12], [0.32, 0, -0.26]];
    return [
      part(string([[side * 0.24, 0.5, 0], knee, foot], 0.175, LIMB), RED),
      put([
        furRing(0.155, 0.062, 11, { at: [0, 0.02, 0] }),
        part(post(0.165, 0.155, 0.24, 18), BOOT, { at: [0, 0.14, 0], shine: 0.55 }),
        part(ball(0.19, 18, 14), BOOT, { at: [0, 0.3, 0.09], size: [0.92, 0.72, 1.45], shine: 0.55 }),
      ].flat(), onTheWay(knee, foot)),
    ].flat();
  });
}

function coat() {
  return [
    part(turned([[0.58, 0.42], [0.66, 0.58], [0.69, 0.84], [0.6, 1.12], [0.44, 1.38], [0.24, 1.54], [0, 1.58]], 36, 18), RED),
    part(ball(0.56, 26, 10), RED_DARK, { at: [0, 0.46, 0], size: [1, 0.2, 1] }),
    furRing(0.6, 0.1, 24, { at: [0, 0.42, 0] }),
    ...[0.56, 0.67, 1.02, 1.13, 1.24, 1.35].map((high) => part(ball(0.095, 12, 10), FUR, {
      at: [0, high, high < 0.9 ? 0.655 : 0.68 - (high - 0.9) * 0.55],
    })),
    part(post(0.682, 0.7, 0.16, 36), BOOT, { at: [0, 0.85, 0], shine: 0.5 }),
    part(softBox(0.31, 0.25, 0.07, 0.03), GOLD, { at: [0, 0.85, 0.7], shine: 1 }),
    part(softBox(0.18, 0.12, 0.08, 0.02), BOOT, { at: [0, 0.85, 0.71] }),
  ].flat();
}

/** One hand waves, the other one holds the sack. */
function arms() {
  const arm = (way) => [
    part(ball(0.2, 14, 12), RED, { at: way[0] }),
    part(string(way, 0.17, LIMB), RED),
    put([
      furRing(0.14, 0.065, 11, {}),
      part(ball(0.155, 16, 12), MITTEN, { at: [0, 0.16, 0], size: [0.95, 1.1, 0.8] }),
      part(ball(0.07, 10, 8), MITTEN, { at: [way[0][0] > 0 ? -0.14 : 0.14, 0.13, 0.03] }),
    ], onTheWay(way[1], way[2])),
  ].flat();
  return [
    arm([[0.42, 1.3, 0.02], [0.82, 1.22, 0.12], [0.98, 1.6, 0.2]]),
    arm([[-0.42, 1.3, 0.02], [-0.76, 1.06, 0.2], [-0.62, 1.34, 0.36]]),
  ].flat();
}

/** Toys look out of it. */
function sack() {
  const bag = shaped(ball(0.62, 26, 20), (at) => {
    const up = at.y / 0.62;
    const slim = up > 0 ? 1 - up * 0.45 : 1;
    at.set(at.x * slim, at.y * 1.12, at.z * slim);
  });
  return put([
    part(bag, SACK),
    part(ring(0.3, 0.05, 20), GOLD, { at: [0, 0.62, 0], turn: [Math.PI / 2, 0, 0], shine: 0.5 }),
    part(shaped(post(0.42, 0.28, 0.24, 26), (at) => { at.y += Math.sin(Math.atan2(at.z, at.x) * 6) * Math.max(0, at.y) * 0.3; }), SACK, { at: [0, 0.74, 0] }),
    put(gift({ paper: 0x3a7be0, ribbon: 0xffffff, wide: 0.34, high: 0.3 }), { at: [-0.1, 0.74, 0.04], turn: [0.1, 0.4, 0.3] }),
    put(candyCane({ high: 0.62 }), { at: [0.12, 0.7, 0.02], turn: [0, 0.3, -0.25] }),
    part(ball(0.13, 14, 10), 0x7bd65a, { at: [0.02, 0.84, -0.14], shine: 0.6 }),
  ].flat(), { at: [-0.62, 1.22, -0.42], turn: [-0.1, 0, 0.42] });
}

function face() {
  const smile = shaped(ball(0.12, 16, 12), (at) => { at.y = Math.min(0.015, at.y); });
  return [
    part(ball(0.4, 28, 22), SKIN, { at: [0, 1.9, 0.04] }),
    ...SIDES.flatMap((side) => [
      part(ball(0.1, 12, 10), ROSY, { at: [side * 0.24, 1.85, 0.34], size: [1, 0.8, 0.55] }),
      part(ball(0.054, 14, 12), BOOT, { at: [side * 0.145, 1.99, 0.4], size: [0.9, 1.25, 0.6], shine: 1 }),
      part(ball(0.017, 8, 6), FUR, { at: [side * 0.145 + 0.018, 2.015, 0.432], glow: 0.4 }),
      part(pill(0.038, 0.1, 8), FUR, { at: [side * 0.15, 2.09, 0.385], turn: [0, 0, side * (Math.PI / 2 - 0.3)] }),
      // The moustache.
      part(ball(0.12, 14, 10), FUR, { at: [side * 0.13, 1.79, 0.455], turn: [0, 0, side * -0.3], size: [1.45, 0.6, 0.75] }),
      part(ball(0.05, 10, 8), FUR, { at: [side * 0.29, 1.765, 0.41] }),
    ].flat()),
    part(ball(0.082, 14, 12), ROSY, { at: [0, 1.875, 0.46] }),
    part(smile, 0x8c2030, { at: [0, 1.725, 0.49], size: [1.05, 0.95, 0.5] }),
  ].flat();
}

/** Curls from ear to ear, and down to the belt. */
function beard() {
  // How many, how high, how far out and how large.
  const curls = [[6, 1.6, 0.37, 0.145], [5, 1.47, 0.38, 0.145], [4, 1.34, 0.42, 0.135], [2, 1.21, 0.48, 0.12]];
  return [
    part(ball(0.42, 24, 18), FUR, { at: [0, 1.9, -0.06], size: [1.03, 1, 0.92] }),
    part(shaped(ball(0.4, 24, 18), (at) => { at.y *= at.y < 0 ? 1.4 : 0.3; }), FUR, { at: [0, 1.6, 0.1], size: [1, 1, 0.85] }),
    // Down the cheeks.
    ...SIDES.flatMap((side) => [1.72, 1.85].map((high) => part(ball(0.13, 12, 10), FUR_SHADE, { at: [side * 0.375, high, 0.14] })).flat()),
    ...curls.flatMap(([many, high, deep, size], row) => Array.from({ length: many }, (_, curl) => {
      const angle = many === 1 ? 0 : (curl / (many - 1) - 0.5) * (2.5 - row * 0.5);
      return part(ball(size, 12, 10), (curl + row) % 2 ? FUR : FUR_SHADE, {
        at: [Math.sin(angle) * 0.4, high, 0.06 + Math.cos(angle) * deep],
      });
    }).flat()),
  ].flat();
}

function hat() {
  const cloth = shaped(new THREE.ConeGeometry(0.4, 1, 28, 12), (at) => {
    const up = at.y + 0.5;
    at.x += up ** 2 * 0.62;
    at.y -= up ** 2.6 * 0.42;
  });
  return put([
    part(cloth, RED, { at: [0, 0.48, 0] }),
    furRing(0.37, 0.115, 18, {}),
    part(cone(0.02, 0.02, 6), RED, { at: [0.6, 0.55, 0] }),
    part(ball(0.15, 16, 12), FUR, { at: [0.64, 0.54, 0] }),
  ].flat(), { at: [0, 2.17, 0], turn: [-0.12, 0, -0.06] });
}

export function flyingSanta() {
  return put([legs(), coat(), sack(), arms(), beard(), face(), hat()].flat(), { turn: [0.08, 0, -0.06] });
}

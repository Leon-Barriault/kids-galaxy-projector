/** A little witch on her broom, with her cat. On Halloween she flies round the planets. */
import * as THREE from 'three';

import { ball, colour, cone, onTheWay, part, post, put, ring, shaped, softBox, string, turned } from './ToyKit.js';

const [HAT, DRESS, DRESS_DARK, CAPE] = [0x7a4bd6, 0x8a5be6, 0x5a34a8, 0xff8a2b];
const [SKIN, ROSY, HAIR, HAIR_LIGHT] = [0xe9a877, 0xf0806a, 0xe8541c, 0xff7d33];
const [WOOD, STRAW, STRAW_DARK, CAT, GOLD, DARK] = [0xa86a3a, 0xf0c25e, 0xb9812f, 0x57497d, 0xffcf45, 0x2a2140];
const [GREEN, WHITE] = [0x7be04a, 0xffffff];
const SIDES = [-1, 1];
const LIMB = Object.freeze({ around: 10, along: 8 });
const STRAWS = 44;

/** It flies to the right: straw behind, a lantern in front. */
function broom() {
  const [pale, dark] = [colour(STRAW), colour(STRAW_DARK)];
  const straw = turned([[0.09, 0], [0.2, 0.16], [0.36, 0.5], [0.4, 0.86], [0.32, 1.16], [0, 1.2]], STRAWS, 12);
  return [
    part(string([[-1.02, -0.03, 0], [-0.3, -0.06, 0], [0.6, 0, 0], [1.5, 0.2, 0]], 0.062, { around: 9, along: 14 }), WOOD),
    part(ball(0.075, 10, 8), WOOD, { at: [1.5, 0.2, 0] }),
    part(straw, STRAW, {
      at: [-0.92, -0.03, 0], turn: [0, 0, Math.PI / 2],
      // Dark and light straw, side by side.
      paint: (at, _facing, round) => (Math.round(round * STRAWS) % 2 && at.y > 0.2 ? dark : pale),
    }),
    ...[-1.0, -1.12].map((x) => part(ring(x < -1.05 ? 0.2 : 0.14, 0.035, 20), 0xd8343f, { at: [x, -0.03, 0], turn: [0, Math.PI / 2, 0] })),
    // The lantern shows the way.
    part(string([[1.36, 0.16, 0], [1.36, 0.02, 0]], 0.014, { around: 5, along: 2 }), DARK),
    part(ball(0.135, 16, 12), 0xffb52e, { at: [1.36, -0.12, 0], glow: 1.1 }),
    ...[0, -0.24].map((high) => part(post(0.1, 0.1, 0.045, 14), DARK, { at: [1.36, high, 0] })),
    ...[0, 1, 2, 3].map((side) => part(post(0.012, 0.012, 0.24, 5), DARK, {
      at: [1.36 + Math.cos(side * (Math.PI / 2) + 0.7) * 0.132, -0.12, Math.sin(side * (Math.PI / 2) + 0.7) * 0.132],
    })),
  ].flat();
}

/** She sits sideways, so her striped stockings hang down before the broom. */
function legs() {
  const [light, stripe] = [colour(0xfff2dc), colour(CAPE)];
  return SIDES.flatMap((side) => {
    const [x, back] = [0.05 + side * 0.17, side * 0.1];
    const foot = [x + back, -0.86, 0.44 - back * 0.6];
    return [
      part(string([[x, 0.02, 0.2], [x + 0.02, -0.12, 0.5], [x + back * 0.6, -0.5, 0.52], foot], 0.088, { around: 12, along: 44 }), WHITE, {
        paint: (_at, _facing, along) => (Math.floor(along * 11) % 2 ? stripe : light),
      }),
      part(shaped(ball(0.13, 16, 12), (at) => {
        const tip = Math.max(0, at.z);
        at.y = Math.max(-0.07, at.y) + tip * tip * 5;
        at.z *= 1.7;
        at.x *= 1 - tip * 1.4;
      }), DRESS_DARK, { at: [foot[0], foot[1] - 0.05, foot[2] + 0.06], shine: 0.7 }),
      part(post(0.105, 0.1, 0.1, 14), DRESS_DARK, { at: [foot[0], foot[1] + 0.03, foot[2]], shine: 0.6 }),
      part(softBox(0.09, 0.075, 0.03, 0.012), GOLD, { at: [foot[0], foot[1] + 0.03, foot[2] + 0.105], shine: 1 }),
    ].flat();
  });
}

function dress() {
  return [
    part(shaped(turned([[0.5, -0.12], [0.52, -0.06], [0.42, 0.22], [0.26, 0.5], [0.3, 0.76], [0.2, 0.96], [0, 1.02]], 30, 16), (at) => {
      // The wind lifts the hem.
      const hem = Math.max(0, 0.3 - at.y);
      at.x -= hem * 0.35;
      at.y += Math.sin(Math.atan2(at.z, at.x) * 6) * hem * 0.12;
    }), DRESS, { at: [0.05, 0, 0.04] }),
    part(ring(0.265, 0.045, 24), DARK, { at: [0.05, 0.5, 0.04], turn: [Math.PI / 2, 0, 0] }),
    part(softBox(0.13, 0.12, 0.04, 0.018), GOLD, { at: [0.05, 0.5, 0.345], shine: 1 }),
    ...[0.66, 0.78].map((high) => part(ball(0.03, 8, 6), GOLD, { at: [0.05, high, 0.355 - (high - 0.66) * 0.25], shine: 1 })),
  ].flat();
}

/** It flies behind her in the wind. */
function cape() {
  const [near, far] = [colour(CAPE), colour(0xc4541a)];
  return part(shaped(ball(1, 30, 18), (at) => {
    const away = (1 - at.x) / 2;
    const wave = Math.sin(away * 6.4 + at.y * 1.2);
    at.set(at.x * 0.62, at.y * (0.1 + away * 0.46) - away * 0.2 + wave * 0.05, at.z * 0.045 + wave * 0.11 * away);
  }), CAPE, { at: [-0.5, 0.86, -0.2], turn: [0, 0.35, 0.06], paint: (at) => near.clone().lerp(far, Math.min(1, Math.max(0, 0.45 - at.z * 4))) });
}

/** One hand holds the broom, the other one waves. */
function arms() {
  const arm = (way) => [
    part(string(way, 0.09, LIMB), DRESS),
    put([part(post(0.13, 0.1, 0.08, 16), DRESS_DARK), part(ball(0.095, 14, 10), SKIN, { at: [0, 0.09, 0] })], onTheWay(way[1], way[2])),
  ].flat();
  return [
    arm([[0.25, 0.86, 0.06], [0.52, 0.56, 0.2], [0.72, 0.18, 0.1]]),
    arm([[-0.18, 0.88, 0.08], [-0.5, 0.92, 0.26], [-0.66, 1.26, 0.36]]),
  ].flat();
}

function face() {
  const smile = shaped(ball(0.13, 16, 12), (at) => { at.y = Math.min(0.015, at.y); });
  return [
    part(ball(0.37, 26, 20), SKIN, { at: [0.05, 1.3, 0.06], size: [1.04, 0.97, 0.98] }),
    ...SIDES.flatMap((side) => [
      part(ball(0.085, 12, 10), ROSY, { at: [0.05 + side * 0.235, 1.21, 0.345], size: [1, 0.75, 0.5] }),
      part(ball(0.062, 14, 12), DARK, { at: [0.05 + side * 0.14, 1.355, 0.395], size: [0.9, 1.3, 0.6], shine: 1 }),
      part(ball(0.02, 8, 6), WHITE, { at: [0.05 + side * 0.14 + 0.02, 1.385, 0.432], glow: 0.4 }),
      part(ball(0.032, 8, 6), HAIR, { at: [0.05 + side * 0.15, 1.475, 0.385], turn: [0, 0, side * 0.25], size: [2.3, 0.8, 1] }),
    ].flat()),
    part(ball(0.055, 12, 10), ROSY, { at: [0.05, 1.29, 0.435], size: [0.95, 0.9, 1.25] }),
    part(smile, 0x8c2838, { at: [0.05, 1.18, 0.395], size: [1.15, 0.8, 0.55] }),
    part(softBox(0.055, 0.045, 0.02, 0.008), WHITE, { at: [0.08, 1.168, 0.462] }),
  ].flat();
}

/** Two thick braids that fly in the wind. */
function hair() {
  const braid = (way) => {
    const line = new THREE.CatmullRomCurve3(way.map((point) => new THREE.Vector3(...point)));
    return Array.from({ length: 7 }, (_, knot) => {
      const at = line.getPoint(knot / 6);
      return part(ball(0.13 - knot * 0.009, 12, 10), knot % 2 ? HAIR : HAIR_LIGHT, { at: at.toArray(), size: [1, 0.86, 1] });
    }).flat();
  };
  const [one, other] = [[[-0.28, 1.2, 0.16], [-0.6, 1.02, 0.24], [-0.98, 1.06, 0.2]], [[0.3, 1.16, -0.08], [-0.1, 0.98, -0.32], [-0.7, 1.24, -0.4]]];
  return [
    part(ball(0.4, 24, 18), HAIR, { at: [0.03, 1.33, -0.05], size: [1.04, 1, 0.94] }),
    part(ball(0.2, 14, 10), HAIR_LIGHT, { at: [-0.09, 1.56, 0.29], size: [1.25, 0.6, 0.62], turn: [0, 0, 0.35] }),
    part(ball(0.17, 14, 10), HAIR, { at: [0.22, 1.56, 0.27], size: [1.15, 0.6, 0.62], turn: [0, 0, -0.4] }),
    ...[one, other].flatMap((way) => [
      braid(way),
      part(ball(0.07, 10, 8), GREEN, { at: way[2], size: [1.3, 1, 1] }),
      part(cone(0.1, 0.2, 10), HAIR_LIGHT, { at: [way[2][0] - 0.12, way[2][1] + 0.02, way[2][2]], turn: [0, 0, -Math.PI / 2] }),
    ].flat()),
  ].flat();
}

function hat() {
  const brim = shaped(post(0.66, 0.66, 0.05, 34), (at) => { at.y += (at.x * at.x - at.z * at.z * 0.5) * 0.22; });
  const crown = shaped(new THREE.ConeGeometry(0.4, 1.02, 26, 12), (at) => {
    const up = at.y / 1.02 + 0.5;
    at.x -= up ** 2.4 * 0.5;
    at.y -= up ** 3 * 0.26;
  });
  return put([
    part(brim, HAT),
    part(crown, HAT, { at: [0, 0.5, 0] }),
    part(post(0.355, 0.405, 0.15, 26), CAPE, { at: [-0.01, 0.1, 0] }),
    part(softBox(0.2, 0.19, 0.05, 0.02), GOLD, { at: [0, 0.1, 0.395], turn: [-0.32, 0, 0], shine: 1 }),
    part(softBox(0.1, 0.09, 0.06, 0.012), CAPE, { at: [0, 0.1, 0.402], turn: [-0.32, 0, 0] }),
    part(ball(0.06, 10, 8), GOLD, { at: [-0.5, 0.75, 0], shine: 1 }),
  ], { at: [0.05, 1.6, 0], turn: [-0.14, 0, 0.1] });
}

/** Her cat keeps an eye on the way behind. */
function cat() {
  const ear = (side) => part(cone(0.075, 0.15, 8), CAT, { at: [side * 0.105, 0.54, 0], turn: [0, 0, side * -0.25], size: [1, 1, 0.6] });
  return put([
    part(shaped(ball(0.2, 16, 12), (at) => { at.y *= 1.25; }), CAT, { at: [0, 0.18, 0] }),
    part(ball(0.17, 18, 14), CAT, { at: [0, 0.44, 0.05], size: [1.1, 0.95, 0.95] }),
    ear(-1), ear(1),
    ...SIDES.flatMap((side) => [
      part(ball(0.042, 10, 8), 0xc8ff4a, { at: [side * 0.075, 0.46, 0.195], glow: 0.7 }),
      part(ball(0.017, 8, 6), DARK, { at: [side * 0.075, 0.46, 0.232], size: [0.6, 1.5, 0.6] }),
      part(ball(0.055, 10, 8), WHITE, { at: [side * 0.08, 0, 0.16], size: [1, 0.7, 1.2] }),
    ].flat()),
    part(ball(0.024, 8, 6), 0xff8fa8, { at: [0, 0.405, 0.215] }),
    part(ball(0.075, 12, 8), WHITE, { at: [0, 0.22, 0.165], size: [1, 1.3, 0.5] }),
    part(string([[-0.1, 0.04, -0.12], [-0.34, 0.1, -0.16], [-0.4, 0.38, -0.12], [-0.28, 0.52, -0.1]], 0.042, { around: 7, along: 12 }), CAT),
  ], { at: [-0.74, 0.08, 0.02], turn: [0, -0.25, 0] });
}

export function witch() {
  return put([broom(), legs(), dress(), cape(), arms(), hair(), face(), hat(), cat()].flat(), { at: [0.12, 0, 0], turn: [0, 0, 0.06] });
}

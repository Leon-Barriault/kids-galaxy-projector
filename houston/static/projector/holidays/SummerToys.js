/** Flags, a tent, a camp fire, a canoe, lanterns and poppies. */
import * as THREE from 'three';

import { mapleLeafShape } from './AutumnToys.js';
import { ball, colour, cone, cutOut, mix, paperCut, part, post, put, seeded, shaped, softBox, string } from './ToyKit.js';

const TURN = Math.PI * 2;

/**
 * The lily of Québec, about one high: a tall leaf in the middle, two that bend out and
 * down, a band, and three feet.
 */
function lilyShapes(size) {
  const middle = new THREE.Shape();
  middle.moveTo(0, 0.62);
  middle.bezierCurveTo(0.1, 0.44, 0.2, 0.26, 0.12, 0.02);
  middle.lineTo(0.07, -0.14);
  middle.lineTo(-0.07, -0.14);
  middle.lineTo(-0.12, 0.02);
  middle.bezierCurveTo(-0.2, 0.26, -0.1, 0.44, 0, 0.62);
  const side = new THREE.Shape();
  side.moveTo(0.09, -0.14);
  side.bezierCurveTo(0.13, 0.1, 0.2, 0.34, 0.38, 0.35);
  side.bezierCurveTo(0.55, 0.35, 0.6, 0.12, 0.47, 0.04);
  side.bezierCurveTo(0.41, 0.0, 0.34, 0.05, 0.37, 0.13);
  side.bezierCurveTo(0.28, 0.13, 0.25, 0.0, 0.22, -0.14);
  side.closePath();
  const foot = new THREE.Shape();
  foot.moveTo(0.06, -0.24);
  foot.bezierCurveTo(0.09, -0.36, 0.2, -0.44, 0.3, -0.36);
  foot.bezierCurveTo(0.26, -0.32, 0.22, -0.28, 0.2, -0.24);
  foot.closePath();
  const root = new THREE.Shape();
  root.moveTo(-0.07, -0.24);
  root.lineTo(0.07, -0.24);
  root.bezierCurveTo(0.08, -0.38, 0.05, -0.46, 0, -0.54);
  root.bezierCurveTo(-0.05, -0.46, -0.08, -0.38, -0.07, -0.24);
  const band = new THREE.Shape([[-0.26, -0.24], [0.26, -0.24], [0.26, -0.14], [-0.26, -0.14]].map(([x, y]) => new THREE.Vector2(x, y)));
  const drawn = [middle, side, foot, root, band].map((shape) => shape.getPoints(9));
  const mirrored = [drawn[1], drawn[2]].map((points) => points.map(({ x, y }) => new THREE.Vector2(-x, y)).reverse());
  return [...drawn, ...mirrored].map((points) => new THREE.Shape(points.map((point) => point.clone().multiplyScalar(size))));
}

/** One line round the lily, for the sparks of the fireworks. */
export function lilyOutline() {
  const [middle, side, foot, root, , left, leftFoot] = lilyShapes(1);
  const line = [side, middle, left, leftFoot, root, foot].flatMap((shape) => shape.getPoints(6));
  return new THREE.Shape(line);
}

/** The lily as a thing of its own, on a lantern or in a tree. */
export function lilyParts(size = 1, tint = 0xffffff, look = {}) {
  return lilyShapes(size).flatMap((shape) => part(cutOut(shape, 0.05 * size, 0.022 * size), tint, look));
}

/** A cloth on a pole that the wind moves. */
function flag(cloth, high) {
  return [
    ...part(post(0.035, 0.045, high, 12), 0xd9dde6, { at: [0, high / 2, 0], shine: 0.6 }),
    ...part(ball(0.08, 14, 10), 0xffcf4a, { at: [0, high + 0.04, 0], shine: 0.9 }),
    ...put(cloth, { at: [0.04, high - 0.62, 0] }),
  ];
}

/** Soft folds: the further from the pole, the deeper. */
const fold = (at) => {
  at.z += Math.sin(at.x * 3.1) * 0.1 * Math.min(1, at.x * 1.4);
  at.y -= at.x * 0.05;
};

function sheet(wide, high, left, bottom, lift) {
  const cloth = new THREE.PlaneGeometry(wide, high, 26, 6);
  cloth.translate(left + wide / 2, bottom + high / 2, lift);
  return cloth;
}

const both = (build, tint, look = {}) => [1, -1].flatMap((face) => {
  const cloth = build(face);
  if (face < 0) cloth.setIndex([...cloth.index.array].reverse());
  return part(shaped(cloth, fold), tint, { sway: (at) => at.x * 0.03, ...look });
});

function onCloth(shapes, at, lift) {
  const flat = new THREE.ShapeGeometry(shapes, 8);
  flat.translate(at[0], at[1], lift);
  return flat;
}

/** Red, white and red, with the leaf in the middle. */
export function canadaFlag({ high = 3.2 } = {}) {
  const [wide, tall, red] = [2.0, 1.0, 0xe0202c];
  const leaf = mapleLeafShape(0.62);
  return flag([
    both((face) => sheet(wide * 0.5, tall, wide * 0.25, -tall / 2, 0.004 * face), 0xffffff),
    both((face) => sheet(wide * 0.25, tall, 0, -tall / 2, 0.004 * face), red),
    both((face) => sheet(wide * 0.25, tall, wide * 0.75, -tall / 2, 0.004 * face), red),
    both((face) => onCloth(leaf, [wide / 2, 0.02], 0.03 * face), red),
  ], high);
}

/** Blue with a white cross and four lilies. */
export function quebecFlag({ high = 3.2 } = {}) {
  const [wide, tall, blue] = [1.8, 1.2, 0x1f4fb8];
  const lily = lilyShapes(0.38);
  const lilies = [[0.4, 0.33], [1.4, 0.33], [0.4, -0.33], [1.4, -0.33]].map((at) => both((face) => onCloth(lily, at, 0.02 * face), 0xffffff));
  return flag([
    both((face) => sheet(wide, tall, 0, -tall / 2, 0.004 * face), blue),
    both((face) => sheet(0.22, tall, wide / 2 - 0.11, -tall / 2, 0.016 * face), 0xffffff),
    both((face) => sheet(wide, 0.22, 0, -0.11, 0.016 * face), 0xffffff),
    ...lilies,
  ], high);
}

/** @param {{ cloth?: number, trim?: number }} [wish] */
export function tent({ cloth = 0xe23c3c, trim = 0xffffff } = {}) {
  const [wide, high, deep] = [1.9, 1.45, 2.2];
  const wall = new THREE.Shape([[-wide / 2, 0], [0, high], [wide / 2, 0]].map(([x, y]) => new THREE.Vector2(x, y)));
  const door = new THREE.Shape([[-0.34, 0], [0, high * 0.72], [0.34, 0]].map(([x, y]) => new THREE.Vector2(x, y)));
  const [main, light] = [colour(cloth), colour(trim)];
  return [
    ...part(cutOut(wall, deep, 0.03), cloth, { paint: (at) => (Math.abs(((at.z + 9) % 0.9) - 0.45) < 0.09 ? light : main) }),
    ...part(cutOut(door, 0.02, 0.005), 0x5a2b00, { at: [0, 0, deep / 2 + 0.03], glow: 0.55, lamp: 0xffa52a, beat: 0.3 }),
    ...[-1, 1].flatMap((side) => part(softBox(0.12, high * 0.76, 0.06, 0.02), trim, {
      at: [side * 0.18, high * 0.35, deep / 2 + 0.06], turn: [0, 0, side * 0.44],
    })),
    ...part(post(0.03, 0.03, 0.3, 8), 0x7a5238, { at: [0, high + 0.12, deep / 2 - 0.02] }),
  ];
}

/** Logs, stones and a flame that moves in the wind. @param {{ size?: number }} [wish] */
export function campFire({ size = 1 } = {}) {
  const parts = [];
  for (let stone = 0; stone < 9; stone += 1) {
    const angle = (stone / 9) * TURN;
    parts.push(part(ball(0.14, 10, 8), stone % 2 ? 0x8b8d98 : 0x73757f, {
      at: [Math.cos(angle) * 0.62, 0.06, Math.sin(angle) * 0.62], size: [1.1, 0.75, 1],
    }));
  }
  for (let log = 0; log < 6; log += 1) {
    const angle = (log / 6) * TURN;
    parts.push(put(part(post(0.075, 0.09, 0.95, 10), 0x6b4329, { at: [0, 0.34, 0.2], turn: [-0.62, 0, 0] }), { turn: [0, angle, 0] }));
  }
  [[0.42, 1.5, 0xff5a1f, 0.7], [0.32, 1.22, 0xff8f1f, 0.75], [0.2, 0.86, 0xffd23f, 0.85]].forEach(([wide, tall, tint, glow], layer) => {
    const flame = shaped(ball(1, 22, 24), (at) => {
      const up = (at.y + 1) / 2;
      const slim = Math.sin(Math.min(1, up * 1.02) * Math.PI) ** 0.8 * (1.15 - up * 0.75);
      const angle = Math.atan2(at.z, at.x);
      at.set(Math.cos(angle) * wide * slim + Math.sin(up * 5) * 0.06, up * tall, Math.sin(angle) * wide * slim);
    });
    parts.push(part(flame, 0x3a0d00, { at: [0, 0.12, layer * 0.14], glow, lamp: tint, beat: 0.15 + layer * 0.3, sway: (at) => at.y * 0.09 }));
  });
  return put(parts, { size });
}

/** @param {{ paint?: number, trim?: number }} [wish] */
export function canoe({ paint = 0xd8343f, trim = 0xf0d9a8 } = {}) {
  const hull = shaped(new THREE.SphereGeometry(1, 44, 20, 0, TURN, Math.PI / 2, Math.PI / 2), (at) => {
    const along = at.x;
    const narrow = Math.max(0.001, 1 - Math.abs(along) ** 2.6);
    at.set(along * 1.45, at.y * 0.46 * (0.55 + 0.45 * narrow) + 0.3 * Math.abs(along) ** 4, at.z * 0.42 * narrow);
  });
  hull.setIndex([...hull.index.array, ...[...hull.index.array].reverse()]);
  const rim = [];
  for (let step = -10; step <= 10; step += 1) rim.push([(step / 10) * 1.45, 0.3 * Math.abs(step / 10) ** 4, 0]);
  const edge = (side) => string(rim.map(([x, y]) => [x, y + 0.01, side * 0.42 * Math.max(0, 1 - Math.abs(x / 1.45) ** 2.6)]), 0.035);
  return put([
    part(hull, paint, { shine: 0.55 }),
    part(edge(1), trim),
    part(edge(-1), trim),
    ...[-0.55, 0.55].map((x) => part(softBox(0.18, 0.05, 0.72, 0.02), trim, { at: [x, -0.06, 0] })),
    put([part(post(0.022, 0.022, 1.3, 8), 0xc99a5b), part(softBox(0.18, 0.42, 0.04, 0.02), 0xc99a5b, { at: [0, -0.78, 0] })], {
      at: [0.15, 0.2, 0.12], turn: [0.5, 0, 1.25],
    }),
  ], { at: [0, 0.47, 0] });
}

/** A paper lantern on a stick. @param {{ paper?: number, high?: number, mark?: string }} [wish] */
export function lantern({ paper = 0x2f6fe0, high = 1.7, mark = '' } = {}) {
  const parts = [
    part(string([[0, 0, 0], [0.02, high * 0.6, 0], [0.1, high * 0.94, 0], [0.34, high, 0]], 0.028), 0x7a5238),
    part(post(0.008, 0.008, 0.14, 6), 0xffffff, { at: [0.34, high - 0.07, 0] }),
    part(shaped(ball(0.3, 28, 22), (at) => { at.multiplyScalar(1 + 0.03 * Math.cos(at.y * 62)); }), paper, {
      at: [0.34, high - 0.42, 0], glow: 0.55, beat: 0.6,
    }),
    ...[-0.29, 0.29].map((up) => part(post(0.13, 0.13, 0.05, 16), 0xffcf4a, { at: [0.34, high - 0.42 + up, 0] })),
  ];
  if (mark === 'lily') parts.push(put(lilyParts(0.36, 0xffffff, { glow: 0.5 }), { at: [0.34, high - 0.42, 0.3], size: [1, 1, 0.5] }));
  return parts.flat();
}

/** Four large petals round a dark heart. @param {{ high?: number, seed?: number, tint?: number }} [wish] */
export function poppy({ high = 1, seed = 1, tint = 0xd8202c } = {}) {
  const random = seeded(seed);
  const [deep, bright, dark] = [colour(tint).multiplyScalar(0.5), colour(tint), colour(0x1d1218)];
  const move = high * 0.045;
  const bloom = [];
  for (let petal = 0; petal < 4; petal += 1) {
    const shell = shaped(new THREE.SphereGeometry(0.3, 9, 6, -0.98, 1.96, 0.35, 1.25), (at) => {
      const edge = Math.atan2(at.x, at.z);
      at.multiplyScalar(1 + 0.05 * Math.sin(edge * 9));
      at.y = -at.y * 0.95 + 0.1;
    });
    shell.setIndex([...shell.index.array, ...[...shell.index.array].reverse()]);
    bloom.push(put(part(shell, tint, {
      sway: move,
      paint: (at) => mix(dark, mix(deep, bright, (Math.hypot(at.x, at.z) - 0.1) * 5).clone(), (Math.hypot(at.x, at.z) - 0.05) * 14),
    }), { turn: [0, (petal * Math.PI) / 2 + (petal % 2) * 0.2, 0], size: petal % 2 ? 1 : 1.12 }));
  }
  bloom.push(part(ball(0.085, 10, 8), 0x2a3320, { at: [0, -0.13, 0], sway: move }));
  for (let thread = 0; thread < 8; thread += 1) {
    const angle = (thread / 8) * TURN;
    bloom.push(part(cone(0.026, 0.05, 4), 0x17131c, { at: [Math.cos(angle) * 0.13, -0.08, Math.sin(angle) * 0.13], sway: move }));
  }
  const bend = (random() - 0.5) * 0.3;
  return [
    ...part(string([[0, 0, 0], [bend * 0.4, high * 0.5, 0.02], [bend, high, 0.06]], 0.022, { around: 5, along: 7 }), 0x4f7d3e, {
      sway: (at) => (at.y / high) ** 2 * move,
    }),
    ...put(bloom, { at: [bend, high + 0.14, 0.1], turn: [0.62 + random() * 0.3, random() * TURN, (random() - 0.5) * 0.5] }),
    ...[-1, 1].flatMap((side) => part(ball(0.09, 8, 8), 0x55843f, {
      at: [side * 0.13, high * 0.2, 0], turn: [0, 0, -side * 0.7], size: [0.4, 2.4, 0.8],
    })),
  ];
}

/** Small flags on a line between two posts, for a feast. @param {{ wide?: number, high?: number, tints?: number[] }} [wish] */
export function garland({ wide = 5, high = 2.6, tints = [0xe0202c, 0xffffff] } = {}) {
  const many = 11;
  const line = Array.from({ length: many + 1 }, (_, step) => {
    const share = step / many;
    return [(share - 0.5) * wide, high - Math.sin(share * Math.PI) * 0.62, 0];
  });
  const flag = new THREE.Shape([[-0.17, 0], [0.17, 0], [0, -0.44]].map(([x, y]) => new THREE.Vector2(x, y)));
  const parts = [part(string(line, 0.02, { around: 5 }), 0xf3ead9)];
  [-1, 1].forEach((side) => parts.push(
    part(post(0.045, 0.055, high + 0.9, 10), 0xc99a5b, { at: [side * wide * 0.5, high / 2 - 0.4, 0] }),
    part(ball(0.09, 12, 10), 0xffcf4a, { at: [side * wide * 0.5, high + 0.08, 0], shine: 0.8 }),
  ));
  for (let step = 0; step < many; step += 1) {
    const [from, to] = [line[step], line[step + 1]];
    parts.push(part(paperCut(flag, 1), tints[step % tints.length], {
      at: from.map((value, axis) => (value + to[axis]) / 2),
      turn: [0, 0, Math.atan2(to[1] - from[1], to[0] - from[0])],
      sway: (at) => -at.y * 0.1,
    }));
  }
  return parts.flat();
}

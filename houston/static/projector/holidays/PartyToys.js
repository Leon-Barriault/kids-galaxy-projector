/** Balloons, a cake, hearts, and numbers made of golden foil. */
import * as THREE from 'three';

import {
  ball, colour, cone, cutOut, mix, paperCut, part, post, put, ring, seeded, shaped, softBox, string, turned,
} from './ToyKit.js';
import { starShape } from './WinterToys.js';

const TURN = Math.PI * 2;

/** A heart, about one high, that stands on its point. */
export function heartShape(size = 1) {
  const shape = new THREE.Shape();
  const at = (x, y) => [x * size, y * size];
  shape.moveTo(...at(0, -0.5));
  shape.bezierCurveTo(...at(-0.22, -0.26), ...at(-0.56, -0.04), ...at(-0.56, 0.24));
  shape.bezierCurveTo(...at(-0.56, 0.44), ...at(-0.42, 0.54), ...at(-0.28, 0.54));
  shape.bezierCurveTo(...at(-0.14, 0.54), ...at(-0.04, 0.46), ...at(0, 0.34));
  shape.bezierCurveTo(...at(0.04, 0.46), ...at(0.14, 0.54), ...at(0.28, 0.54));
  shape.bezierCurveTo(...at(0.42, 0.54), ...at(0.56, 0.44), ...at(0.56, 0.24));
  shape.bezierCurveTo(...at(0.56, -0.04), ...at(0.22, -0.26), ...at(0, -0.5));
  return shape;
}

/** A heart full of air: round everywhere. */
export function plumpHeart(size = 1) {
  return shaped(ball(0.5, 40, 30), (at) => {
    const [x, y] = [at.x * 2, at.y * 2];
    const cleft = 0.34 * Math.exp(-((x / 0.34) ** 2)) * Math.max(0, y);
    const lobes = y > 0 ? 0.16 * Math.sin(Math.min(1, Math.abs(x)) * Math.PI) * y : 0;
    const slim = y < 0 ? 1 - 0.72 * (-y) ** 1.6 : 1 + 0.08 * Math.min(1, y * 3);
    at.set(x * slim * 0.5 * size, (y * (y < 0 ? 1.12 : 0.92) + lobes - cleft) * 0.5 * size, at.z * 0.62 * size * (y < 0 ? 1 + y * 0.45 : 1));
  });
}

/** @param {{ tint?: number, heart?: boolean, star?: boolean, cord?: number, size?: number }} [wish] */
export function balloon({ tint = 0xff4f6d, heart = false, star = false, cord = 1.6, size = 1 } = {}) {
  const skin = heart
    ? plumpHeart(1.25)
    : star
      ? cutOut(starShape(0.62, 0.56), 0.12, 0.13)
      : shaped(ball(0.5, 26, 20), (at) => {
        const below = at.y < 0;
        at.y *= below ? 1.26 : 1.08;
        const slim = below ? 1 + at.y * 0.22 : 1;
        at.x *= slim;
        at.z *= slim;
      });
  const low = heart ? -0.7 : star ? -0.56 : -0.63;
  const drift = (at) => (at.y + cord) * 0.05;
  return put([
    part(skin, tint, { shine: 0.9, sway: () => cord * 0.05 }),
    part(cone(0.06, 0.09, 10), tint, { at: [0, low - 0.03, 0], sway: cord * 0.05 }),
    part(string([[0, low - 0.05, 0], [0.05, low - cord * 0.45, 0.02], [0, low - cord, 0]], 0.012), 0xffffff, { sway: drift }),
  ], { at: [0, (cord - low) * size, 0], size });
}

/** Balloons tied together. @param {{ tints?: number[], hearts?: boolean, stars?: boolean, seed?: number, size?: number }} [wish] */
export function balloons({ tints = [0xff4f6d, 0xffc93c, 0x4fb8ff, 0x7be36a, 0xb58cff], hearts = false, stars = false, seed = 1, size = 1 } = {}) {
  const random = seeded(seed);
  return tints.flatMap((tint, index) => {
    const angle = index * 2.4;
    const out = index === 0 ? 0 : 0.42 + random() * 0.14;
    const parts = balloon({ tint, heart: hearts, star: stars && index % 2 === 0, cord: 1.7 + (index === 0 ? 0.75 : random() * 0.55), size: 0.92 });
    return put(parts, { turn: [Math.sin(angle) * out * 0.42, 0, -Math.cos(angle) * out * 0.5], size });
  });
}

/** Three layers of cream and a candle for every light. @param {{ candles?: number }} [wish] */
export function cake({ candles = 5 } = {}) {
  const parts = [part(post(1.02, 1.1, 0.08, 40), 0xf3ead9, { at: [0, 0.04, 0], shine: 0.7 })];
  [[0.86, 0.5, 0xffb7cf], [0.62, 0.44, 0xfff2dc], [0.4, 0.38, 0x9fdcf5]].reduce((low, [radius, high, tint], layer) => {
    parts.push(part(post(radius, radius, high, 40), tint, { at: [0, low + high / 2, 0] }));
    const drip = shaped(new THREE.CylinderGeometry(radius * 1.04, radius * 1.05, high * 0.6, 64, 6), (at) => {
      const down = 0.5 - at.y / (high * 0.6);
      at.y -= down * high * 0.18 * Math.sin(Math.atan2(at.z, at.x) * (13 - layer * 3)) - down * 0.02;
    });
    parts.push(part(drip, layer === 1 ? 0xff7fa8 : 0xffffff, { at: [0, low + high * 0.76, 0], shine: 0.4 }));
    for (let bead = 0; bead < 20 - layer * 5; bead += 1) {
      const angle = (bead / (20 - layer * 5)) * TURN;
      parts.push(part(ball(0.06, 10, 8), layer % 2 ? 0xffd34d : 0xff5d7d, {
        at: [Math.cos(angle) * radius * 1.03, low + 0.05, Math.sin(angle) * radius * 1.03], shine: 0.6,
      }));
    }
    return low + high;
  }, 0.08);
  for (let candle = 0; candle < candles; candle += 1) {
    const angle = (candle / candles) * TURN + 0.3;
    const [x, z] = candles === 1 ? [0, 0] : [Math.cos(angle) * 0.25, Math.sin(angle) * 0.25];
    parts.push(
      part(post(0.035, 0.035, 0.36, 10), [0xffffff, 0xffd34d, 0x7be36a, 0xff8fb8][candle % 4], { at: [x, 1.6, z] }),
      part(shaped(ball(0.06, 12, 12), (at) => { at.y *= at.y > 0 ? 2.4 : 1; }), 0x3a0d00, {
        at: [x, 1.86, z], glow: 1.4, lamp: 0xffc23a, beat: 0.1 + candle * 0.17, sway: 0.012,
      }),
    );
  }
  return parts.flat();
}

/** @param {{ paper?: number, dots?: number }} [wish] */
export function partyHat({ paper = 0x4fb8ff, dots = 0xffd34d } = {}) {
  const parts = [part(cone(0.42, 1.05, 32), paper, { at: [0, 0.52, 0] }), part(ball(0.13, 14, 10), dots, { at: [0, 1.08, 0] })];
  for (let dot = 0; dot < 14; dot += 1) {
    const [angle, up] = [dot * 2.4, 0.12 + (dot / 14) * 0.72];
    const radius = 0.42 * (1 - up / 1.05) + 0.005;
    parts.push(part(ball(0.055, 10, 8), dots, { at: [Math.cos(angle) * radius, up, Math.sin(angle) * radius], size: [1, 1, 1] }));
  }
  return parts.flat();
}

/** Strokes of the ten numbers, in a field that is two wide and three high. */
const STROKES = [
  [[[1, 3], [0.1, 2.4], [0, 1.5], [0.1, 0.6], [1, 0], [1.9, 0.6], [2, 1.5], [1.9, 2.4], [1, 3], [0.7, 2.94]]],
  [[[0.35, 2.3], [1.05, 3], [1.05, 1.5], [1.05, 0]], [[0.45, 0], [1.65, 0]]],
  [[[0.05, 2.2], [0.35, 2.85], [1.1, 3], [1.85, 2.6], [1.75, 1.8], [0.95, 0.95], [0.05, 0.02], [1, 0], [1.95, 0]]],
  [[[0.1, 2.7], [0.9, 3], [1.75, 2.6], [1.6, 1.85], [0.8, 1.6]], [[0.8, 1.6], [1.75, 1.4], [1.95, 0.7], [1.3, 0.05], [0.5, 0.02], [0, 0.4]]],
  [[[1.5, 0], [1.5, 1.5], [1.5, 3], [0.7, 1.95], [0, 0.95], [1, 0.95], [2, 0.95]]],
  [[[1.8, 3], [1, 3], [0.25, 3], [0.15, 2.3], [0.1, 1.7], [0.9, 1.95], [1.75, 1.6], [1.9, 0.85], [1.3, 0.1], [0.5, 0], [0, 0.35]]],
  [[[1.7, 2.8], [1, 2.95], [0.3, 2.3], [0.05, 1.2], [0.4, 0.2], [1.2, 0], [1.9, 0.6], [1.75, 1.4], [1, 1.7], [0.2, 1.3]]],
  [[[0, 3], [1, 3], [1.95, 3], [1.4, 1.8], [0.95, 0.9], [0.75, 0]]],
  [[[1, 1.65], [0.25, 2.05], [0.3, 2.75], [1, 3], [1.7, 2.75], [1.75, 2.05], [1, 1.65],
    [0.1, 1.15], [0.1, 0.35], [1, 0], [1.9, 0.35], [1.9, 1.15], [1, 1.65]]],
  [[[1.85, 1.75], [1, 1.35], [0.15, 1.75], [0.1, 2.6], [0.9, 3], [1.7, 2.7], [1.9, 1.8], [1.6, 0.7], [0.7, 0]]],
];

/** One line through all the digits of a number, for the sparks of the fireworks: about two wide. */
export function numberLine(value) {
  const digits = [...String(value)];
  const size = 2 / (digits.length * 3.05);
  const curves = digits.flatMap((digit, place) => STROKES[Number(digit)].map((points) => new THREE.CatmullRomCurve3(
    points.map(([x, y]) => new THREE.Vector3((x - 1 + (place - (digits.length - 1) / 2) * 3.05) * size, (y - 1.5) * size, 0)),
  )));
  const ends = [];
  curves.reduce((sum, curve) => { ends.push(sum + curve.getLength()); return ends[ends.length - 1]; }, 0);
  const whole = ends[ends.length - 1];
  return {
    getPointAt(share) {
      const at = share * whole;
      const index = Math.max(0, ends.findIndex((end) => at <= end));
      const start = index ? ends[index - 1] : 0;
      return curves[index].getPointAt((at - start) / (ends[index] - start));
    },
  };
}

/** A number full of air, as people hang it up for the New Year. */
export function foilNumber(value, { tint = 0xf3b530, high = 1.6 } = {}) {
  const size = high / 3.7;
  return [...String(value)].flatMap((digit, place, digits) => {
    const strokes = STROKES[Number(digit)].flatMap((points) => {
      const line = points.map(([x, y]) => [x - 1, y, 0]);
      return [
        part(string(line, 0.37, { around: 14, along: 70 }), tint, { shine: 1 }),
        part(ball(0.37, 16, 12), tint, { at: line[0], shine: 1 }),
        part(ball(0.37, 16, 12), tint, { at: line[line.length - 1], shine: 1 }),
      ];
    });
    return put(strokes, { at: [(place - (digits.length - 1) / 2) * 3.05 * size, 0.42 * size, 0], size });
  });
}

/** A tree whose crown is a heart. @param {{ crown?: number, high?: number }} [wish] */
export function heartTree({ crown = 0xff5c8a, high = 3 } = {}) {
  const [low, top] = [colour(crown).multiplyScalar(0.6), colour(crown)];
  return [
    ...part(string([[0, 0, 0], [0.05, high * 0.24, 0], [0, high * 0.5, 0]], high * 0.035), 0x8a5a44),
    ...part(plumpHeart(high * 0.62), crown, { at: [0, high * 0.72, 0], sway: high * 0.006, paint: (at) => mix(low, top, at.y / (high * 0.5) + 0.6) }),
  ];
}

/** A box for letters, with a heart and its flag up. */
export function letterBox({ paint = 0xe0405e } = {}) {
  return [
    part(post(0.07, 0.08, 1.0, 12), 0x8a5a44, { at: [0, 0.5, 0] }),
    part(shaped(new THREE.CapsuleGeometry(0.34, 0.001, 8, 26), () => {}), paint, { at: [0, 1.25, 0.32], size: [1, 1, 0.01] }),
    part(new THREE.CylinderGeometry(0.34, 0.34, 0.95, 30, 1, false, -Math.PI / 2, Math.PI), paint, {
      at: [0, 1.25, 0], turn: [Math.PI / 2, 0, Math.PI], shine: 0.5,
    }),
    part(softBox(0.68, 0.36, 0.95, 0.03), paint, { at: [0, 1.1, 0], shine: 0.5 }),
    part(cutOut(heartShape(0.34), 0.03, 0.02), 0xffffff, { at: [0, 1.22, 0.5] }),
    part(softBox(0.05, 0.42, 0.05, 0.015), 0xffd34d, { at: [0.38, 1.42, 0.1] }),
    part(softBox(0.05, 0.16, 0.24, 0.015), 0xffd34d, { at: [0.38, 1.58, 0.2] }),
  ].flat();
}

/** Sits and holds a heart. @param {{ fur?: number }} [wish] */
export function teddy({ fur = 0xb9804f } = {}) {
  const light = 0xe9c79f;
  const parts = [
    part(turned([[0, 0], [0.42, 0.06], [0.46, 0.36], [0.34, 0.76], [0.2, 0.9], [0, 0.92]], 28), fur),
    part(ball(0.36, 26, 20), fur, { at: [0, 1.16, 0.02], size: [1.05, 0.95, 0.95] }),
    part(ball(0.17, 18, 14), light, { at: [0, 1.08, 0.3], size: [1.1, 0.85, 0.8] }),
    part(ball(0.055, 12, 10), 0x3a2430, { at: [0, 1.14, 0.44], size: [1.25, 0.85, 0.8], shine: 0.8 }),
    part(plumpHeart(0.55), 0xf0385c, { at: [0, 0.52, 0.47], shine: 0.5 }),
  ];
  [-1, 1].forEach((side) => {
    parts.push(
      part(ball(0.13, 16, 12), fur, { at: [side * 0.27, 1.46, 0], size: [1, 1, 0.6] }),
      part(ball(0.08, 14, 10), light, { at: [side * 0.27, 1.46, 0.055], size: [1, 1, 0.5] }),
      part(ball(0.045, 12, 10), 0x2a2230, { at: [side * 0.13, 1.25, 0.33], shine: 1 }),
      part(new THREE.CapsuleGeometry(0.12, 0.26, 6, 14), fur, { at: [side * 0.36, 0.6, 0.26], turn: [-0.95, 0, side * 0.45] }),
      part(new THREE.CapsuleGeometry(0.15, 0.2, 6, 14), fur, { at: [side * 0.3, 0.13, 0.42], turn: [Math.PI / 2, 0, side * 0.25] }),
      part(ball(0.12, 14, 10), light, { at: [side * 0.33, 0.14, 0.66], size: [1, 1, 0.35] }),
    );
  });
  return parts.flat();
}

/** What hangs below a hot-air balloon. */
export function balloonBasket() {
  const parts = [
    part(ring(0.35, 0.05, 24), 0xc48b45, { at: [0, -1.55, 0], turn: [Math.PI / 2, 0, 0] }),
    part(softBox(0.62, 0.48, 0.62, 0.08), 0xb9803f, { at: [0, -2.45, 0] }),
    part(softBox(0.7, 0.1, 0.7, 0.04), 0x8a5a2f, { at: [0, -2.2, 0] }),
    part(ball(0.12, 12, 12), 0x3a0d00, { at: [0, -1.78, 0], size: [1, 1.7, 1], glow: 1.3, lamp: 0xffc23a, beat: 0.3 }),
  ];
  [[-1, -1], [-1, 1], [1, -1], [1, 1]].forEach(([x, z]) => {
    parts.push(part(string([[x * 0.29, -2.2, z * 0.29], [x * 0.27, -1.85, z * 0.27], [x * 0.24, -1.52, z * 0.24]], 0.018), 0x6b4329));
    parts.push(part(ball(0.09, 10, 8), 0xd9a45a, { at: [x * 0.36, -2.34, z * 0.36] }));
  });
  return parts.flat();
}

/** @param {{ stripes?: number[], heart?: number }} [wish] */
export function airBalloon({ stripes = [0xff5c7a, 0xffffff], heart = 0 } = {}) {
  const tints = stripes.map((tint) => colour(tint));
  const envelope = turned([[0.34, -1.55], [0.5, -1.35], [1.06, -0.6], [1.4, 0.15], [1.28, 0.9], [0.8, 1.38], [0, 1.52]], 96);
  return [
    ...part(envelope, 0xffffff, {
      glow: 0.16,
      shine: 0.3,
      paint: (at) => tints[Math.floor(((Math.atan2(at.z, at.x) / TURN + 1) % 1) * 12 + 0.001) % tints.length],
    }),
    ...(heart ? part(plumpHeart(1.2), heart, { at: [0, 0.2, 1.36], turn: [0.06, 0, 0], size: [1, 1, 0.4], shine: 0.4 }) : []),
    ...balloonBasket(),
  ];
}

/**
 * Three or four hearts on a stem.
 *
 * @param {{ leaves?: number, high?: number, green?: number, small?: boolean }} [wish] small for the many in the grass
 */
export function shamrock({ leaves = 3, high = 0.7, green = 0x2f9a4a, small = false } = {}) {
  const stem = string([[0, 0, 0], [0.03, high * 0.5, 0], [0, high, 0]], 0.028, small ? { around: 4, along: 3 } : {});
  const parts = [part(stem, 0x2a7f3e, { sway: (at) => at.y * 0.03 })];
  for (let leaf = 0; leaf < leaves; leaf += 1) {
    const heart = small ? paperCut(heartShape(0.44)) : cutOut(heartShape(0.44), 0.02, 0.02);
    heart.translate(0, 0.23, 0);
    parts.push(put(part(heart, leaf % 2 ? green : 0x3bb05a, { sway: high * 0.03 }), {
      at: [0, high, 0.02], turn: [-0.75, 0, (leaf / leaves) * TURN],
    }));
  }
  return parts.flat();
}

/** The leaf of a clover, flat: three hearts that meet in the middle. */
export function cloverShape(size = 1) {
  const heart = heartShape(0.6 * size).getPoints(5);
  return [0, 1, 2].map((leaf) => {
    const turn = (leaf / 3) * TURN;
    return new THREE.Shape(heart.map(({ x, y }) => new THREE.Vector2(x, y + 0.31 * size).rotateAround(new THREE.Vector2(), turn)));
  });
}

/** What waits at the end of the rainbow. @param {{ seed?: number, spilled?: boolean }} [wish] spilled for a pot on the ground */
export function potOfGold({ seed = 2, spilled = true } = {}) {
  const random = seeded(seed);
  const parts = [
    part(turned([[0, 0.1], [0.5, 0.14], [0.78, 0.5], [0.72, 0.92], [0.62, 1.04]], 40), 0x2a2d3a, { shine: 0.5 }),
    part(ring(0.66, 0.075, 34), 0x2a2d3a, { at: [0, 1.06, 0], turn: [Math.PI / 2, 0, 0], shine: 0.5 }),
    part(shaped(ball(0.6, 26, 16), (at) => { at.y *= 0.5; }), 0xe0a020, { at: [0, 1.04, 0], shine: 0.9 }),
    ...[0, 1, 2].map((leg) => part(cone(0.09, 0.22, 10), 0x2a2d3a, {
      at: [Math.cos(leg * 2.1) * 0.42, 0.1, Math.sin(leg * 2.1) * 0.42], turn: [Math.PI, 0, 0],
    })),
  ];
  for (let coin = 0; coin < 34; coin += 1) {
    const [angle, out] = [coin * 2.4, Math.sqrt(coin / 34) * 0.56];
    const fallen = spilled && coin > 29;
    const heap = 1.12 + Math.sqrt(Math.max(0, 0.36 - out * out)) * 0.42;
    const at = fallen
      ? [Math.cos(angle) * 1.05, 0.05, Math.sin(angle) * 0.9 + 0.3]
      : [Math.cos(angle) * out, heap, Math.sin(angle) * out];
    parts.push(part(post(0.13, 0.13, 0.035, 18), coin % 3 ? 0xffc93c : 0xffdf80, {
      at, turn: fallen ? [0.1, 0, 0.1] : [(random() - 0.5) * 1.3, 0, (random() - 0.5) * 1.3], shine: 1,
    }));
  }
  return parts.flat();
}

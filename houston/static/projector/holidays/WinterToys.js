/** Snow, firs, a log cabin, a snowman and what lies under the tree. */
import * as THREE from 'three';

import {
  ball, box, colour, cone, cutOut, facets, mix, part, pill, post, put, ring, seeded, shaped, softBox, string, turned,
} from './ToyKit.js';

const SNOW = colour(0xf3f8ff);
const SNOW_SHADE = colour(0xb9cdf0);
const NEEDLE_DARK = colour(0x0f4a32);
const NEEDLE = colour(0x1f7a4a);
const LIGHTS = [0xff4a3d, 0xffc93c, 0x3fc1ff, 0x7be36a, 0xff7ad1];

/** A star with five points. */
export function starShape(reach = 1, waist = 0.46) {
  const shape = new THREE.Shape();
  for (let corner = 0; corner < 10; corner += 1) {
    const angle = Math.PI / 2 + (corner * Math.PI) / 5;
    const radius = corner % 2 ? reach * waist : reach;
    if (corner) shape.lineTo(Math.cos(angle) * radius, Math.sin(angle) * radius);
    else shape.moveTo(Math.cos(angle) * radius, Math.sin(angle) * radius);
  }
  shape.closePath();
  return shape;
}

/** One ring of branches: they hang, end in points and carry snow. */
function branches(radius, high, points, snow) {
  const tier = shaped(new THREE.ConeGeometry(radius, high, facets(points * 4, points * 2), 5, true), (at) => {
    const down = 0.5 - at.y / high;
    const angle = Math.atan2(at.z, at.x);
    const finger = Math.cos(angle * points);
    const reach = 1 + 0.16 * finger * down * down;
    at.x *= reach;
    at.z *= reach;
    at.y -= high * (0.1 * finger + 0.06) * down ** 3;
  });
  const paint = (at) => {
    const down = 0.5 - at.y / high;
    const finger = Math.cos(Math.atan2(at.z, at.x) * points);
    const white = snow * THREE.MathUtils.smoothstep(down + finger * 0.16, 0.72, 0.98);
    return mix(mix(NEEDLE, NEEDLE_DARK, 0.75 * (1 - down)).clone(), SNOW, white);
  };
  return part(tier, 0xffffff, { paint });
}

/** @param {{ high?: number, lights?: number, lamp?: number, star?: boolean, snow?: number, seed?: number }} [wish] a lamp is a share of the height */
export function firTree({ high = 4, lights = 0, lamp = 0.024, star = false, snow = 0.95, seed = 1 } = {}) {
  const random = seeded(seed);
  const wide = high * 0.29;
  const parts = [part(post(0.035 * high, 0.05 * high, 0.24 * high), 0x6b4a33, { at: [0, 0.1 * high, 0] })];
  const tiers = 5;
  const spots = [];
  for (let tier = 0; tier < tiers; tier += 1) {
    const up = tier / tiers;
    const radius = wide * (1 - up * 0.8);
    const tall = high * 0.31 * (1 - up * 0.22);
    const middle = high * (0.2 + up * 0.73) + tall * 0.14;
    parts.push(put(branches(radius, tall, 7 - (tier > 2 ? 2 : 0), snow), { at: [0, middle, 0], turn: [0, tier * 1.3, 0] }));
    spots.push({ radius, bottom: middle - tall / 2 });
  }
  for (let light = 0; light < lights; light += 1) {
    const { radius, bottom } = spots[light % tiers];
    const angle = random() * Math.PI * 2;
    parts.push(part(ball(lamp * high, 10, 8), LIGHTS[light % LIGHTS.length], {
      lamp: LIGHTS[light % LIGHTS.length],
      at: [Math.cos(angle) * radius * 1.03, bottom + 0.03 * high, Math.sin(angle) * radius * 1.03],
      glow: 0.75,
      shine: 0.8,
      beat: 0.05 + random() * 0.95,
    }));
  }
  if (star) {
    parts.push(part(cutOut(starShape(0.085 * high, 0.45), 0.02 * high, 0.012 * high), 0xffd34d, { at: [0, high * 0.99, 0], glow: 0.8, shine: 0.6 }));
  }
  return parts.flat();
}

function pane(wide, high, at) {
  return [
    part(box(wide, high, 0.05), 0x6b2a00, { at, glow: 0.8, lamp: 0xffb01f }),
    part(softBox(wide + 0.14, 0.09, 0.1, 0.03), 0xf1e4d0, { at: [at[0], at[1] + high / 2, at[2] + 0.02] }),
    part(softBox(wide + 0.2, 0.1, 0.16, 0.03), 0xf3f8ff, { at: [at[0], at[1] - high / 2, at[2] + 0.05] }),
    part(box(0.05, high, 0.07), 0xf1e4d0, { at: [at[0], at[1], at[2] + 0.02] }),
    part(box(wide, 0.05, 0.07), 0xf1e4d0, { at: [at[0], at[1], at[2] + 0.02] }),
    ...[-1, 1].map((side) => part(softBox(0.08, high + 0.06, 0.1, 0.03), 0xf1e4d0, { at: [at[0] + side * (wide / 2 + 0.03), at[1], at[2] + 0.02] })),
  ];
}

/** Logs, warm windows, a wreath on the door and thick snow on the roof. */
export function cabin() {
  const [wide, deep, rows, log] = [2.7, 2.1, 6, 0.15];
  const wall = rows * log * 1.86;
  const parts = [part(box(wide - 0.1, wall, deep - 0.1), 0x5a3a24, { at: [0, wall / 2, 0] })];
  for (let row = 0; row < rows; row += 1) {
    const at = log + row * log * 1.86;
    const wood = row % 2 ? 0x8f5e3a : 0x9c6a42;
    [-1, 1].forEach((side) => {
      parts.push(part(post(log, log, wide + 0.34, 10), wood, { at: [0, at, (side * deep) / 2], turn: [0, 0, Math.PI / 2] }));
      parts.push(part(post(log, log, deep + 0.34, 10), wood, { at: [(side * wide) / 2, at, 0], turn: [Math.PI / 2, 0, 0] }));
    });
  }
  const gable = new THREE.Shape();
  gable.moveTo(-wide / 2, 0);
  gable.lineTo(wide / 2, 0);
  gable.lineTo(0, 1.15);
  gable.closePath();
  parts.push(part(cutOut(gable, deep, 0.01), 0x7c4f31, { at: [0, wall - 0.04, 0] }));
  const slope = Math.atan2(1.15, wide / 2);
  [-1, 1].forEach((side) => {
    const lean = { at: [side * 0.76, wall + 0.58, 0], turn: [0, 0, -side * slope] };
    parts.push(put(part(softBox(2.05, 0.1, deep + 0.6, 0.04), 0x5b3b28), lean));
    const snow = shaped(softBox(2.14, 0.3, deep + 0.72, 0.14), (at) => {
      at.y += 0.035 * Math.sin(at.x * 5.2 + at.z * 1.3) + 0.03 * Math.sin(at.z * 6.4);
      if (at.y < 0) at.y -= Math.abs(at.x) > 0.9 ? 0.07 + 0.07 * Math.sin(at.z * 7.1) : 0;
    });
    parts.push(put(part(snow, 0xf3f8ff, { at: [0, 0.19, 0] }), lean));
  });
  parts.push(part(softBox(0.42, 1.0, 0.42, 0.04), 0x9a4b3c, { at: [0.72, wall + 1.12, -0.35] }));
  parts.push(part(softBox(0.54, 0.16, 0.54, 0.06), 0xf3f8ff, { at: [0.72, wall + 1.68, -0.35] }));
  parts.push(part(softBox(0.62, 1.12, 0.1, 0.04), 0x7d2f2a, { at: [0, 0.6, deep / 2 + 0.14] }));
  parts.push(part(ball(0.045, 10, 8), 0xffd34d, { at: [0.2, 0.58, deep / 2 + 0.22], shine: 1 }));
  parts.push(part(ring(0.17, 0.06, 20), 0x2d8b4e, { at: [0, 0.84, deep / 2 + 0.22] }));
  parts.push(part(ball(0.05, 10, 8), 0xe43b3b, { at: [0, 0.68, deep / 2 + 0.28], shine: 0.6 }));
  parts.push(...pane(0.46, 0.52, [-0.86, 0.86, deep / 2 + 0.14]), ...pane(0.46, 0.52, [0.86, 0.86, deep / 2 + 0.14]));
  parts.push(part(ring(0.2, 0.05, 20), 0xf1e4d0, { at: [0, wall + 0.42, deep / 2 + 0.02] }));
  parts.push(part(post(0.19, 0.19, 0.05, 20), 0x6b2a00, { at: [0, wall + 0.42, deep / 2], turn: [Math.PI / 2, 0, 0], glow: 0.8, lamp: 0xffb01f }));
  return parts.flat();
}

/** @param {{ scarf?: number, hat?: boolean, tuque?: number }} [wish] */
export function snowman({ scarf = 0xe23c3c, hat = true, tuque = 0 } = {}) {
  const white = (radius) => shaped(ball(radius, 28, 20), (at) => {
    at.multiplyScalar(1 + 0.018 * Math.sin(at.x * 9 + at.y * 5) + 0.014 * Math.sin(at.z * 11 - at.y * 7));
  });
  const shade = (at, facing) => mix(SNOW_SHADE, SNOW, 0.62 + 0.5 * facing.y);
  const parts = [
    part(white(0.62), 0xffffff, { at: [0, 0.52, 0], paint: shade }),
    part(white(0.45), 0xffffff, { at: [0, 1.32, 0], paint: shade }),
    part(white(0.34), 0xffffff, { at: [0, 1.95, 0], paint: shade }),
    part(shaped(cone(0.065, 0.42, 12), () => {}), 0xff8a2b, { at: [0, 1.95, 0.5], turn: [Math.PI / 2, 0, 0] }),
    part(ring(0.33, 0.085, 26), scarf, { at: [0, 1.66, 0], turn: [Math.PI / 2, 0, 0], size: [1, 1, 1.1] }),
    part(softBox(0.17, 0.52, 0.09, 0.04), scarf, { at: [0.24, 1.42, 0.37], turn: [-0.28, 0, 0.16] }),
    part(softBox(0.17, 0.4, 0.09, 0.04), scarf, { at: [0.08, 1.44, 0.41], turn: [-0.28, 0, -0.12] }),
  ];
  [-1, 1].forEach((side) => {
    parts.push(part(ball(0.045, 10, 8), 0x20242e, { at: [side * 0.12, 2.05, 0.31], shine: 0.7 }));
    parts.push(part(string([[side * 0.4, 1.4, 0], [side * 0.72, 1.62, 0.06], [side * 1.0, 1.86, 0.1]], 0.032), 0x6b4a33));
    parts.push(part(string([[side * 0.82, 1.7, 0.08], [side * 0.98, 1.66, 0.14]], 0.022), 0x6b4a33));
  });
  for (let dot = -2; dot <= 2; dot += 1) {
    parts.push(part(ball(0.026, 8, 6), 0x20242e, { at: [dot * 0.062, 1.83 + dot * dot * 0.012, 0.325] }));
  }
  [0, 1].forEach((button) => parts.push(part(ball(0.045, 10, 8), 0x20242e, { at: [0, 1.22 + button * 0.2, 0.445] })));
  if (tuque) {
    parts.push(part(turned([[0.33, 0], [0.33, 0.12], [0.24, 0.32], [0.05, 0.42], [0, 0.42]]), tuque, { at: [0, 2.08, 0] }));
    parts.push(part(ring(0.315, 0.065, 24), 0xffffff, { at: [0, 2.1, 0], turn: [Math.PI / 2, 0, 0] }));
    parts.push(part(ball(0.1, 14, 10), 0xffffff, { at: [0, 2.55, 0] }));
  } else if (hat) {
    parts.push(part(post(0.42, 0.42, 0.05, 28), 0x2a2f45, { at: [0, 2.2, 0], turn: [0, 0, -0.08] }));
    parts.push(part(post(0.28, 0.25, 0.42, 28), 0x2a2f45, { at: [0.02, 2.42, 0], turn: [0, 0, -0.08] }));
    parts.push(part(post(0.27, 0.262, 0.1, 28), scarf, { at: [0.008, 2.28, 0], turn: [0, 0, -0.08] }));
  }
  return parts.flat();
}

/** @param {{ paper?: number, ribbon?: number, wide?: number, high?: number }} [wish] */
export function gift({ paper = 0xd8343f, ribbon = 0xffd34d, wide = 0.8, high = 0.6 } = {}) {
  const parts = [
    part(softBox(wide, high, wide, 0.04), paper, { at: [0, high / 2, 0], shine: 0.35 }),
    part(softBox(wide + 0.08, high * 0.2, wide + 0.08, 0.03), paper, { at: [0, high * 0.94, 0], shine: 0.35 }),
    part(softBox(0.14, high + 0.04, wide + 0.05, 0.02), ribbon, { at: [0, high / 2 + 0.01, 0], shine: 0.7 }),
    part(softBox(wide + 0.05, high + 0.04, 0.14, 0.02), ribbon, { at: [0, high / 2 + 0.01, 0], shine: 0.7 }),
    part(softBox(0.15, high * 0.22, wide + 0.12, 0.02), ribbon, { at: [0, high * 0.94, 0], shine: 0.7 }),
    part(softBox(wide + 0.12, high * 0.22, 0.15, 0.02), ribbon, { at: [0, high * 0.94, 0], shine: 0.7 }),
    part(ball(0.075, 12, 10), ribbon, { at: [0, high * 1.05 + 0.07, 0], shine: 0.7 }),
  ];
  [-1, 1].forEach((side) => {
    parts.push(part(ring(0.13, 0.04, 18), ribbon, {
      at: [side * 0.15, high * 1.05 + 0.13, 0], turn: [0, 0.35 * side, side * 0.5], size: [1.25, 0.85, 1.4], shine: 0.7,
    }));
  });
  return parts.flat();
}

/** Red and white stripes that go round and round. */
export function candyCane({ high = 1.5 } = {}) {
  const line = [[0, 0, 0], [0, 0.35, 0], [0, 0.7, 0], [0.04, 0.92, 0], [0.2, 1.0, 0], [0.36, 0.92, 0], [0.4, 0.76, 0]];
  const [red, white] = [colour(0xe0313d), colour(0xffffff)];
  return part(string(line, 0.075, { around: 14, along: 90 }), 0xffffff, {
    size: high,
    shine: 0.75,
    paint: (at, facing, along, around) => ((along * 9 + around + 10) % 1 < 0.5 ? red : white),
  });
}

/** A wooden sled with a cord. */
export function sled() {
  const [wood, red] = [0xc48b45, 0xd8343f];
  return [
    ...[-1, 0, 1].map((board) => part(softBox(1.5, 0.07, 0.2, 0.03), wood, { at: [0, 0.36, board * 0.24] })),
    ...[-1, 1].flatMap((side) => [
      part(string(
        [[-0.8, 0.05], [0, 0.03], [0.72, 0.05], [1.02, 0.24], [0.9, 0.44]].map(([x, y]) => [x, y, side * 0.32]), 0.04,
      ), red, { shine: 0.6 }),
      ...[-0.5, 0.45].map((x) => part(post(0.035, 0.035, 0.32, 8), red, { at: [x, 0.2, side * 0.32], shine: 0.6 })),
    ]),
    part(string([[0.95, 0.4, -0.3], [1.4, 0.12, -0.1], [1.45, 0.1, 0.12], [0.95, 0.4, 0.3]], 0.018), 0xf1e4d0),
  ].flat();
}

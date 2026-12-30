/** Painted eggs, a rabbit, chicks, flowers and a tree in blossom. */
import * as THREE from 'three';

import { balloonBasket } from './PartyToys.js';
import { ball, colour, cone, mix, part, pill, put, ring, seeded, shaped, softBox, string, turned } from './ToyKit.js';

const smooth = THREE.MathUtils.smoothstep;
const TURN = Math.PI * 2;
/** Thin stems need no more. */
const STEM = Object.freeze({ around: 5, along: 6 });

const eggShape = (radius, across) => shaped(ball(radius, across, across * 0.72), (at) => {
  const up = at.y / radius;
  const slim = up > 0 ? 1 - up * 0.2 : 1 + up * 0.02;
  at.set(at.x * slim, at.y * 1.32, at.z * slim);
});

/** How far a point is inside a zigzag line at a height. */
function zigzag(along, up, { at, teeth, deep, thick }) {
  const wave = Math.abs(((along * teeth) % 1) - 0.5) * 2;
  return 1 - smooth(Math.abs(up - at - (wave - 0.5) * deep), thick * 0.75, thick);
}

const band = (up, at, thick) => 1 - smooth(Math.abs(up - at), thick * 0.8, thick);

function dots(along, up, { at, many, size, squeeze }) {
  const near = Math.abs(((along * many + 1) % 1) - 0.5) / many;
  return 1 - smooth(Math.hypot(near * squeeze, up - at), size * 0.8, size);
}

/** Three ways to paint an egg. Heights go from 0 at the bottom to 1 at the top. */
const EGG_PAINT = {
  zigzag: (along, up) => [
    zigzag(along, up, { at: 0.5, teeth: 9, deep: 0.1, thick: 0.035 }),
    Math.max(band(up, 0.34, 0.022), band(up, 0.66, 0.022)),
  ],
  dots: (along, up) => [
    Math.max(
      dots(along, up, { at: 0.5, many: 8, size: 0.05, squeeze: 2.3 }),
      dots(along + 1 / 16, up, { at: 0.32, many: 8, size: 0.04, squeeze: 2.0 }),
      dots(along + 1 / 16, up, { at: 0.68, many: 8, size: 0.04, squeeze: 1.8 }),
    ),
    Math.max(band(up, 0.2, 0.02), band(up, 0.82, 0.02)),
  ],
  stripes: (along, up) => [
    Math.max(band(up, 0.3, 0.05), band(up, 0.7, 0.05)),
    Math.max(band(up, 0.5, 0.05), dots(along, up, { at: 0.5, many: 10, size: 0.022, squeeze: 2.2 })),
  ],
};

/** Every one in other colours. */
export const EGGS = [
  { paint: 'zigzag', ground: 0x4fb8f0 },
  { paint: 'dots', ground: 0xff7fae, second: 0xfff0a0 },
  { paint: 'stripes', ground: 0x8f7bf0, first: 0xffd34d, second: 0xffffff },
  { paint: 'zigzag', ground: 0xffc23a, first: 0xff6f91, second: 0xffffff },
  { paint: 'dots', ground: 0x4ecb8f, first: 0xffffff, second: 0xffd34d },
  { paint: 'stripes', ground: 0xff8a5c, first: 0xffffff, second: 0x5cc7f2 },
];

/**
 * The paint needs many points round the egg.
 *
 * @param {{ paint?: string, ground?: number, first?: number, second?: number, radius?: number, across?: number }} [wish]
 */
export function egg({ paint = 'zigzag', ground = 0x5cc7f2, first = 0xffffff, second = 0xffd34d, radius = 0.5, across = 74 } = {}) {
  const [base, one, two] = [colour(ground), colour(first), colour(second)];
  return part(eggShape(radius, across), ground, {
    at: [0, radius * 1.26, 0],
    shine: 0.55,
    paint: (at, facing, along, around) => {
      const [a, b] = EGG_PAINT[paint](along, around);
      return mix(mix(base, one, a).clone(), two, b);
    },
  });
}

/** Sits up, with one ear a little bent. @param {{ fur?: number, belly?: number }} [wish] */
export function rabbit({ fur = 0xf6efe6, belly = 0xffffff } = {}) {
  const inner = 0xf7a8bd;
  const parts = [
    part(turned([[0, 0], [0.42, 0.04], [0.5, 0.34], [0.38, 0.74], [0.22, 1.02], [0, 1.08]], 32), fur),
    part(ball(0.3, 24, 18), belly, { at: [0, 0.44, 0.27], size: [0.92, 1.18, 0.75] }),
    part(ball(0.37, 28, 22), fur, { at: [0, 1.28, 0.06], size: [1, 0.94, 0.96] }),
    part(ball(0.12, 18, 14), belly, { at: [-0.085, 1.17, 0.36] }),
    part(ball(0.12, 18, 14), belly, { at: [0.085, 1.17, 0.36] }),
    part(ball(0.05, 12, 10), 0xff7f9f, { at: [0, 1.25, 0.455], size: [1.3, 0.85, 0.8], shine: 0.6 }),
    part(softBox(0.1, 0.1, 0.04, 0.015), 0xffffff, { at: [0, 1.06, 0.43] }),
    part(ball(0.17, 18, 14), 0xffffff, { at: [0, 0.3, -0.5] }),
  ];
  [-1, 1].forEach((side) => {
    const lean = { at: [side * 0.15, 1.52, 0], turn: [-0.12, 0, side * (side > 0 ? -0.34 : 0.1)] };
    parts.push(
      put([
        part(pill(0.1, 0.52, 16), fur, { at: [0, 0.32, 0], size: [1.12, 1, 0.62] }),
        part(pill(0.055, 0.44, 12), inner, { at: [0, 0.32, 0.045], size: [1.12, 1, 0.5] }),
      ], lean),
      part(ball(0.062, 16, 12), 0x2a2230, { at: [side * 0.15, 1.36, 0.345], size: [0.85, 1.15, 0.6], shine: 1 }),
      part(ball(0.02, 8, 6), 0xffffff, { at: [side * 0.15 + 0.02, 1.395, 0.385], glow: 0.5 }),
      part(ball(0.07, 12, 10), 0xffb9c8, { at: [side * 0.25, 1.2, 0.3], size: [1, 0.7, 0.45] }),
      part(ball(0.13, 16, 12), fur, { at: [side * 0.24, 0.07, 0.38], size: [0.9, 0.62, 1.7] }),
      part(pill(0.09, 0.22, 12), fur, { at: [side * 0.27, 0.72, 0.32], turn: [-0.9, 0, side * 0.35] }),
    );
  });
  return parts.flat();
}

/** It flies to the right, with its leaves in the wind. */
function carrot() {
  const [skin, groove] = [colour(0xff8a24), colour(0xd9630f)];
  const root = turned([[0, 0], [0.3, 0.05], [0.42, 0.3], [0.38, 0.9], [0.27, 1.6], [0.12, 2.3], [0, 2.62]], 24, 34);
  const leaf = (lift, side, long) => {
    const [tip, green] = [[-long, lift, side], lift > 0.2 ? 0x59c94c : 0x3fa83d];
    return [
      part(string([[0, 0, 0], [-long * 0.5, lift * 0.5 + 0.08, side * 0.5], tip], 0.085, { around: 7, along: 8 }), green),
      part(ball(0.1, 9, 7), green, { at: tip, size: [1.5, 1, 1] }),
    ].flat();
  };
  return [
    part(root, 0xff8a24, {
      turn: [0, 0, -Math.PI / 2],
      shine: 0.3,
      paint: (at) => (Math.sin(at.y * 21 + Math.sin(Math.atan2(at.z, at.x) * 2)) > 0.86 ? groove : skin),
    }),
    ...[[0.42, 0.1, 0.8], [0.12, -0.3, 0.92], [-0.12, 0.26, 0.86], [0.26, 0.34, 0.7], [0.02, 0.02, 1.05], [-0.26, -0.12, 0.7]].map(([lift, side, long]) => leaf(lift, side, long)),
  ].flat();
}

/** He rides through space on a carrot, and his scarf flies behind him. */
export function rabbitOnACarrot() {
  const scarf = [[-0.1, 1.0, -0.12], [-0.42, 1.08, -0.3], [-0.78, 0.94, -0.36], [-1.12, 1.06, -0.5]];
  return [
    put(carrot(), { at: [-1.15, -0.32, 0] }),
    put([
      rabbit(),
      part(ring(0.27, 0.085, 22), 0xe2354a, { at: [0, 0.98, 0.02], turn: [Math.PI / 2, 0, 0] }),
    ], { at: [-0.12, 0, 0], turn: [0, 0.85, 0], size: 0.92 }),
    part(string(scarf, 0.075, { around: 7, along: 14 }), 0xe2354a, { at: [-0.12, -0.08, 0], size: [1, 1, 0.8] }),
  ].flat();
}

/** A hot-air balloon that is a painted egg, with a rabbit on board. */
export function eggBalloon() {
  return [
    ...put(egg({ paint: 'zigzag', ground: 0x58bdf2, first: 0xffffff, second: 0xffd34d, radius: 1.34 }), { at: [0, -1.72, 0] })
      .map((entry) => ({ ...entry, glow: 0.16 })),
    ...put(rabbit(), { at: [0, -2.68, 0.02], size: 0.6 }),
    ...balloonBasket(),
  ];
}

/** @param {{ shell?: number }} [wish] a colour puts the chick in half an egg */
export function chick({ shell = 0 } = {}) {
  const yellow = 0xffd23e;
  const parts = [
    part(ball(0.3, 22, 18), yellow, { at: [0, 0.32, 0], size: [1, 0.96, 1.06] }),
    part(ball(0.22, 22, 18), yellow, { at: [0, 0.7, 0.05] }),
    part(cone(0.06, 0.14, 10), 0xff8a2b, { at: [0, 0.68, 0.3], turn: [Math.PI / 2, 0, 0], size: [1.2, 1, 0.8] }),
    part(string([[0, 0.9, 0.02], [0.02, 0.99, 0], [0.06, 1.02, -0.02]], 0.018), yellow),
    part(string([[0, 0.9, 0.02], [-0.03, 0.98, 0], [-0.07, 1.0, -0.02]], 0.018), yellow),
  ];
  [-1, 1].forEach((side) => {
    parts.push(
      part(ball(0.035, 10, 8), 0x2a2230, { at: [side * 0.1, 0.75, 0.235], shine: 1 }),
      part(ball(0.16, 14, 10), 0xffc021, { at: [side * 0.29, 0.36, 0], turn: [0.25, 0, side * 0.35], size: [0.4, 1, 1.1] }),
    );
    if (!shell) parts.push(part(ball(0.07, 10, 8), 0xff8a2b, { at: [side * 0.1, 0.03, 0.12], size: [1, 0.4, 1.5] }));
  });
  if (!shell) return parts.flat();
  const [paint, white] = [colour(shell), colour(0xffffff)];
  const cup = shaped(new THREE.SphereGeometry(0.42, 56, 14, 0, TURN, Math.PI * 0.46, Math.PI * 0.54), (at) => {
    const rim = smooth(at.y, -0.12, 0.05);
    at.y += rim * (Math.abs((((Math.atan2(at.z, at.x) / TURN) * 9 + 9) % 1) - 0.5) * 0.3 - 0.06);
  });
  cup.setIndex(new THREE.BufferAttribute(new Uint16Array([...cup.index.array, ...[...cup.index.array].reverse()]), 1));
  parts.push(part(cup, shell, { at: [0, 0.4, 0], shine: 0.5, paint: (at) => (Math.abs(at.y + 0.2) < 0.045 ? white : paint) }));
  return put(parts, { at: [0, 0.02, 0] });
}

/** @param {{ petals?: number, high?: number }} [wish] */
export function tulip({ petals = 0xff5d7d, high = 1 } = {}) {
  const [low, top] = [colour(petals).multiplyScalar(0.72), colour(petals)];
  const parts = [part(string([[0, 0, 0], [0.03, high * 0.45, 0], [0, high * 0.82, 0]], 0.03, STEM), 0x3f9b46, { sway: (at) => at.y * 0.03 })];
  for (let petal = 0; petal < 6; petal += 1) {
    const angle = (petal / 6) * TURN;
    const inner = petal % 2;
    parts.push(part(ball(0.12, 10, 9), petals, {
      at: [Math.cos(angle) * (0.075 - inner * 0.02), high * 0.93, Math.sin(angle) * (0.075 - inner * 0.02)],
      turn: [0, -angle, 0],
      size: [0.62, 1.65, 0.95],
      sway: high * 0.03,
      paint: (at) => mix(low, top, at.y * 4 + 0.6),
    }));
  }
  [-1, 1].forEach((side) => parts.push(part(ball(0.1, 9, 9), 0x4bb054, {
    at: [side * 0.1, high * 0.3, 0.02], turn: [0, 0, -side * 0.42], size: [0.42, 3, 0.9], sway: 0.01,
  })));
  return parts.flat();
}

/** @param {{ petals?: number, high?: number }} [wish] */
export function daisy({ petals = 0xffffff, high = 0.6 } = {}) {
  const head = { at: [0, high, 0.02], turn: [0.95, 0, 0] };
  const bloom = [part(ball(0.07, 10, 7), 0xffc62e, { size: [1, 0.6, 1] })];
  for (let petal = 0; petal < 11; petal += 1) {
    bloom.push(put(part(ball(0.06, 7, 5), petals, { at: [0.13, 0, 0], size: [1.5, 0.28, 0.75] }), { turn: [0, (petal / 11) * TURN, 0] }));
  }
  return [
    ...part(string([[0, 0, 0], [0.02, high * 0.5, 0], [0, high, 0]], 0.02, STEM), 0x3f9b46, { sway: (at) => at.y * 0.03 }),
    ...put(bloom, head).map((entry) => ({ ...entry, sway: high * 0.03 })),
  ];
}

/** Blades of grass that lean every way. @param {{ green?: number, high?: number, blades?: number, seed?: number }} [wish] */
export function tuft({ green = 0x58b04b, high = 0.36, blades = 6, seed = 1 } = {}) {
  const random = seeded(seed);
  const [dark, light] = [colour(green).multiplyScalar(0.6), colour(green)];
  const parts = [];
  for (let blade = 0; blade < blades; blade += 1) {
    const tall = high * (0.6 + random() * 0.6);
    parts.push(part(cone(0.04, tall, 3, 2), green, {
      at: [(random() - 0.5) * 0.22, tall * 0.46, (random() - 0.5) * 0.22],
      turn: [(random() - 0.5) * 0.7, 0, (random() - 0.5) * 0.9],
      sway: (at) => (at.y / tall + 0.5) * 0.04,
      paint: (at) => mix(dark, light, at.y / tall + 0.5),
    }));
  }
  return parts.flat();
}

/**
 * A round tree. Its crown is a heap of soft balls: green, in blossom or in autumn.
 *
 * @param {{ crown?: number[], high?: number, bark?: number, balls?: number, seed?: number, wide?: number, spots?: number }} [wish]
 */
export function roundTree({ crown = [0x4f9f46, 0x6bbb55], high = 3.4, bark = 0x7a5238, balls = 13, seed = 1, wide = 1, spots = 0 } = {}) {
  const random = seeded(seed);
  const tints = crown.map((tint) => colour(tint));
  const parts = [
    part(string([[0, 0, 0], [0.04, high * 0.2, 0.02], [-0.02, high * 0.42, 0], [0.02, high * 0.6, 0]], high * 0.042), bark),
    part(string([[0, high * 0.32, 0], [0.24 * wide, high * 0.46, 0.05], [0.4 * wide, high * 0.58, 0.05]], high * 0.022), bark),
    part(string([[0, high * 0.36, 0], [-0.22 * wide, high * 0.48, 0], [-0.42 * wide, high * 0.62, 0]], high * 0.022), bark),
  ];
  for (let heap = 0; heap < balls; heap += 1) {
    const layer = heap / balls;
    const angle = heap * 2.4;
    const out = high * 0.24 * wide * Math.sqrt(Math.sin(Math.min(1, 0.12 + layer * 0.95) * Math.PI));
    const radius = high * (0.13 + 0.05 * random());
    const own = tints[heap % tints.length];
    const dark = own.clone().multiplyScalar(0.62);
    parts.push(part(shaped(ball(radius, 18, 14), (at) => {
      at.multiplyScalar(1 + 0.05 * Math.sin(at.x * 14 / high + heap) + 0.05 * Math.sin(at.y * 17 / high + at.z * 11 / high));
    }), 0xffffff, {
      at: [Math.cos(angle) * out, high * (0.6 + layer * 0.33), Math.sin(angle) * out],
      sway: high * 0.006,
      paint: (at) => mix(dark, own, 0.55 + at.y / radius * 0.55),
    }));
    for (let bloom = 0; bloom < spots; bloom += 1) {
      const [turnAt, up] = [random() * TURN, random() * 1.5 - 0.4];
      parts.push(part(ball(high * 0.02, 8, 6), 0xffffff, {
        at: [
          Math.cos(angle) * out + Math.cos(turnAt) * Math.cos(up) * radius,
          high * (0.6 + layer * 0.33) + Math.sin(up) * radius,
          Math.sin(angle) * out + Math.sin(turnAt) * Math.cos(up) * radius,
        ],
        sway: high * 0.006,
      }));
    }
  }
  return parts.flat();
}

/** A woven basket. @param {{ filling?: any[] }} [wish] */
export function basket({ filling = [] } = {}) {
  const [dark, light] = [colour(0x9a6733), colour(0xd9a45a)];
  const weave = (at, facing, along, around) => ((Math.floor(along * 26) + Math.floor(around * 9)) % 2 ? dark : light);
  return [
    ...part(new THREE.CylinderGeometry(0.62, 0.46, 0.5, 52, 18), 0xffffff, { at: [0, 0.25, 0], paint: weave }),
    ...part(new THREE.TorusGeometry(0.62, 0.06, 8, 30), 0xc48b45, { at: [0, 0.5, 0], turn: [Math.PI / 2, 0, 0] }),
    ...part(new THREE.TorusGeometry(0.58, 0.045, 8, 30, Math.PI), 0xc48b45, { at: [0, 0.5, 0], size: [1, 1.25, 1] }),
    ...filling.flat(),
  ];
}

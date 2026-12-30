/** Pumpkins, hay, corn and leaves; and for Halloween a friendly ghost and a crooked house. */
import * as THREE from 'three';

import { ball, box, colour, cone, cutOut, facets, mix, part, pill, post, put, ring, seeded, shaped, softBox, string, turned } from './ToyKit.js';

const TURN = Math.PI * 2;
const RIBS = 10;
/** The curl beside the stem, for a pumpkin of radius one. */
const TENDRIL = [[0, 0, 0], [0.2, 0.1, 0.1], [0.34, 0, 0.22], [0.46, 0.08, 0.2]];

/** How far the skin of a pumpkin is from its middle, in one direction. */
function pumpkinReach(angle, up) {
  const rib = Math.abs(Math.sin((angle * RIBS) / 2));
  const round = Math.sqrt(Math.max(0, 1 - up * up));
  return (0.86 + 0.14 * Math.sqrt(rib)) * (0.35 + 0.65 * round ** 0.7);
}

function onPumpkin(radius, angle, up, lift = 0) {
  const reach = radius * pumpkinReach(angle, up) * Math.sqrt(Math.max(0, 1 - up * up)) ** 0.35 + lift;
  // Dimples at the top and the bottom.
  const high = radius * 0.8 * (up - 0.16 * up ** 5);
  return [Math.sin(angle) * reach, high, Math.cos(angle) * reach];
}

/** A flat face, laid onto the pumpkin and lit from inside. */
function carved(radius, outline, lift, tint, glow) {
  const flat = new THREE.ShapeGeometry(outline, 10);
  // Many small triangles follow the curve, a few large ones would cut through it.
  const places = flat.toNonIndexed().attributes.position;
  const steps = facets(8, 3);
  const points = [];
  const corner = Array.from({ length: 3 }, () => new THREE.Vector2());
  for (let face = 0; face < places.count; face += 3) {
    corner.forEach((at, index) => at.set(places.getX(face + index), places.getY(face + index)));
    const at = (one, two) => {
      const x = corner[0].x + ((corner[1].x - corner[0].x) * one + (corner[2].x - corner[0].x) * two) / steps;
      const y = corner[0].y + ((corner[1].y - corner[0].y) * one + (corner[2].y - corner[0].y) * two) / steps;
      return onPumpkin(radius, x, y, lift);
    };
    for (let one = 0; one < steps; one += 1) {
      for (let two = 0; two < steps - one; two += 1) {
        points.push(...at(one, two), ...at(one + 1, two), ...at(one, two + 1));
        if (one + two < steps - 1) points.push(...at(one + 1, two), ...at(one + 1, two + 1), ...at(one, two + 1));
      }
    }
  }
  const geometry = new THREE.BufferGeometry();
  geometry.setAttribute('position', new THREE.Float32BufferAttribute(points, 3));
  geometry.setAttribute('uv', new THREE.Float32BufferAttribute(new Float32Array((points.length / 3) * 2), 2));
  geometry.computeVertexNormals();
  flat.dispose();
  return part(geometry, 0x301000, { glow, lamp: tint, beat: 0.4 });
}

const outline = (points) => new THREE.Shape(points.map(([x, y]) => new THREE.Vector2(x, y)));

/** Friendly faces only: the children are small. */
const FACES = {
  happy: [
    [[-0.5, 0.12], [-0.17, 0.12], [-0.33, 0.52]],
    [[0.17, 0.12], [0.5, 0.12], [0.33, 0.52]],
    [[-0.08, -0.02], [0.08, -0.02], [0, 0.14]],
    [[-0.62, -0.14], [-0.4, -0.22], [-0.3, -0.13], [-0.18, -0.13], [-0.16, -0.28], [0.16, -0.28], [0.18, -0.13], [0.3, -0.13],
      [0.4, -0.22], [0.62, -0.14], [0.46, -0.44], [0.24, -0.6], [0.1, -0.62], [0.09, -0.48],
      [-0.09, -0.48], [-0.1, -0.62], [-0.24, -0.6], [-0.46, -0.44]],
  ],
  wink: [
    [[-0.5, 0.1], [-0.17, 0.1], [-0.17, 0.42], [-0.5, 0.42]],
    [[0.14, 0.2], [0.33, 0.33], [0.52, 0.2], [0.52, 0.29], [0.33, 0.44], [0.14, 0.29]],
    [[-0.5, -0.16], [0.5, -0.16], [0.36, -0.46], [0.12, -0.6], [0.12, -0.44], [-0.02, -0.44], [-0.02, -0.63], [-0.36, -0.46]],
  ],
};

/** @param {{ radius?: number, skin?: number, face?: string, seed?: number }} [wish] */
export function pumpkin({ radius = 0.6, skin = 0xf07f1e, face = '', seed = 1 } = {}) {
  const random = seeded(seed);
  const body = shaped(new THREE.SphereGeometry(1, facets(80, 40), facets(28, 12)), (at) => {
    const angle = Math.atan2(at.x, at.z);
    at.set(...onPumpkin(radius, angle, Math.min(0.9999, Math.max(-0.9999, at.y))));
  });
  const [deep, bright] = [colour(skin).multiplyScalar(0.55), colour(skin)];
  const lean = (random() - 0.5) * 0.5;
  const parts = [
    part(body, skin, {
      at: [0, radius * 0.68, 0],
      shine: 0.35,
      paint: (at) => mix(deep, bright, Math.abs(Math.sin((Math.atan2(at.x, at.z) * RIBS) / 2)) ** 0.6),
    }),
    part(string([[0, 0, 0], [0.02, radius * 0.2, 0], [lean * radius * 0.6, radius * 0.42, 0.04]], radius * 0.095), 0x5e7a33, {
      at: [0, radius * 1.26, 0],
    }),
    part(string(TENDRIL.map((point) => point.map((step) => step * radius * 1.3)), radius * 0.028), 0x5e8a3a, {
      at: [0, radius * 1.3, 0],
    }),
  ];
  (FACES[face] || []).forEach((points) => {
    parts.push(put(carved(radius, outline(points), radius * 0.03, 0xffb515, 1.15), { at: [0, radius * 0.68, 0] }));
  });
  return parts.flat();
}

/** @param {{ mood?: string, tint?: number }} [wish] */
export function ghost({ mood = 'smile', tint = 0xf2f5ff } = {}) {
  const [low, white] = [colour(0xa9b6ec), colour(tint)];
  const sheet = shaped(turned([[0.62, 0], [0.55, 0.28], [0.47, 0.7], [0.44, 1.05], [0.36, 1.36], [0.18, 1.55], [0, 1.6]], 56), (at) => {
    const hem = 1 - THREE.MathUtils.smoothstep(at.y, 0, 0.75);
    const wave = Math.sin(Math.atan2(at.z, at.x) * 7);
    at.x *= 1 + hem * wave * 0.1;
    at.z *= 1 + hem * wave * 0.1;
    at.y += hem * wave * 0.09;
  });
  const parts = [
    part(sheet, tint, { glow: 0.22, paint: (at) => mix(low, white, at.y * 0.9) }),
    mood === 'boo'
      ? part(ball(0.1, 16, 12), 0x272046, { at: [0, 0.86, 0.42], size: [0.8, 1.15, 0.5], shine: 0.6 })
      : part(ring(0.11, 0.026, 18, Math.PI), 0x272046, { at: [0, 1.0, 0.462], turn: [0.16, 0, Math.PI] }),
  ];
  [-1, 1].forEach((side) => {
    parts.push(
      part(ball(0.078, 16, 12), 0x272046, { at: [side * 0.16, 1.15, 0.36], size: [0.85, 1.35, 0.6], shine: 1 }),
      part(ball(0.024, 8, 6), 0xffffff, { at: [side * 0.16 + 0.025, 1.2, 0.405], glow: 0.6 }),
      part(ball(0.07, 12, 10), 0xffa9c4, { at: [side * 0.27, 1.0, 0.33], size: [1.1, 0.7, 0.45], glow: 0.15 }),
      part(pill(0.1, 0.24, 14), tint, { at: [side * 0.5, 0.96, 0.12], turn: [-0.3, 0, side * 0.95], glow: 0.22 }),
    );
  });
  return parts.flat();
}

/** Tall, crooked and lit from inside. */
export function crookedHouse() {
  const [wall, trim, roof] = [0x5b4a86, 0x3a2f5c, 0x2c2447];
  const lean = (parts) => put(parts, { turn: [0, 0, 0.045] });
  const window = (at, size = 1, turn = 0) => {
    const arch = new THREE.Shape();
    arch.moveTo(-0.16, -0.22);
    arch.lineTo(0.16, -0.22);
    arch.lineTo(0.16, 0.1);
    arch.absarc(0, 0.1, 0.16, 0, Math.PI);
    arch.closePath();
    const wide = arch.clone();
    return put([
      part(cutOut(wide, 0.05, 0.05), trim, { at: [0, 0, -0.01] }),
      part(cutOut(arch, 0.06, 0.005), 0x6b2a00, { at: [0, 0, 0.055], glow: 0.8, lamp: 0xffb01f, beat: 0.2 }),
      part(box(0.03, 0.5, 0.05), trim, { at: [0, 0.01, 0.1] }),
      part(box(0.34, 0.03, 0.05), trim, { at: [0, 0.02, 0.1] }),
    ], { at, size, turn: [0, turn, 0] });
  };
  const hat = (radius, high, at) => part(shaped(cone(radius, high, 4, 8), (point) => {
    const up = point.y / high + 0.5;
    const flare = 1 + 0.5 * (1 - up) ** 4;
    point.x = point.x * flare + 0.22 * up ** 2 * radius;
    point.z *= flare;
  }), roof, { at, turn: [0, Math.PI / 4, 0] });
  return lean([
    part(softBox(1.5, 1.7, 1.3, 0.04), wall, { at: [0, 0.85, 0] }),
    part(softBox(1.62, 0.12, 1.42, 0.04), trim, { at: [0, 1.7, 0] }),
    part(softBox(0.82, 1.3, 0.8, 0.04), wall, { at: [0.36, 2.3, 0] }),
    part(softBox(0.62, 0.9, 0.7, 0.04), wall, { at: [-0.92, 0.45, 0.1] }),
    hat(1.16, 0.95, [-0.06, 2.2, 0]),
    hat(0.74, 1.5, [0.36, 3.66, 0]),
    hat(0.6, 0.85, [-0.95, 1.3, 0.1]),
    part(softBox(0.24, 0.8, 0.24, 0.03), 0x7a4e6a, { at: [-0.52, 2.6, -0.25], turn: [0, 0, -0.14] }),
    part(softBox(0.46, 0.86, 0.1, 0.04), 0x8a4b2d, { at: [0.02, 0.44, 0.67] }),
    part(ball(0.035, 8, 6), 0xffd34d, { at: [0.16, 0.42, 0.74], shine: 1 }),
    part(softBox(0.7, 0.1, 0.36, 0.03), trim, { at: [0.02, 0.05, 0.8] }),
    window([-0.46, 1.16, 0.66]),
    window([0.48, 1.16, 0.66]),
    window([0.36, 2.44, 0.41], 0.95),
    window([-0.95, 0.52, 0.46], 0.75),
    window([0.78, 2.4, 0], 0.8, Math.PI / 2),
    window([0.76, 1.1, 0], 1, Math.PI / 2),
  ]);
}

/** Bare branches that end in curls. @param {{ high?: number, bark?: number, seed?: number }} [wish] */
export function bareTree({ high = 3.4, bark = 0x3d2f49, seed = 4 } = {}) {
  const random = seeded(seed);
  const parts = [];
  /** One step further, with a little chance to the front or the back. @returns {[number, number, number]} */
  const onward = ([x, y, z], way, step, stray) => [
    x + Math.sin(way) * step, y + Math.cos(way) * step, z + (random() - 0.5) * stray,
  ];
  const grow = (from, angle, long, thick, depth) => {
    const bend = (random() - 0.5) * 0.9;
    const middle = onward(from, angle, long * 0.5, long * 0.3);
    const end = onward(middle, angle + bend, long * 0.55, long * 0.4);
    parts.push(
      part(string([from, middle, end], thick, { along: 8, around: 7 }), bark),
      part(ball(thick * 1.02, 8, 6), bark, { at: end }),
    );
    if (depth === 0) return;
    const forks = depth > 2 ? 3 : 2;
    for (let fork = 0; fork < forks; fork += 1) {
      grow(end, angle + bend * 0.5 + (fork - (forks - 1) / 2) * (0.75 + random() * 0.4), long * (0.62 + random() * 0.16), thick * 0.62, depth - 1);
    }
  };
  grow([0, 0, 0], 0.08, high * 0.36, high * 0.05, 3);
  [0.4, 2.2, 4.3].forEach((angle) => parts.push(part(cone(high * 0.045, high * 0.24, 8), bark, {
    at: [Math.cos(angle) * high * 0.06, high * 0.04, Math.sin(angle) * high * 0.06], turn: [Math.sin(angle) * 1.0, 0, -Math.cos(angle) * 1.0],
  })));
  return parts.flat();
}

/** Boards that no longer stand straight. @param {{ boards?: number, wood?: number, seed?: number }} [wish] */
export function fence({ boards = 5, wood = 0x4b3b63, seed = 2 } = {}) {
  const random = seeded(seed);
  const parts = [0.34, 0.68].map((high) => part(softBox(boards * 0.32 + 0.1, 0.09, 0.07, 0.03), wood, {
    at: [0, high, 0], turn: [0, 0, (random() - 0.5) * 0.06],
  }));
  for (let board = 0; board < boards; board += 1) {
    const tall = 0.85 + random() * 0.25;
    const shape = outline([[-0.09, 0], [0.09, 0], [0.09, tall - 0.12], [0, tall], [-0.09, tall - 0.12]]);
    parts.push(part(cutOut(shape, 0.05, 0.02), wood, { at: [(board - (boards - 1) / 2) * 0.32, 0, 0.05], turn: [0, 0, (random() - 0.5) * 0.2] }));
  }
  return parts.flat();
}

/** A round bale of hay that lies on its side. */
export function hayBale({ radius = 0.62, long = 0.95 } = {}) {
  const [dark, light] = [colour(0xb98327), colour(0xf0c65a)];
  const straw = (at, facing, along, around) => mix(dark, light, 0.5 + 0.5 * Math.sin(along * 190) * Math.sin(around * 21 + along * 40));
  const swirl = (at) => mix(dark, light, 0.5 + 0.5 * Math.sin(Math.hypot(at.x, at.z) * 34 - Math.atan2(at.z, at.x)));
  const lie = { at: [0, radius * 0.96, 0], turn: [Math.PI / 2, 0, 0] };
  return put([
    part(new THREE.CylinderGeometry(radius, radius, long, 64, 10, true), 0xffffff, { paint: straw }),
    ...[-1, 1].map((side) => part(new THREE.RingGeometry(0.001, radius, 56, 14), 0xffffff, {
      at: [0, (side * long) / 2, 0], turn: [side * -Math.PI / 2, 0, 0], paint: (at) => swirl(new THREE.Vector3(at.x, 0, at.y)),
    })),
    ...[-0.25, 0.25].map((share) => part(ring(radius * 1.004, 0.018, 40), 0xe6d3a2, { at: [0, long * share, 0], turn: [Math.PI / 2, 0, 0] })),
  ], lie);
}

/** A tied sheaf of wheat. */
export function sheaf({ high = 1.3, seed = 3 } = {}) {
  const random = seeded(seed);
  const parts = [part(ring(0.13, 0.04, 18), 0xd8433b, { at: [0, high * 0.42, 0], turn: [Math.PI / 2, 0, 0] })];
  for (let straw = 0; straw < 26; straw += 1) {
    const [angle, out] = [straw * 2.4, Math.sqrt(straw / 26)];
    const [x, z] = [Math.cos(angle) * out, Math.sin(angle) * out];
    const top = [x * 0.42, high * (0.86 + random() * 0.12), z * 0.42];
    parts.push(part(string([[x * 0.24, 0, z * 0.24], [x * 0.1, high * 0.42, z * 0.1], top], 0.016, { along: 6, around: 5 }), 0xd9a83f));
    parts.push(part(ball(0.05, 8, 8), 0xf2c558, {
      at: [top[0] * 1.08, top[1] + 0.06, top[2] * 1.08], size: [0.75, 2.1, 0.75], turn: [z * 0.4, 0, -x * 0.4], sway: 0.02,
    }));
  }
  return parts.flat();
}

/** @param {{ high?: number, seed?: number }} [wish] */
export function cornStalk({ high = 2.6, seed = 5 } = {}) {
  const random = seeded(seed);
  const parts = [part(string([[0, 0, 0], [0.03, high * 0.5, 0], [0, high, 0]], 0.045), 0xa9a24a, { sway: (at) => at.y * 0.015 })];
  for (let leaf = 0; leaf < 7; leaf += 1) {
    const [angle, up] = [leaf * 2.6, high * (0.14 + leaf * 0.115)];
    const arc = [[0, 0, 0], [0.24, 0.24, 0], [0.52, 0.2, 0], [0.74, -0.06, 0]];
    parts.push(part(string(arc, 0.07, { around: 6 }), leaf % 2 ? 0xc9b04e : 0x8f9c40, {
      at: [0, up, 0], turn: [0, angle, 0], size: [1, 1, 0.32], sway: up * 0.015,
    }));
  }
  [0.4, 0.56].forEach((share, index) => {
    const side = index ? -1 : 1;
    parts.push(part(ball(0.1, 14, 12), 0xffcf3f, {
      at: [side * 0.13, high * share + 0.14, 0.06],
      size: [0.9, 2.3, 0.9],
      turn: [0, 0, -side * 0.3],
      shine: 0.4,
      sway: high * share * 0.015,
    }));
    parts.push(part(cone(0.13, 0.32, 9), 0x9aa646, {
      at: [side * 0.11, high * share, 0.05], turn: [0, 0, Math.PI - side * 0.3], sway: high * share * 0.015,
    }));
  });
  for (let tassel = 0; tassel < 5; tassel += 1) {
    const about = (width) => (random() - 0.5) * width;
    const strand = string([[0, 0, 0], [about(0.2), 0.2, 0], [about(0.5), 0.36, about(0.3)]], 0.018);
    parts.push(part(strand, 0xe0b95a, { at: [0, high * 0.98, 0], sway: high * 0.015 }));
  }
  return parts.flat();
}

/** Half of the outline of a real maple leaf, from the stem to the tip. */
const HALF_LEAF = [
  [0.02, -0.5], [0.03, -0.12], [0.35, -0.18], [0.31, -0.05], [0.72, 0.27], [0.62, 0.32], [0.69, 0.53], [0.48, 0.49],
  [0.42, 0.58], [0.24, 0.39], [0.32, 0.82], [0.18, 0.74], [0, 1.06],
];

/** The leaf of the flag, about one high. */
export function mapleLeafShape(size = 1) {
  const right = HALF_LEAF.map(([x, y]) => [x * size, (y - 0.25) * size]);
  const left = right.slice(0, -1).reverse().map(([x, y]) => [-x, y]);
  return outline([...right, ...left]);
}

/** A leaf on the ground. @param {{ tint?: number, size?: number }} [wish] */
export function mapleLeaf({ tint = 0xe0402f, size = 1 } = {}) {
  return part(cutOut(mapleLeafShape(size), 0.05 * size, 0.02 * size, { soft: 1 }), tint);
}

/** A bucket of apples. */
export function apples() {
  const parts = [
    part(post(0.42, 0.33, 0.5, 26), 0xb07a45, { at: [0, 0.25, 0] }),
    ...[0.12, 0.4].map((high) => part(ring(0.35 + high * 0.17, 0.022, 28), 0x6b4a33, { at: [0, high, 0], turn: [Math.PI / 2, 0, 0] })),
  ];
  [[0, 0], [0.22, 0.06], [-0.2, 0.12], [0.04, -0.22], [0.05, 0.24], [-0.16, -0.14]].forEach(([x, z], index) => {
    parts.push(part(ball(0.145, 16, 12), index % 3 ? 0xe03a3a : 0x9fcb45, { at: [x, 0.55 + (index === 0 ? 0.1 : 0), z], shine: 0.8 }));
    parts.push(part(post(0.014, 0.014, 0.1, 6), 0x6b4a33, { at: [x, 0.72 + (index === 0 ? 0.1 : 0), z], turn: [0, 0, 0.3] }));
  });
  return parts.flat();
}

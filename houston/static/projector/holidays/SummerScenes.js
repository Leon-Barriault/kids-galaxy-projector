/** The great feasts of the summer, and the quiet field of November. */
import { mapleLeaf } from './AutumnToys.js';
import { buildMoon, scatter } from './HolidayMoon.js';
import { balloons } from './PartyToys.js';
import { roundTree, tuft } from './SpringToys.js';
import { campFire, canadaFlag, canoe, garland, lantern, poppy, quebecFlag, tent } from './SummerToys.js';
import { colour, mix, part, put, softBox } from './ToyKit.js';
import { firTree } from './WinterToys.js';

const [GRASS, LIGHT_GRASS] = [colour(0x3f7f3c), colour(0x7dbb52)];
const WATER = colour(0x2f86c8);
const [FIELD, FIELD_LIGHT] = [colour(0x2c4a34), colour(0x55754a)];
const meadow = (x, z, up) => mix(GRASS, LIGHT_GRASS, 0.42 + up * 0.42 + 0.1 * Math.sin(x * 2.1 + z * 2.6));

const grassOn = (toys, many, seed, green) => scatter(many, seed, toys, (random, index) => ({
  parts: tuft({ green, seed: index }), size: 0.8 + random() * 0.7,
}));

export function canadaDayMoon() {
  const toys = [
    { parts: canadaFlag({ high: 4.0 }), x: 1.7, z: 0.1, yaw: -0.1, size: 1.25, foot: 0.3 },
    { parts: roundTree({ crown: [0xe0312f, 0xf0503a, 0xc92430], high: 4.2, seed: 3, wide: 1.1 }), x: 7.2, z: -0.5, foot: 0.9 },
    { parts: roundTree({ crown: [0x4f9f46, 0x6bbb55], high: 3.3, seed: 6 }), x: 5.1, z: -1.4, foot: 0.8 },
    { parts: firTree({ high: 3.2, snow: 0, seed: 5 }), x: -4.7, z: -0.9, foot: 0.9 },
    { parts: firTree({ high: 2.3, snow: 0, seed: 8 }), x: -6.3, z: -0.4, foot: 0.7 },
    { parts: tent({ cloth: 0xe0312f, trim: 0xffffff }), x: -1.7, z: -0.1, yaw: 0.32, size: 1.25, foot: 1.5 },
    { parts: campFire({ size: 1.0 }), x: 0.75, z: 1.9, foot: 0.8 },
    { parts: canoe({ paint: 0xe0312f }), x: 5.2, z: 2.6, yaw: -0.3, size: 1.25, foot: 0 },
    { parts: balloons({ tints: [0xe0312f, 0xffffff, 0xe0312f, 0xffffff], size: 1.15 }), x: -3.7, z: 1.5, foot: 0.3 },
  ];
  const lamps = [{ x: 0.75, z: 1.9, reach: 2.3, tint: 0xff8a2a, glow: 1.1 }];
  const leaves = scatter(36, 7, toys, (random, index) => ({
    parts: put(mapleLeaf({ tint: index % 3 ? 0xe0312f : 0xffffff, size: 0.36 }), {
      turn: [-Math.PI / 2 + 0.1, 0, random() * 6],
    }),
    sink: -0.05,
    size: 0.8 + random() * 0.4,
  }));
  // A small lake for the canoe.
  const paint = (x, z, up) => {
    const lake = Math.hypot((x - 5.4) / 2.7, (z - 2.8) / 1.25);
    return lake < 1 ? WATER : mix(meadow(x, z, up).clone(), WATER, lake < 1.08 ? 0.5 : 0);
  };
  return buildMoon({ paint, high: 0.12, toys: [...toys, ...leaves, ...grassOn([...toys, { x: 5.4, z: 2.8, foot: 2.9 }], 120, 11, 0x58a94a)], lamps });
}

/** The fire of Saint John's Eve. */
export function feteNationaleMoon() {
  const toys = [
    { parts: quebecFlag({ high: 4.0 }), x: 4.5, z: -0.2, yaw: -0.12, size: 1.25, foot: 0.3 },
    { parts: campFire({ size: 1.95 }), x: 1.2, z: 1.0, foot: 1.5 },
    { parts: roundTree({ crown: [0x3f8f46, 0x58a94f], high: 4.0, seed: 4, wide: 1.1 }), x: 8.4, z: -0.5, foot: 0.9 },
    { parts: roundTree({ crown: [0x4a9a4c, 0x66b257], high: 3.1, seed: 9 }), x: -4.7, z: -0.9, foot: 0.8 },
    { parts: garland({ wide: 4.4, high: 3.0, tints: [0x2f6fe0, 0xffffff] }), x: 1.3, z: -1.0, foot: 0 },
    { parts: lantern({ mark: 'lily' }), x: -1.6, z: 0.7, size: 1.45, foot: 0.2 },
    { parts: lantern({ paper: 0xffffff }), x: -3.1, z: 1.5, yaw: 0.3, size: 1.25, foot: 0.2 },
    { parts: lantern({ mark: 'lily' }), x: 6.6, z: 1.3, yaw: -0.3, size: 1.35, foot: 0.2 },
    { parts: balloons({ tints: [0x2f6fe0, 0xffffff, 0x2f6fe0, 0xffffff], seed: 3, size: 1.1 }), x: 3.2, z: 2.6, foot: 0.3 },
    ...[[-0.6, 2.4, 0.5], [2.6, 2.1, -0.6], [0.6, 2.9, 0.1]].map(([x, z, yaw]) => ({
      parts: part(softBox(1.3, 0.3, 0.32, 0.14), 0x7a5238, { at: [0, 0.14, 0] }), x, z, yaw, foot: 0.7,
    })),
  ];
  const lamps = [
    { x: 1.2, z: 1.2, reach: 3.7, tint: 0xff8a2a, glow: 1.35 },
    { x: -1.3, z: 0.9, reach: 1.3, tint: 0x5a8aff, glow: 0.9 },
    { x: 6.9, z: 1.5, reach: 1.3, tint: 0x5a8aff, glow: 0.9 },
  ];
  return buildMoon({ paint: meadow, toys: [...toys, ...grassOn(toys, 130, 15, 0x4f9a4a)], lamps });
}

/** Poppies that move a little in the wind. Nothing else. */
export function remembranceMoon() {
  const rows = scatter(74, 17, [], (random, index) => ({
    parts: poppy({ high: 0.95 + random() * 0.65, seed: index, tint: index % 4 ? 0xd8202c : 0xc21a28 }),
    size: 1.05 + random() * 0.35,
    foot: 0.22,
  }), { from: [-9.5, -2.2], to: [10.4, 6.6] });
  const paint = (x, z, up) => mix(FIELD, FIELD_LIGHT, 0.4 + up * 0.4 + 0.12 * Math.sin(x * 1.7 + z * 2.9));
  return buildMoon({ paint, toys: [...rows, ...grassOn(rows, 210, 19, 0x5d7f4c)], lamps: [] });
}

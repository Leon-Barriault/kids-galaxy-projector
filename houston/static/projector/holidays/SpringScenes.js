/** Easter in the meadow. */
import * as THREE from 'three';

import { buildMoon, scatter } from './HolidayMoon.js';
import { hops } from './Moves.js';
import { basket, chick, daisy, egg, rabbit, roundTree, tuft, tulip } from './SpringToys.js';
import { colour, join, mix, put } from './ToyKit.js';

const [MEADOW, SUNNY] = [colour(0x4c9a3f), colour(0x8fd05a)];
const EGGS = [
  { paint: 'zigzag', ground: 0x4fb8f0 },
  { paint: 'dots', ground: 0xff7fae, second: 0xfff0a0 },
  { paint: 'stripes', ground: 0x8f7bf0, first: 0xffd34d, second: 0xffffff },
  { paint: 'zigzag', ground: 0xffc23a, first: 0xff6f91, second: 0xffffff },
  { paint: 'dots', ground: 0x4ecb8f, first: 0xffffff, second: 0xffd34d },
  { paint: 'stripes', ground: 0xff8a5c, first: 0xffffff, second: 0x5cc7f2 },
];

export function easterMoon() {
  const toys = [
    { parts: roundTree({ crown: [0xffb7d2, 0xff9cc2, 0xffd3e4], high: 4.6, seed: 3, wide: 1.15, spots: 4 }), x: 6.6, z: -0.6, foot: 0.9 },
    { parts: roundTree({ crown: [0xffc9de, 0xffa9ca, 0xffffff], high: 3.2, seed: 7, spots: 3 }), x: -4.9, z: -1.0, foot: 0.75 },
    { parts: rabbit(), x: 3.4, z: 0.5, yaw: -0.12, size: 1.35, foot: 0.85 },
    { parts: egg({ ...EGGS[0], radius: 0.78 }), x: 0.9, z: 1.2, yaw: 0.4, foot: 0.8 },
    { parts: egg({ ...EGGS[1], radius: 0.62 }), x: 2.0, z: 2.6, yaw: 0.9, foot: 0.65 },
    { parts: egg({ ...EGGS[2], radius: 0.7 }), x: 5.0, z: 2.1, yaw: 0.2, foot: 0.72 },
    { parts: egg({ ...EGGS[3], radius: 0.5 }), x: -0.5, z: 2.5, yaw: 0.6, foot: 0.55 },
    { parts: egg({ ...EGGS[4], radius: 0.56 }), x: 7.0, z: 1.7, yaw: 0.1, foot: 0.6 },
    { parts: egg({ ...EGGS[5], radius: 0.6 }), x: -3.7, z: 1.5, yaw: 0.3, foot: 0.62 },
    { parts: chick(), x: 3.5, z: 3.2, yaw: 0.3, size: 0.95, foot: 0.4 },
    { parts: chick({ shell: 0x7fd0f5 }), x: -2.2, z: 1.4, yaw: 0.25, size: 1.15, foot: 0.6 },
    { parts: put([
      ...basket(),
      ...[[-0.22, 0.12, 1], [0.24, 0.1, 4], [0.02, -0.22, 3]].map(([x, z, paint]) => put(
        egg({ ...EGGS[paint], radius: 0.25, across: 44 }),
        { at: [x, 0.34, z], turn: [0.2, x, 0.3 * x] },
      )),
    ], {}), x: 5.7, z: 3.4, yaw: -0.3, size: 0.95, foot: 0.7 },
  ];
  const tints = [0xff5d7d, 0xffc23a, 0xb57bff, 0xff8f5c, 0xffffff];
  const flowers = scatter(42, 12, toys, (random, index) => ({
    parts: index % 3 ? tulip({ petals: tints[index % 5], high: 0.8 + random() * 0.3 }) : daisy({
      petals: index % 2 ? 0xffffff : 0xffd9ea, high: 0.5 + random() * 0.2,
    }),
    size: 0.95,
    foot: 0.2,
  }));
  const grass = scatter(150, 21, toys, (random, index) => ({
    parts: tuft({ green: index % 2 ? 0x6cc04c : 0x4faa45, seed: index }), size: 0.8 + random() * 0.7,
  }));
  const paint = (x, z, up) => mix(MEADOW, SUNNY, 0.45 + up * 0.42 + 0.12 * Math.sin(x * 1.9 + z * 2.7));
  return buildMoon({ paint, toys: [...toys, ...flowers, ...grass], lamps: [] });
}

/** A brown rabbit that hops over the hill, behind the eggs. */
export const hoppingRabbit = ({ material }) => ({
  mesh: new THREE.Mesh(join(rabbit({ fur: 0xb98a62, belly: 0xf3e2cf })), material),
  at: { x: 0, z: 0 },
  move: hops({ from: -10.5, to: 11, z: -0.9 }),
});

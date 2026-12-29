/** Halloween and Thanksgiving on the little moon. */
import * as THREE from 'three';

import {
  apples, bareTree, cornStalk, crookedHouse, fence, ghost, hayBale, mapleLeaf, pumpkin, sheaf,
} from './AutumnToys.js';
import { buildMoon, scatter } from './HolidayMoon.js';
import { floats } from './Moves.js';
import { colour, join, mix, put } from './ToyKit.js';
import { roundTree, tuft } from './SpringToys.js';

const [DUSK, MOSS] = [colour(0x3b2a5e), colour(0x5d4a86)];
const [STUBBLE, STRAW] = [colour(0x8a6a2c), colour(0xc9a24a)];
const MAPLES = [[0xe8542a, 0xf08a2c, 0xd8382c], [0xf0a52c, 0xf5c542, 0xe87a24], [0xc9302c, 0xe0552a, 0xf09a2e]];

export function halloweenMoon() {
  const toys = [
    { parts: crookedHouse(), x: 5.0, z: -0.7, yaw: -0.36, size: 1.12, foot: 1.8 },
    { parts: bareTree({ high: 4.6, seed: 4 }), x: 0.7, z: -1.0, yaw: 0.4, foot: 0.7 },
    { parts: bareTree({ high: 3.2, seed: 9 }), x: 8.6, z: -0.6, yaw: 2.2, foot: 0.6 },
    { parts: fence({ boards: 6 }), x: -2.6, z: -0.6, yaw: 0.12, size: 1.05, foot: 0.7 },
    { parts: fence({ boards: 5, seed: 6 }), x: -5.2, z: -0.5, yaw: 0.25, size: 1.05, foot: 0.7 },
    { parts: pumpkin({ radius: 0.92, face: 'happy' }), x: 2.4, z: 2.1, yaw: -0.12, foot: 1.05 },
    { parts: pumpkin({ radius: 0.66, face: 'wink', seed: 3, skin: 0xee7418 }), x: 0.35, z: 2.7, yaw: 0.22, foot: 0.8 },
    { parts: pumpkin({ radius: 0.5, seed: 5 }), x: 3.95, z: 2.7, foot: 0.6 },
    { parts: pumpkin({ radius: 0.72, face: 'happy', seed: 8, skin: 0xf28a24 }), x: -3.9, z: 1.5, yaw: 0.3, foot: 0.85 },
    { parts: pumpkin({ radius: 0.42, seed: 7, skin: 0xe8b48a }), x: -2.75, z: 1.95, foot: 0.5 },
    { parts: pumpkin({ radius: 0.6, face: 'wink', seed: 12 }), x: 7.4, z: 1.9, yaw: -0.5, foot: 0.7 },
  ];
  const lamps = [
    { x: 2.4, z: 3.3, reach: 1.9, tint: 0xff9a2a, glow: 1.5 },
    { x: 0.45, z: 3.6, reach: 1.4, tint: 0xff9a2a, glow: 1.2 },
    { x: -3.7, z: 2.4, reach: 1.5, tint: 0xff9a2a, glow: 1.2 },
    { x: 4.6, z: 0.9, reach: 2.2, tint: 0xffa63a, glow: 1.3 },
    { x: 7.1, z: 2.7, reach: 1.2, tint: 0xff9a2a, glow: 1.1 },
  ];
  const grass = scatter(70, 8, toys, (random, index) => ({
    parts: tuft({ green: 0x7b6bb0, high: 0.42, seed: index + 3 }), size: 0.8 + random() * 0.7,
  }));
  const paint = (x, z, up) => mix(DUSK, MOSS, 0.42 + up * 0.4 + 0.12 * Math.sin(x * 2.3 + z * 1.7));
  return buildMoon({ paint, toys: [...toys, ...grass], lamps });
}

/** Two ghosts that float beside the house. */
export const ghosts = ({ material }) => [
  { mesh: new THREE.Mesh(join(ghost()), material), at: { x: -0.95, z: 1.1, yaw: 0.25, size: 0.98 }, move: floats({ over: 0.75 }) },
  {
    mesh: new THREE.Mesh(join(ghost({ mood: 'boo' })), material),
    at: { x: 8.0, z: 0.7, yaw: -0.4, size: 0.8 },
    move: floats({ over: 0.95, beat: 2.1 }),
  },
];

export function thanksgivingMoon() {
  const toys = [
    { parts: roundTree({ crown: MAPLES[0], high: 4.4, seed: 3, wide: 1.1 }), x: 6.7, z: -0.5, foot: 0.9 },
    { parts: roundTree({ crown: MAPLES[1], high: 3.5, seed: 5 }), x: -4.7, z: -1.0, foot: 0.8 },
    { parts: roundTree({ crown: MAPLES[2], high: 2.9, seed: 8 }), x: 9.0, z: 0.1, foot: 0.7 },
    { parts: hayBale(), x: 1.1, z: 0.5, yaw: -0.35, size: 1.35, foot: 1.1 },
    { parts: hayBale(), x: 2.9, z: -0.3, yaw: 0.3, size: 1.35, foot: 1.1 },
    { parts: cornStalk(), x: -2.4, z: -0.4, size: 1.1, foot: 0.45 },
    { parts: cornStalk({ seed: 7, high: 2.3 }), x: -1.55, z: -0.9, yaw: 1.3, size: 1.1, foot: 0.45 },
    { parts: cornStalk({ seed: 9, high: 2.5 }), x: -3.1, z: -1.1, yaw: 2.3, size: 1.1, foot: 0.45 },
    { parts: pumpkin({ radius: 0.86 }), x: 3.2, z: 2.3, foot: 1.0 },
    { parts: pumpkin({ radius: 0.6, seed: 3, skin: 0xf5a13a }), x: 4.75, z: 2.0, foot: 0.72 },
    { parts: pumpkin({ radius: 0.46, seed: 5, skin: 0xf3e2c4 }), x: 4.15, z: 3.1, foot: 0.56 },
    { parts: sheaf(), x: -0.75, z: 1.3, size: 1.25, foot: 0.45 },
    { parts: apples(), x: 1.35, z: 2.7, size: 1.15, foot: 0.6 },
    { parts: pumpkin({ radius: 0.56, seed: 11 }), x: -4.4, z: 1.7, foot: 0.7 },
    { parts: pumpkin({ radius: 0.4, seed: 14, skin: 0x9fb860 }), x: -3.45, z: 2.2, foot: 0.5 },
  ];
  const fallen = scatter(95, 5, toys, (random, index) => ({
    parts: put(mapleLeaf({ tint: [0xe8542a, 0xf0a52c, 0xc9302c, 0xe87a24][index % 4], size: 0.42 }), {
      turn: [-Math.PI / 2 + 0.12, 0, random() * 6],
    }),
    size: 0.75 + random() * 0.6,
    sink: -0.05,
  }), { clear: 0.8 });
  const grass = scatter(80, 9, toys, (random, index) => ({ parts: tuft({ green: 0xd2ab4c, high: 0.34, seed: index }), size: 0.7 + random() * 0.6 }));
  const paint = (x, z, up) => mix(STUBBLE, STRAW, 0.45 + up * 0.35 + 0.2 * Math.sin((x * 0.5 + z) * 5.2));
  return buildMoon({ paint, toys: [...toys, ...fallen, ...grass], lamps: [] });
}

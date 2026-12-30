/** Hearts in February, clover in March, and a birthday on any day. */
import * as THREE from 'three';

import { cupid } from './Cupid.js';
import { buildMoon, onTheWall, scatter } from './HolidayMoon.js';
import { leprechaun } from './Leprechaun.js';
import { floats } from './Moves.js';
import { balloons, cake, heartShape, heartTree, letterBox, partyHat, potOfGold, shamrock, teddy } from './PartyToys.js';
import { box, colour, cutOut, join, mix, part, put } from './ToyKit.js';
import { garland } from './SummerToys.js';
import { gift } from './WinterToys.js';

const [ROSE, ROSE_LIGHT] = [colour(0xe06a94), colour(0xffb7cf)];
const [CLOVER, CLOVER_LIGHT] = [colour(0x23803f), colour(0x5cc45a)];
const [CARPET, CARPET_LIGHT] = [colour(0x5a55b8), colour(0x8f8cf0)];

export function valentineMoon() {
  const toys = [
    { parts: heartTree({ crown: 0xff4f7d, high: 4.3 }), x: 6.6, z: -0.5, foot: 0.8 },
    { parts: heartTree({ crown: 0xff86ad, high: 3.3 }), x: 4.2, z: -1.2, foot: 0.7 },
    { parts: heartTree({ crown: 0xe03a5c, high: 3.4 }), x: -4.4, z: -0.9, foot: 0.7 },
    { parts: heartTree({ crown: 0xffb0c8, high: 2.4 }), x: -6.2, z: -0.4, foot: 0.55 },
    { parts: teddy(), x: 2.0, z: 1.0, yaw: -0.05, size: 1.5, foot: 0.95 },
    { parts: letterBox(), x: -1.5, z: 0.9, yaw: 0.35, size: 1.3, foot: 0.4 },
    { parts: balloons({ hearts: true, tints: [0xff3b5c, 0xff8fb8, 0xffffff, 0xff5c8a], size: 1.3 }), x: 0.15, z: 0.0, foot: 0.3 },
    { parts: gift({ paper: 0xffffff, ribbon: 0xff3b5c }), x: 4.4, z: 1.9, yaw: 0.4, size: 1.1, foot: 0.75 },
    { parts: gift({ paper: 0xe03a5c, ribbon: 0xffffff, wide: 0.6, high: 0.72 }), x: 5.7, z: 2.1, yaw: -0.3, foot: 0.6 },
  ];
  const hearts = scatter(64, 9, toys, (random, index) => ({
    parts: put(
      part(cutOut(heartShape(0.4), 0.04, 0.03, { smooth: 5, soft: 1 }), [0xff3b5c, 0xffffff, 0xff86ad][index % 3], { shine: 0.4 }),
      { turn: [-Math.PI / 2 + 0.25, 0, random() * 6] },
    ),
    size: 0.7 + random() * 0.6,
    sink: -0.05,
  }));
  const paint = (x, z, up) => mix(ROSE, ROSE_LIGHT, 0.45 + up * 0.42 + 0.1 * Math.sin(x * 2 + z * 2.4));
  return buildMoon({ paint, toys: [...toys, ...hearts], lamps: [] });
}

/** Cupid floats over the letter box and aims at the balloons, which are hearts too. */
export const flyingCupid = ({ material }) => ({
  mesh: new THREE.Mesh(join(cupid()), material),
  at: { x: -3.7, z: 1.2, yaw: 0.14, size: 1.25 },
  move: floats({ over: 2.3 }),
});

const POT = Object.freeze({ x: 2.8, z: 1.0 });

/** Where the pot of gold stands, in shares of the wall: the rainbow ends there. */
export const POT_ON_THE_WALL = (edge) => onTheWall(POT, edge);

export function saintPatrickMoon() {
  const toys = [
    { parts: potOfGold(), ...POT, size: 1.55, foot: 1.35 },
    { parts: leprechaun(), x: 0.25, z: 1.35, yaw: 0.12, size: 1.3, foot: 0.8 },
    { parts: shamrock({ high: 2.4 }), x: -3.4, z: -0.4, size: 1.35, foot: 0.3 },
    { parts: shamrock({ high: 1.8, green: 0x37a552 }), x: -4.9, z: 0.2, size: 1.2, foot: 0.3 },
    { parts: shamrock({ high: 2.7 }), x: 6.6, z: -0.3, size: 1.4, foot: 0.3 },
    { parts: shamrock({ high: 1.9, leaves: 4, green: 0x46b862 }), x: 5.3, z: 0.4, size: 1.2, foot: 0.3 },
    { parts: shamrock({ high: 2.0 }), x: 8.2, z: 0.1, size: 1.2, foot: 0.3 },
  ];
  const small = scatter(130, 23, toys, (random, index) => ({
    parts: shamrock({ high: 0.34 + random() * 0.2, green: index % 2 ? 0x2f9a4a : 0x49b660, small: true }), size: 0.75,
  }));
  const lamps = [{ x: 2.8, z: 2.0, reach: 2.4, tint: 0xffc93c, glow: 0.7 }];
  const paint = (x, z, up) => mix(CLOVER, CLOVER_LIGHT, 0.42 + up * 0.42 + 0.1 * Math.sin(x * 1.8 + z * 2.2));
  return buildMoon({ paint, toys: [...toys, ...small], lamps });
}

export function birthdayMoon() {
  const tints = [0xffc93c, 0xff4f6d, 0x4fb8ff, 0x7be36a, 0xb58cff, 0xff8f5c];
  const toys = [
    { parts: cake({ candles: 5 }), x: 2.2, z: 0.6, size: 1.55, foot: 1.7 },
    { parts: garland({ wide: 5.6, high: 3.7, tints }), x: 2.3, z: -1.2, foot: 0 },
    { parts: balloons({ size: 1.5 }), x: -1.7, z: 0.0, foot: 0.4 },
    { parts: balloons({ tints: [0x4fb8ff, 0xb58cff, 0xffc93c, 0xff4f6d, 0x7be36a], seed: 5, size: 1.4 }), x: 6.6, z: 0.0, foot: 0.4 },
    { parts: teddy({ fur: 0xb9804f }), x: -3.7, z: 1.0, yaw: 0.35, size: 1.15, foot: 0.75 },
    { parts: gift({ paper: 0x4fb8ff, ribbon: 0xffffff }), x: 4.9, z: 1.9, yaw: 0.4, size: 1.2, foot: 0.8 },
    { parts: gift({ paper: 0xff8f5c, ribbon: 0xffe08a, wide: 0.62, high: 0.85 }), x: 6.1, z: 2.0, yaw: -0.3, size: 1.1, foot: 0.65 },
    { parts: gift({ paper: 0x7be36a, ribbon: 0xffffff, wide: 0.72, high: 0.42 }), x: 7.3, z: 1.7, yaw: 0.6, size: 1.1, foot: 0.7 },
    { parts: partyHat({ paper: 0xff4f6d, dots: 0xffffff }), x: -0.6, z: 2.4, size: 0.95, foot: 0.5 },
  ];
  const lamps = [{ x: 2.2, z: 1.8, reach: 2.6, tint: 0xffc23a, glow: 0.8 }];
  const paper = scatter(210, 14, toys, (random, index) => ({
    parts: part(box(0.2, 0.02, 0.13), tints[index % tints.length], {
      turn: [(random() - 0.5) * 0.5, 0, (random() - 0.5) * 0.5],
      shine: 0.4,
    }),
    size: 0.8 + random() * 0.5,
    sink: -0.05,
  }), { clear: 0.6 });
  const paint = (x, z, up) => mix(CARPET, CARPET_LIGHT, 0.45 + up * 0.4 + 0.08 * Math.sin(x * 2.2 + z * 1.9));
  return buildMoon({ paint, toys: [...toys, ...paper], lamps });
}

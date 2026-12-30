/** Christmas, the first days of the year and Family Day: three times snow on the little moon. */
import { buildMoon, scatter } from './HolidayMoon.js';
import { balloons, foilNumber, partyHat } from './PartyToys.js';
import { ball, box, colour, mix, part, put } from './ToyKit.js';
import { cabin, candyCane, firTree, gift, sled, snowman } from './WinterToys.js';

const [SNOW, SNOW_BLUE] = [colour(0xeaf2ff), colour(0x9db9ea)];

/** Snow is white on the hills and blue between them. */
const snowPaint = (x, z, up) => mix(SNOW_BLUE, SNOW, 0.62 + up * 0.34 + 0.08 * Math.sin(x * 3.1 + z * 2.3));

export function christmasMoon() {
  const toys = [
    { parts: firTree({ high: 4.6, lights: 46, star: true, seed: 2 }), x: 6.1, z: 0.2, foot: 1.5 },
    { parts: cabin(), x: 2.2, z: -0.5, yaw: -0.32, size: 1.12, foot: 2.0 },
    { parts: firTree({ high: 3.7, seed: 5 }), x: -0.6, z: -1.3, foot: 1.1 },
    { parts: firTree({ high: 2.7, seed: 7 }), x: -2.2, z: -0.9, foot: 0.85 },
    { parts: firTree({ high: 3.9, seed: 9 }), x: 8.7, z: -0.9, foot: 1.2 },
    { parts: firTree({ high: 2.2, seed: 11 }), x: -6.6, z: -0.6, foot: 0.7 },
    { parts: firTree({ high: 3.0, seed: 13 }), x: -5.2, z: -1.4, foot: 0.9 },
    { parts: snowman(), x: -2.9, z: 2.1, yaw: 0.35, size: 0.95, foot: 0.8 },
    { parts: gift({ paper: 0xd8343f, ribbon: 0xffd34d }), x: 4.7, z: 2.1, yaw: 0.4, size: 1.05, foot: 0.75 },
    { parts: gift({ paper: 0x2f8f5b, ribbon: 0xffffff, wide: 0.62, high: 0.8 }), x: 5.8, z: 2.4, yaw: -0.3, foot: 0.6 },
    { parts: gift({ paper: 0x3a6fd8, ribbon: 0xffe08a, wide: 0.7, high: 0.42 }), x: 6.9, z: 2.1, yaw: 0.7, foot: 0.62 },
    { parts: candyCane({ high: 1.5 }), x: 0.55, z: 1.35, yaw: 0.2, foot: 0.25 },
    { parts: candyCane({ high: 1.5 }), x: 3.55, z: 1.75, yaw: 2.9, foot: 0.25 },
    {
      parts: [
        ...sled(),
        ...put(gift({ paper: 0x8f5bd0, ribbon: 0xffffff, wide: 0.5, high: 0.42 }), { at: [-0.3, 0.4, 0], turn: [0, 0.3, 0] }),
      ],
      x: -0.6,
      z: 3.9,
      yaw: 0.5,
      size: 1.15,
      foot: 0.85,
    },
    { parts: firTree({ high: 1.7, seed: 17 }), x: -7.6, z: 1.1, foot: 0.55 },
  ];
  const lamps = [
    { x: 1.6, z: 1.3, reach: 2.6, tint: 0xffa23a, glow: 1.0 },
    { x: 6.1, z: 1.6, reach: 3.1, tint: 0xffb36b, glow: 0.55 },
  ];
  // Somebody went from the door to the snowman.
  const steps = Array.from({ length: 13 }, (_, step) => {
    const way = step / 12;
    return {
      parts: part(ball(0.13, 10, 6), 0x8fabe0, { size: [0.75, 0.16, 1.25] }),
      x: 1.35 - way * 3.6 + (step % 2 ? 0.13 : -0.13),
      z: 1.55 + Math.sin(way * 3) * 0.9 + way * 0.4,
      yaw: 1.2,
      sink: 0.005,
    };
  });
  const lumps = scatter(26, 4, [...toys, ...steps.map(({ x, z }) => ({ x, z, foot: 0.4 }))], (random) => ({
    parts: part(ball(0.2, 12, 8), 0xf3f8ff, { size: [1.6, 0.5, 1.2] }), size: 0.6 + random() * 1.1,
  }));
  return buildMoon({ paint: snowPaint, toys: [...toys, ...steps, ...lumps], lamps });
}

/** The snow family: two large, one middle, one small, each with its own colours. */
export function familyDayMoon() {
  const toys = [
    { parts: snowman({ scarf: 0x3a6fd8, hat: true }), x: 0.35, z: 0.9, yaw: 0.1, size: 1.22, foot: 0.95 },
    { parts: snowman({ scarf: 0xff7fae, tuque: 0xe0405e }), x: 2.5, z: 1.1, yaw: -0.06, size: 1.08, foot: 0.85 },
    { parts: snowman({ scarf: 0xffc93c, tuque: 0x36a86a }), x: 4.15, z: 1.7, yaw: -0.18, size: 0.76, foot: 0.62 },
    { parts: snowman({ scarf: 0x8f6bd8, tuque: 0x2fa7e0 }), x: 1.45, z: 2.5, yaw: 0.04, size: 0.56, foot: 0.5 },
    { parts: cabin(), x: 6.7, z: -0.6, yaw: -0.5, size: 1.05, foot: 1.9 },
    { parts: firTree({ high: 3.8, seed: 5 }), x: -2.6, z: -1.2, foot: 1.1 },
    { parts: firTree({ high: 2.8, seed: 7 }), x: -4.2, z: -0.9, foot: 0.85 },
    { parts: firTree({ high: 3.4, seed: 9 }), x: 4.2, z: -1.7, foot: 1.0 },
    { parts: firTree({ high: 2.3, seed: 11 }), x: -6.2, z: -0.5, foot: 0.7 },
    { parts: firTree({ high: 3.5, seed: 13 }), x: 9.2, z: -0.5, foot: 1.0 },
    { parts: balloons({ hearts: true, tints: [0xff4f6d, 0xff9cc2, 0xffffff], size: 1.05 }), x: -1.35, z: 1.4, foot: 0.3 },
    { parts: sled(), x: -3.6, z: 2.3, yaw: 0.5, size: 1.1, foot: 0.8 },
  ];
  const lamps = [{ x: 6.0, z: 1.2, reach: 2.2, tint: 0xffa23a, glow: 0.9 }];
  const lumps = scatter(26, 6, toys, (random) => ({
    parts: part(ball(0.2, 12, 8), 0xf3f8ff, { size: [1.6, 0.5, 1.2] }), size: 0.6 + random() * 1.1,
  }));
  return buildMoon({ paint: snowPaint, toys: [...toys, ...lumps], lamps });
}

/** The first days of the year: the new number in gold, and snow full of confetti. */
export function newYearMoon(year) {
  const tints = [0xffc93c, 0xff4f6d, 0x4fb8ff, 0x7be36a, 0xb58cff, 0xffffff];
  const toys = [
    { parts: foilNumber(year, { high: 2.5 }), x: 2.7, z: 0.3, yaw: -0.08, foot: 0 },
    { parts: balloons({ tints: [0xf3b530, 0xe9edf5, 0xf3b530, 0xe9edf5, 0x3a4a8c], stars: true, size: 1.35 }), x: -2.5, z: 0.4, foot: 0.4 },
    { parts: balloons({ tints: [0xe9edf5, 0xf3b530, 0x3a4a8c, 0xf3b530, 0xe9edf5], stars: true, seed: 4, size: 1.3 }), x: 8.9, z: -1.4, foot: 0.4 },
    { parts: firTree({ high: 3.0, lights: 30, seed: 5 }), x: -4.5, z: -0.8, foot: 0.95 },
    { parts: firTree({ high: 2.1, seed: 11 }), x: -6.4, z: -0.4, foot: 0.7 },
    { parts: partyHat({ paper: 0x3a6fd8, dots: 0xffd34d }), x: -0.5, z: 2.4, size: 0.95, foot: 0.5 },
    { parts: partyHat({ paper: 0xe0405e, dots: 0xffffff }), x: 5.9, z: 2.2, yaw: 0.6, size: 0.85, foot: 0.45 },
    { parts: gift({ paper: 0x3a4a8c, ribbon: 0xf3b530 }), x: 7.4, z: 2.0, yaw: 0.4, size: 1.1, foot: 0.75 },
    { parts: gift({ paper: 0xe9edf5, ribbon: 0xe0405e, wide: 0.6, high: 0.75 }), x: -3.4, z: 1.9, yaw: -0.3, foot: 0.6 },
  ];
  const lamps = [{ x: 2.7, z: 1.4, reach: 3.6, tint: 0xffc04a, glow: 0.5 }];
  const paper = scatter(190, 14, toys, (random, index) => ({
    parts: part(box(0.2, 0.02, 0.13), tints[index % tints.length], { turn: [(random() - 0.5) * 0.5, 0, (random() - 0.5) * 0.5], shine: 0.4 }),
    size: 0.8 + random() * 0.5,
    sink: -0.05,
  }), { clear: 0.6 });
  return buildMoon({ paint: snowPaint, toys: [...toys, ...paper], lamps });
}

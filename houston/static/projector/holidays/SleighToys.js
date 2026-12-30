/** Santa, his sleigh and the reindeer that pull it. */
import * as THREE from 'three';

import { ball, box, cone, cutOut, part, pill, post, put, ring, shaped, softBox, string } from './ToyKit.js';
import { gift } from './WinterToys.js';

/** He sits, waves and looks where he goes. */
export function santa() {
  const [red, white, skin] = [0xd8202c, 0xffffff, 0xffcfae];
  return [
    part(shaped(ball(0.5, 28, 22), (at) => { at.y *= 1.05; }), red, { at: [0, 0.5, 0] }),
    part(ring(0.485, 0.06, 30), 0x1f2230, { at: [0, 0.46, 0], turn: [Math.PI / 2, 0, 0] }),
    part(softBox(0.17, 0.14, 0.06, 0.02), 0xffd34d, { at: [0.5, 0.46, 0], turn: [0, Math.PI / 2, 0], shine: 1 }),
    part(box(0.08, 0.5, 0.1), white, { at: [0.47, 0.7, 0], turn: [0, 0, 0.42] }),
    part(ball(0.28, 24, 18), skin, { at: [0.06, 1.14, 0] }),
    part(shaped(ball(0.27, 24, 18), (at) => { at.y *= at.y < 0 ? 1.35 : 0.7; }), white, { at: [0.15, 1.02, 0] }),
    part(ball(0.06, 12, 10), 0xff9d86, { at: [0.36, 1.14, 0] }),
    part(ball(0.085, 12, 10), white, { at: [0.33, 1.06, 0.075], size: [0.8, 0.55, 1.2] }),
    part(ball(0.085, 12, 10), white, { at: [0.33, 1.06, -0.075], size: [0.8, 0.55, 1.2] }),
    ...[-1, 1].map((side) => part(ball(0.036, 10, 8), 0x20242e, { at: [0.3, 1.23, side * 0.1], shine: 1 })),
    part(ring(0.255, 0.07, 26), white, { at: [0.03, 1.31, 0], turn: [Math.PI / 2, 0.14, 0] }),
    part(shaped(cone(0.26, 0.6, 24, 6), (at) => { const up = at.y / 0.6 + 0.5; at.x -= up * up * 0.34; at.y -= up * up * 0.14; }), red, {
      at: [0.02, 1.62, 0],
    }),
    part(ball(0.095, 14, 10), white, { at: [-0.34, 1.76, 0] }),
    // One arm holds the reins, the other waves to the children.
    part(pill(0.13, 0.34, 14), red, { at: [0.3, 0.72, -0.34], turn: [0.3, 0, 1.25] }),
    part(ball(0.12, 14, 10), 0x2f7a4a, { at: [0.58, 0.8, -0.42] }),
    part(pill(0.13, 0.36, 14), red, { at: [0.1, 1.02, 0.52], turn: [0.75, 0, -0.1] }),
    part(ring(0.125, 0.05, 16), white, { at: [0.12, 1.2, 0.69], turn: [-0.8, 0, 0] }),
    part(ball(0.13, 14, 10), 0x2f7a4a, { at: [0.12, 1.32, 0.78] }),
  ].flat();
}

/** Red wood with golden runners, a sack of gifts and Santa in front. It looks to the right. */
export function sleigh() {
  const side = new THREE.Shape();
  side.moveTo(-1.25, 0.1);
  side.bezierCurveTo(-1.6, 0.5, -1.55, 1.15, -1.75, 1.45);
  side.bezierCurveTo(-1.35, 1.5, -1.12, 1.18, -1.0, 0.86);
  side.bezierCurveTo(-0.6, 0.66, 0.1, 0.62, 0.55, 0.72);
  side.bezierCurveTo(0.95, 0.8, 1.15, 1.12, 1.42, 1.1);
  side.bezierCurveTo(1.6, 0.9, 1.3, 0.35, 0.9, 0.1);
  side.closePath();
  const wall = (z) => part(cutOut(side, 0.05, 0.035), 0xc91f2d, { at: [0, 0, z], shine: 0.65 });
  const runner = (z) => [
    part(string([
      [-1.75, -0.32, z], [-0.6, -0.36, z], [0.7, -0.36, z], [1.5, -0.24, z], [1.86, 0.08, z], [1.72, 0.36, z], [1.5, 0.24, z],
    ], 0.045), 0xffc83d, { shine: 1 }),
    ...[-0.95, 0.7].map((x) => part(string([[x, 0.12, z * 0.86], [x + 0.06, -0.12, z * 0.98], [x, -0.36, z]], 0.035), 0xffc83d, { shine: 1 })),
  ];
  return [
    wall(0.52),
    wall(-0.52),
    part(softBox(2.05, 0.12, 1.02, 0.04), 0x9e1522, { at: [-0.15, 0.16, 0] }),
    part(softBox(0.12, 1.0, 1.0, 0.05), 0x9e1522, { at: [-1.36, 0.72, 0], turn: [0, 0, 0.16] }),
    part(softBox(0.1, 0.62, 1.0, 0.04), 0x9e1522, { at: [1.02, 0.48, 0], turn: [0, 0, -0.5] }),
    ...runner(0.56),
    ...runner(-0.56),
    part(shaped(ball(0.62, 26, 20), (at) => { at.y *= 1.12; }), 0x8a5a34, { at: [-0.82, 0.95, 0] }),
    part(ring(0.3, 0.07, 20), 0xe6c89a, { at: [-0.82, 1.58, 0], turn: [Math.PI / 2, 0, 0] }),
    put(gift({ paper: 0x2f8f5b, ribbon: 0xffffff, wide: 0.42, high: 0.34 }), { at: [-0.98, 1.56, 0.12], turn: [0.2, 0.4, 0.25] }),
    put(gift({ paper: 0x3a6fd8, ribbon: 0xffe08a, wide: 0.36, high: 0.4 }), { at: [-0.62, 1.54, -0.1], turn: [0, 0.2, -0.3] }),
    put(santa(), { at: [0.2, 0.28, 0], size: 1.05 }),
  ].flat();
}

/** In the middle of a leap, looking to the right. @param {{ nose?: number }} [wish] */
export function reindeer({ nose = 0x3a2430 } = {}) {
  const [coat, pale, dark] = [0x9c6a43, 0xe3c7a2, 0x6b4329];
  const leg = (x, z, swing, knee) => put([
    part(pill(0.075, 0.42, 10), coat, { at: [0, -0.24, 0] }),
    put([part(pill(0.055, 0.42, 10), coat, { at: [0, -0.24, 0] }), part(post(0.05, 0.075, 0.12, 10), 0x2f2420, { at: [0, -0.52, 0] })], {
      at: [0, -0.5, 0], turn: [0, 0, knee],
    }),
  ], { at: [x, 0, z], turn: [0, 0, swing] });
  const antler = (z) => put([
    part(string([[0, 0, 0], [-0.08, 0.28, 0.06], [-0.02, 0.56, 0.14], [0.12, 0.76, 0.2]], 0.034), dark),
    part(string([[-0.06, 0.24, 0.05], [0.12, 0.36, 0.09], [0.2, 0.52, 0.12]], 0.028), dark),
    part(string([[-0.03, 0.5, 0.12], [-0.18, 0.66, 0.16], [-0.18, 0.82, 0.18]], 0.026), dark),
  ], { at: [0.92, 1.12, z * 0.1], size: [1, 1, z] });
  const bright = nose !== 0x3a2430;
  return [
    part(pill(0.32, 0.78, 20), coat, { turn: [0, 0, Math.PI / 2] }),
    part(ball(0.27, 18, 14), pale, { at: [0.3, -0.12, 0], size: [1.4, 0.85, 0.9] }),
    part(pill(0.17, 0.5, 16), coat, { at: [0.66, 0.42, 0], turn: [0, 0, -0.55] }),
    part(ball(0.23, 20, 16), coat, { at: [0.95, 0.88, 0], size: [1.15, 1, 0.92] }),
    part(ball(0.15, 18, 14), pale, { at: [1.18, 0.79, 0], size: [1.15, 0.9, 0.95] }),
    part(ball(bright ? 0.1 : 0.065, 14, 12), nose, { at: [1.35, 0.84, 0], shine: 0.9, ...(bright ? { glow: 1.1, lamp: 0xff3b2e, beat: 0.4 } : {}) }),
    ...[-1, 1].flatMap((side) => [
      part(ball(0.042, 10, 8), 0x20242e, { at: [1.06, 0.96, side * 0.16], shine: 1 }),
      part(ball(0.1, 12, 10), coat, { at: [0.8, 1.02, side * 0.26], turn: [side * 0.5, 0, 0.3], size: [0.7, 0.55, 1.5] }),
      antler(side),
    ]),
    part(ring(0.2, 0.045, 20), 0xd8202c, { at: [0.52, 0.24, 0], turn: [0, Math.PI / 2, 0], size: [1, 1.15, 1] }),
    ...[-0.12, 0, 0.12].map((z) => part(ball(0.05, 10, 8), 0xffd34d, { at: [0.7, 0.05 - Math.abs(z) * 0.2, z], shine: 1 })),
    part(softBox(0.5, 0.06, 0.68, 0.03), 0xd8202c, { at: [-0.08, 0.31, 0] }),
    part(ball(0.1, 12, 10), pale, { at: [-0.72, 0.2, 0], size: [1.2, 0.8, 0.8] }),
    leg(0.42, 0.17, 1.05, -0.95),
    leg(0.46, -0.17, 1.3, -0.6),
    leg(-0.42, 0.17, -1.0, 0.35),
    leg(-0.46, -0.17, -1.25, 0.2),
  ].flat();
}

/** The reins from Santa's hand to every collar. */
export function reins(collars) {
  const hand = [0.8, 1.12, -0.42];
  return collars.flatMap((collar) => {
    const [x, y, z] = collar.map((step, axis) => (step + hand[axis]) / 2);
    return part(string([hand, [x, y - 0.16, z], collar], 0.014, { along: 14, around: 5 }), 0x4a2c1c);
  });
}

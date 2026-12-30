/** Bats, wild geese and butterflies: a body and wings that beat. */
import * as THREE from 'three';

import { flutters } from './Moves.js';
import { Passage } from './Passages.js';
import { ball, colour, cone, cutOut, join, mix, part, pill, string } from './ToyKit.js';

/**
 * A pair of wings drawn from the shoulder outwards. Many small faces let a wing bend.
 *
 * @param {number[][]} line the first point, then curves of a bend and an end
 * @param {number} tint
 * @param {{ thick?: number, stiff?: number, glow?: number, paint?: any, at?: number[] }} [look]
 */
function wing(line, tint, { thick = 0.012, stiff = 1, glow = 0, paint = null, at = [0, 0, 0] } = {}) {
  const shape = new THREE.Shape();
  shape.moveTo(line[0][0], line[0][1]);
  line.slice(1).forEach(([bendX, bendY, x, y]) => shape.quadraticCurveTo(bendX, bendY, x, y));
  return [1, -1].flatMap((side) => part(cutOut(shape, thick, thick * 0.5, { smooth: 7, soft: 1 }), tint, {
    at: [at[0] * side, at[1], at[2]],
    turn: [-Math.PI / 2, 0, 0],
    size: [side, 1, 1],
    glow,
    paint,
    sway: (point) => Math.max(0, point.x) ** 1.25 * stiff,
  }));
}

export function bat() {
  const hide = 0x6a4f96;
  const edge = [
    [0.04, 0.16], [0.26, 0.26, 0.5, 0.52], [1.1, 0.56, 1.52, 0.02], [1.2, 0.06, 1.12, -0.32],
    [0.92, -0.06, 0.74, -0.44], [0.55, -0.1, 0.35, -0.42], [0.24, -0.14, 0.04, -0.18],
  ];
  return [
    part(ball(0.19, 16, 12), hide, { size: [0.9, 0.9, 1.35] }),
    part(ball(0.16, 16, 12), hide, { at: [0, 0.1, 0.24] }),
    ...[-1, 1].flatMap((side) => [
      part(cone(0.065, 0.2, 10), hide, { at: [side * 0.1, 0.27, 0.22], turn: [0, 0, -side * 0.3] }),
      part(ball(0.032, 8, 6), 0xffd34d, { at: [side * 0.06, 0.13, 0.385], glow: 0.8 }),
    ]),
    wing(edge, 0x54407c),
  ].flat();
}

/** A Canada goose: black neck, white cheeks, brown wings. */
export function goose() {
  const [brown, dark, pale] = [0x8d755c, 0x241f22, 0xe9e2d6];
  const edge = [
    [0.06, 0.28], [0.9, 0.62, 1.86, -0.02], [1.66, -0.02, 1.72, -0.2],
    [1.46, -0.1, 1.46, -0.3], [1.24, -0.16, 1.16, -0.36], [0.6, -0.26, 0.06, -0.34],
  ];
  const [near, tip] = [colour(0xb09676), colour(0x5a483c)];
  return [
    part(pill(0.21, 0.55, 16), brown, { turn: [Math.PI / 2, 0, 0], size: [1, 1.1, 0.95] }),
    part(ball(0.2, 14, 12), pale, { at: [0, -0.06, -0.3], size: [0.9, 0.75, 1.5] }),
    part(string([[0, 0.05, 0.38], [0, 0.12, 0.72], [0, 0.16, 1.08]], 0.075), dark),
    part(ball(0.115, 14, 12), dark, { at: [0, 0.18, 1.18], size: [0.9, 0.95, 1.2] }),
    part(ball(0.09, 12, 10), 0xffffff, { at: [0, 0.13, 1.16], size: [1.22, 0.7, 0.8] }),
    part(cone(0.05, 0.17, 8), dark, { at: [0, 0.16, 1.38], turn: [Math.PI / 2, 0, 0] }),
    part(cone(0.16, 0.36, 10), dark, { at: [0, 0.02, -0.72], turn: [-Math.PI / 2, 0, 0], size: [1.2, 1, 0.35] }),
    wing(edge, brown, { thick: 0.03, paint: (at) => mix(near, tip, at.x * 0.85 - 0.25) }),
  ].flat();
}

export function butterfly() {
  const upper = [[0.02, 0.05], [0.12, 0.62, 0.62, 0.62], [0.9, 0.5, 0.6, 0.12], [0.4, -0.02, 0.02, -0.02]];
  const lower = [[0.02, -0.01], [0.42, 0.04, 0.52, -0.2], [0.56, -0.5, 0.3, -0.52], [0.12, -0.44, 0.02, -0.06]];
  const white = colour(0xffffff);
  const own = colour(0xf2f2f2);
  const rim = (at) => (Math.hypot(at.x - 0.3, at.y - 0.2) < 0.15 ? white : own);
  return [
    part(pill(0.035, 0.34, 8), 0x3a2f3f, { turn: [Math.PI / 2, 0, 0] }),
    part(ball(0.05, 10, 8), 0x3a2f3f, { at: [0, 0.01, 0.24] }),
    wing(upper, 0xffffff, { stiff: 2.4, glow: 0.3, paint: rim }),
    wing(lower, 0xffffff, { stiff: 2.0, glow: 0.3, paint: rim }),
  ].flat();
}

/** Many of one kind in one go. @param {{ parts: any, material: any, spots: number[][] }} flock */
function flock({ parts, material, spots }) {
  const mesh = new THREE.InstancedMesh(join(parts), material, spots.length);
  const place = new THREE.Matrix4();
  spots.forEach(([x, y, z, size = 1], index) => {
    mesh.setMatrixAt(index, place.makeScale(size, size, size).setPosition(x, y, z));
  });
  mesh.frustumCulled = false;
  return mesh;
}

/** Wild geese on their way south, in the shape of a V. */
export function geesePass({ wings }) {
  const spots = [[0, 0, 0]];
  for (let row = 1; row <= 4; row += 1) {
    [-1, 1].forEach((side) => {
      if (row < 4 || side < 0) spots.push([side * row * 2.05, row * 0.1, -row * 2.3]);
    });
  }
  const birds = flock({ parts: goose(), material: wings(4.4), spots });
  // They fly to the left, and we look up at the whole V.
  birds.rotation.set(-0.72, -Math.PI / 2 + 0.3, 0);
  birds.scale.setScalar(1.15);
  const visitor = new THREE.Group();
  visitor.add(birds);
  return new Passage({ visitor, path: [[1.4, 0.36], [0.1, 0.86], [-1.45, 0.62]], deep: 60, seconds: 28, rest: 70, first: 4, tilt: 0.3 });
}

/** Bats that cross the great moon. */
export function batsPass({ wings, random }) {
  const spots = Array.from({ length: 11 }, (_, index) => [
    (index - 5) * 1.35 + (random() - 0.5) * 1.6, (random() - 0.5) * 3.4, (random() - 0.5) * 3, 0.75 + random() * 0.55,
  ]);
  const bats = flock({ parts: bat(), material: wings(9.5), spots });
  bats.rotation.set(0.74, 0.35, 0);
  bats.scale.setScalar(1.5);
  const visitor = new THREE.Group();
  visitor.add(bats);
  return new Passage({
    visitor,
    path: [[-1.45, 0.3], [-0.3, 0.86], [1.5, 0.66]],
    deep: 58,
    seconds: 22,
    rest: 88,
    first: 2,
    tilt: 0,
    live: (time) => { bats.position.y = Math.sin(time * 1.3) * 0.7; },
  });
}

/** Butterflies that look for flowers on the little moon. */
export function butterflies({ wings }, tints = [0xffc23a, 0x6fc7ff, 0xff8fb8, 0xb58cff]) {
  const material = wings(7);
  const shape = join(butterfly());
  return tints.map((tint, index) => {
    const mesh = new THREE.InstancedMesh(shape, material, 1);
    mesh.setMatrixAt(0, new THREE.Matrix4());
    mesh.setColorAt(0, new THREE.Color(tint));
    return {
      mesh,
      at: { x: -3.2 + index * 3.1, z: 2.2 + (index % 2), size: 0.62 },
      move: flutters({ over: 1.5 + (index % 3) * 0.35, beat: index * 1.9 }),
    };
  });
}

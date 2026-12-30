/**
 * The shapes of the friends that fly round the planets.
 *
 * A friend is made like a toy: one shape, drawn in one go. On the wide wall it is as small
 * as a thumb, so there it has a light shape. Every planet shows the same shapes, so none of
 * them may free one: see PlanetEntity.js. A shape that nobody shows leaves the graphics
 * card, and comes back when somebody needs it.
 */
import * as THREE from 'three';

import { join, put, toyMaterial, withDetail } from './holidays/ToyKit.js';

/** No wind blows round the planets. */
const SPACE = Object.freeze({ uTime: { value: 0 }, uWind: { value: 0 }, uSun: { value: 1 } });
/** For every friend, all of it for a close look and the light shape. */
const shapes = new Map();
/** How many friends show a shape now. */
const shownBy = new WeakMap();

export const toyInSpace = (shape, renderer) => new THREE.Mesh(shape, toyMaterial(renderer, SPACE));

function takeDown(shape) {
  const others = (shownBy.get(shape) ?? 0) - 1;
  shownBy.set(shape, Math.max(0, others));
  if (others === 0) shape.dispose();
}

function putUp(friend, shape) {
  shownBy.set(shape, (shownBy.get(shape) ?? 0) + 1);
  friend.geometry = shape;
}

function shapesOf(name, toy, where, afar) {
  if (!shapes.has(name)) {
    const [near, far] = [1, afar].map((share) => {
      const shape = withDetail(share, () => join(put(toy(), where)));
      shape.userData.kidsGalaxyShared = true;
      return shape;
    });
    shapes.set(name, { near, far });
  }
  return shapes.get(name);
}

/**
 * @param {string} name friends with one name share their shapes
 * @param {() => import('./holidays/ToyKit.js').Part[]} toy
 * @param {{ at?: number[], turn?: number[], size?: number }} where
 * @param {any} renderer
 * @param {number} [afar] the share of its faces that is left on the wide wall
 */
export function toyFriend(name, toy, where, renderer, afar = 0.3) {
  const { far } = shapesOf(name, toy, where, afar);
  const friend = toyInSpace(far, renderer);
  putUp(friend, far);
  friend.userData.kidsGalaxyFriend = name;
  return friend;
}

/** Show all of a friend for a close look, and the light shape on the wide wall. */
export function showFriend(friend, close) {
  const own = shapes.get(friend.userData.kidsGalaxyFriend);
  if (!own) return;
  const before = friend.geometry;
  const next = close ? own.near : own.far;
  if (next === before) return;
  putUp(friend, next);
  takeDown(before);
}

/** The same friend once more, whole, for the printed card. */
export function copyOfFriend(friend) {
  const copy = friend.clone(true);
  copy.visible = true;
  const own = shapes.get(friend.userData.kidsGalaxyFriend);
  if (own) putUp(copy, own.near);
  return copy;
}

/** This friend is gone. Call it for every part of an object that leaves. */
export function letGoOfFriend({ geometry, userData }) {
  if (shapes.has(userData.kidsGalaxyFriend)) takeDown(geometry);
}

/**
 * The building blocks of the holiday scenes.
 *
 * A toy is a list of simple parts. Every part keeps its colour, its own light, its
 * shine and its share of the wind in its points, so a whole village becomes one shape
 * with one material, and the graphics card draws it in one go.
 */
import * as THREE from 'three';

import { studioEnvironment } from '../StudioEnvironment.js';

const UP = new THREE.Vector3(0, 1, 0);

/**
 * @typedef {object} Part
 * @property {any} geometry
 * @property {any} matrix where the part stands
 * @property {any} colour
 * @property {((at: any, facing: any, along: number, around: number) => any) | null} paint a
 *   colour for each point; along and around are its place on the map of the shape
 * @property {number} glow how bright it shines by itself
 * @property {any} lamp the colour of its own light
 * @property {number} beat 0 for a steady light, or the moment at which it twinkles
 * @property {number} shine 0 is felt, 1 is glass
 * @property {number} sway how far the wind moves its points
 */

/** @param {{ at?: number[], turn?: number[], size?: number | number[] }} [where] @returns {any} */
function placement({ at = [0, 0, 0], turn = [0, 0, 0], size = 1 } = {}) {
  const scale = typeof size === 'number' ? [size, size, size] : size;
  return new THREE.Matrix4().compose(
    new THREE.Vector3(...at),
    new THREE.Quaternion().setFromEuler(new THREE.Euler(turn[0], turn[1], turn[2])),
    new THREE.Vector3(...scale),
  );
}

/**
 * @param {any} geometry
 * @param {number} colour
 * @param {{ at?: number[], turn?: number[], size?: number | number[], glow?: number, lamp?: number,
 *   beat?: number, shine?: number, sway?: any, paint?: any }} [look] without a lamp it glows
 *   in its own colour
 * @returns {Part[]} a list, so that parts and toys go together the same way
 */
export function part(geometry, colour, look = {}) {
  const { glow = 0, beat = 0, shine = 0, sway = 0, paint = null } = look;
  const lamp = look.lamp === undefined ? null : new THREE.Color(look.lamp);
  return [{ geometry, matrix: placement(look), colour: new THREE.Color(colour), paint, glow, lamp, beat, shine, sway }];
}

/** Put a toy, or a list of toys, somewhere else. */
export function put(parts, where) {
  const move = where.isMatrix4 ? where : placement(where);
  return parts.flat().map((entry) => ({ ...entry, matrix: new THREE.Matrix4().multiplyMatrices(move, entry.matrix) }));
}

/** Stand something that is upright on the way from one point to the next. A share of 1 is the end of it. */
export function onTheWay(from, to, share = 1) {
  const [start, end] = [new THREE.Vector3(...from), new THREE.Vector3(...to)];
  const turn = new THREE.Quaternion().setFromUnitVectors(UP, end.clone().sub(start).normalize());
  return new THREE.Matrix4().compose(start.lerp(end, share), turn, new THREE.Vector3(1, 1, 1));
}

/** One shape out of many parts. */
export function join(parts) {
  const all = parts.flat();
  let points = 0;
  let corners = 0;
  all.forEach(({ geometry }) => {
    points += geometry.attributes.position.count;
    corners += geometry.index ? geometry.index.count : geometry.attributes.position.count;
  });
  const position = new Float32Array(points * 3);
  const normal = new Float32Array(points * 3);
  const color = new Float32Array(points * 3);
  const light = new Float32Array(points * 3);
  const finish = new Float32Array(points * 3);
  const index = new Uint32Array(corners);
  const [at, facing, local, localFacing] = Array.from({ length: 4 }, () => new THREE.Vector3());
  const facingMatrix = new THREE.Matrix3();
  let first = 0;
  let corner = 0;
  for (const { geometry, matrix, colour, paint, glow, lamp, beat, shine, sway } of all) {
    const places = geometry.attributes.position;
    const facings = geometry.attributes.normal;
    const map = geometry.attributes.uv;
    facingMatrix.getNormalMatrix(matrix);
    for (let point = 0; point < places.count; point += 1) {
      const to = first + point;
      local.fromBufferAttribute(places, point);
      localFacing.fromBufferAttribute(facings, point);
      at.copy(local).applyMatrix4(matrix).toArray(position, to * 3);
      facing.copy(localFacing).applyMatrix3(facingMatrix).normalize().toArray(normal, to * 3);
      const own = paint?.(local, localFacing, map.getX(point), map.getY(point)) || colour;
      own.toArray(color, to * 3);
      const shone = lamp || own;
      light[to * 3] = shone.r * glow;
      light[to * 3 + 1] = shone.g * glow;
      light[to * 3 + 2] = shone.b * glow;
      finish[to * 3] = beat;
      finish[to * 3 + 1] = shine;
      finish[to * 3 + 2] = typeof sway === 'function' ? sway(local) : sway;
    }
    const count = geometry.index ? geometry.index.count : places.count;
    for (let step = 0; step < count; step += 1) {
      index[corner + step] = first + (geometry.index ? geometry.index.getX(step) : step);
    }
    first += places.count;
    corner += count;
  }
  const whole = new THREE.BufferGeometry();
  whole.setAttribute('position', new THREE.BufferAttribute(position, 3));
  whole.setAttribute('normal', new THREE.BufferAttribute(normal, 3));
  whole.setAttribute('color', new THREE.BufferAttribute(color, 3));
  whole.setAttribute('light', new THREE.BufferAttribute(light, 3));
  whole.setAttribute('finish', new THREE.BufferAttribute(finish, 3));
  whole.setIndex(new THREE.BufferAttribute(index, 1));
  new Set(all.map(({ geometry }) => geometry)).forEach((geometry) => geometry.dispose());
  return whole;
}

const WIND = `
        float gust = sin(uTime * 1.1 + position.x * 0.7 + position.z * 0.4) + 0.4 * sin(uTime * 2.7 + position.x * 2.3);
        transformed.x += finish.z * gust * uWind;`;
/** Every bird of a flock has its own beat, and none is as stiff as a machine. */
const BEAT = (speed) => `
        float own = instanceMatrix[3].x * 1.7 + instanceMatrix[3].y * 2.9;
        float beat = sin(uTime * ${speed.toFixed(2)} + own - finish.z * 0.5);
        transformed.y += finish.z * (beat * 0.62 + 0.12);
        transformed.x *= 1.0 - 0.16 * finish.z * beat * beat;`;

/** The time that lights twinkle to and the strength of the wind, for every toy. */
export function toyClock() {
  return { uTime: { value: 0 }, uWind: { value: 1 }, uSun: { value: 1 } };
}

/**
 * Painted wood, felt and glass, in one material.
 *
 * @param {any} renderer
 * @param {ReturnType<typeof toyClock>} clock
 * @param {{ wings?: number }} [wish] beats of the wings; the share of the wind then says how
 *   far a point is from the body
 */
export function toyMaterial(renderer, clock, { wings = 0 } = {}) {
  const material = new THREE.MeshStandardMaterial({
    vertexColors: true,
    roughness: 0.82,
    metalness: 0,
    envMap: studioEnvironment(renderer),
    envMapIntensity: 0.42,
  });
  material.userData.kidsGalaxyToy = true;
  material.customProgramCacheKey = () => `kids-galaxy-toy-${wings}`;
  material.onBeforeCompile = (shader) => {
    Object.assign(shader.uniforms, clock);
    shader.vertexShader = shader.vertexShader
      .replace('#include <common>', `#include <common>
        attribute vec3 light;
        attribute vec3 finish;
        varying vec3 vLight;
        varying vec2 vFinish;
        uniform float uTime;
        uniform float uWind;`)
      .replace('#include <begin_vertex>', `#include <begin_vertex>
        vLight = light;
        vFinish = finish.xy;
        ${wings ? BEAT(wings) : WIND}`);
    shader.fragmentShader = shader.fragmentShader
      .replace('#include <common>', `#include <common>
        varying vec3 vLight;
        varying vec2 vFinish;
        uniform float uTime;
        uniform float uSun;`)
      .replace('#include <roughnessmap_fragment>', `#include <roughnessmap_fragment>
        roughnessFactor = mix(roughnessFactor, 0.16, vFinish.y);`)
      .replace('#include <emissivemap_fragment>', `#include <emissivemap_fragment>
        float beat = vFinish.x > 0.0 ? 0.74 + 0.26 * sin(uTime * 1.6 + vFinish.x * 6.2832) : 1.0;
        totalEmissiveRadiance += vLight * beat;`)
      .replace('#include <lights_fragment_end>', `#include <lights_fragment_end>
        reflectedLight.directDiffuse *= uSun;
        reflectedLight.directSpecular *= uSun;`);
  };
  return material;
}

/** The same numbers every time, so a scene looks the same after each start. */
export function seeded(seed) {
  let state = (seed * 7919 + 17) >>> 0;
  return () => {
    state = (Math.imul(state, 1664525) + 1013904223) >>> 0;
    return state / 4294967296;
  };
}

/** The share of the faces that the next shapes get. */
let detail = 1;

/** Build something with fewer faces than it asks for. */
export function withDetail(share, build) {
  detail = share;
  try {
    return build();
  } finally {
    detail = 1;
  }
}

/** How many faces a shape gets along one side. @param {number} many @param {number} [least] */
export const facets = (many, least = 1) => (detail === 1 ? many : Math.max(least, Math.round(many * detail)));

/** A toy is a hand high on the wall: a fifth fewer faces than asked look the same. */
const FINE = 0.8;
export const ball = (radius = 1, across = 24, high = 16) => new THREE.SphereGeometry(
  radius, facets(Math.max(6, Math.round(across * FINE)), 5), facets(Math.max(5, Math.round(high * FINE)), 4),
);
export const cone = (radius, height, across = 20, high = 1) => new THREE.ConeGeometry(
  radius, height, facets(across, 6), facets(high, Math.min(high, 5)),
);
export const post = (top, bottom, height, across = 12) => new THREE.CylinderGeometry(top, bottom, height, facets(across, 5));
export const box = (wide, high, deep) => new THREE.BoxGeometry(wide, high, deep);
export const pill = (radius, length, across = 12) => new THREE.CapsuleGeometry(radius, length, facets(6, 2), facets(across, 5));
export const ring = (radius, thick, around = 24, arc = Math.PI * 2) => new THREE.TorusGeometry(
  radius, thick, facets(8, 3), facets(around, 8), arc,
);

/** A box with soft edges. From afar it is a box. */
export function softBox(wide, high, deep, edge = 0.08) {
  if (detail < 1) return box(wide, high, deep);
  const shape = new THREE.Shape();
  const [x, y] = [wide / 2 - edge, high / 2 - edge];
  shape.absarc(x, y, edge, 0, Math.PI / 2);
  shape.absarc(-x, y, edge, Math.PI / 2, Math.PI);
  shape.absarc(-x, -y, edge, Math.PI, Math.PI * 1.5);
  shape.absarc(x, -y, edge, Math.PI * 1.5, Math.PI * 2);
  const geometry = new THREE.ExtrudeGeometry(shape, {
    depth: deep - edge * 2,
    bevelThickness: edge,
    bevelSize: edge,
    bevelOffset: -edge,
    bevelSegments: 2,
    curveSegments: 3,
  });
  geometry.translate(0, 0, -(deep / 2 - edge));
  return geometry;
}

/** A flat shape made thick, with soft edges. */
export function cutOut(shape, thick = 0.14, edge = 0.05, { smooth = 9, soft = 2 } = {}) {
  const geometry = new THREE.ExtrudeGeometry(shape, {
    depth: thick,
    bevelThickness: edge,
    bevelSize: edge,
    bevelOffset: -edge * 0.4,
    bevelSegments: facets(soft),
    curveSegments: facets(smooth, 2),
  });
  geometry.translate(0, 0, -thick / 2);
  return geometry;
}

/** A shape cut out of paper: for the many small things. It is seen from both sides. */
export function paperCut(shape, smooth = 4) {
  const front = new THREE.ShapeGeometry(shape, smooth);
  const { position, normal, uv } = front.attributes;
  const twice = (list) => new THREE.Float32BufferAttribute([...list.array, ...list.array], list.itemSize);
  const both = new THREE.BufferGeometry();
  both.setAttribute('position', twice(position));
  both.setAttribute('normal', new THREE.Float32BufferAttribute([...normal.array, ...[...normal.array].map((value) => -value)], 3));
  both.setAttribute('uv', twice(uv));
  const faces = [...front.index.array];
  both.setIndex([...faces, ...faces.map((corner) => corner + position.count).reverse()]);
  front.dispose();
  return both;
}

/** Turned on a lathe: pairs of a radius and a height, from the bottom up. */
export function turned(profile, across = 28, along = profile.length * 5) {
  const line = new THREE.SplineCurve(profile.map(([radius, height]) => new THREE.Vector2(radius, height)));
  return new THREE.LatheGeometry(line.getPoints(facets(along, profile.length)), facets(across, 9));
}

/** A round string along a line of points. */
export function string(points, thick, { around = 8, along = points.length * 4, closed = false } = {}) {
  const line = new THREE.CatmullRomCurve3(points.map((point) => new THREE.Vector3(...point)), closed);
  return new THREE.TubeGeometry(line, facets(along, points.length), thick, facets(around, 4), closed);
}

/** Move every point of a shape. */
export function shaped(geometry, change) {
  const places = geometry.attributes.position;
  const at = new THREE.Vector3();
  for (let point = 0; point < places.count; point += 1) {
    at.fromBufferAttribute(places, point);
    change(at);
    places.setXYZ(point, at.x, at.y, at.z);
  }
  geometry.computeVertexNormals();
  return geometry;
}

const mixed = new THREE.Color();
/** Something between two colours. The answer is used at once and then written over. */
export function mix(from, to, share) {
  return mixed.lerpColors(from, to, Math.min(1, Math.max(0, share)));
}

export const colour = (hex) => new THREE.Color(hex);
export { UP };

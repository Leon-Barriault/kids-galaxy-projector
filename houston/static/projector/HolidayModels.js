/**
 * Shared holiday shapes for the wall.
 *
 * Geometries and materials are built once per kind and reused by every
 * instance. Holiday decorations never cast shadows: the sun's cube map is the
 * frame-time budget.
 */
import * as THREE from 'three';

import {
  createThemeBodyGeometry,
  createThemeBodyMaterial,
} from './ThemeAsteroidFactory.js';
import { createAsteroidGeometry, easterEggColorFor } from './ThemeVisualFactory.js';

const geometries = new Map();
const materials = new Map();

function physical(color, extras = {}) {
  return new THREE.MeshPhysicalMaterial({
    color,
    roughness: 0.52,
    metalness: 0.004,
    clearcoat: 0.12,
    clearcoatRoughness: 0.55,
    ...extras,
  });
}

function cachedGeometry(kind, build) {
  if (!geometries.has(kind)) {
    const geometry = build();
    geometry.userData.kidsGalaxyShared = true;
    geometry.userData.kidsGalaxyHolidayKind = kind;
    geometries.set(kind, geometry);
  }
  return geometries.get(kind);
}

function cachedMaterial(kind, build) {
  if (!materials.has(kind)) {
    const material = build();
    material.userData.kidsGalaxyShared = true;
    materials.set(kind, material);
  }
  return materials.get(kind);
}

function mapleLeafGeometry(radius) {
  return createThemeBodyGeometry('maple-leaf', radius);
}

function fleurGeometry(radius) {
  return createThemeBodyGeometry('fleur-de-lis', radius);
}

function heartGeometry(radius) {
  return createThemeBodyGeometry('heart', radius);
}

function petalGeometry() {
  const shape = new THREE.Shape();
  shape.moveTo(0, 0.18);
  shape.bezierCurveTo(0.16, 0.16, 0.18, -0.04, 0, -0.2);
  shape.bezierCurveTo(-0.18, -0.04, -0.16, 0.16, 0, 0.18);
  const geometry = new THREE.ShapeGeometry(shape, 8);
  geometry.userData.kidsGalaxyHolidayPetal = true;
  return geometry;
}

function snowflakeGeometry() {
  const group = [];
  for (let arm = 0; arm < 6; arm += 1) {
    const spoke = new THREE.BoxGeometry(0.04, 0.42, 0.03);
    spoke.rotateZ((arm * Math.PI) / 3);
    group.push(spoke);
  }
  const merged = mergeBoxes(group);
  group.forEach((geometry) => geometry.dispose());
  return merged;
}

function mergeBoxes(parts) {
  const expanded = parts.map((geometry) => (geometry.index ? geometry.toNonIndexed() : geometry));
  let count = 0;
  expanded.forEach((geometry) => {
    count += geometry.getAttribute('position').count;
  });
  const positions = new Float32Array(count * 3);
  const normals = new Float32Array(count * 3);
  let vertex = 0;
  expanded.forEach((geometry, index) => {
    const position = geometry.getAttribute('position');
    const normal = geometry.getAttribute('normal');
    for (let i = 0; i < position.count; i += 1) {
      const offset = (vertex + i) * 3;
      positions[offset] = position.getX(i);
      positions[offset + 1] = position.getY(i);
      positions[offset + 2] = position.getZ(i);
      normals[offset] = normal.getX(i);
      normals[offset + 1] = normal.getY(i);
      normals[offset + 2] = normal.getZ(i);
    }
    vertex += position.count;
    if (expanded[index] !== parts[index]) geometry.dispose();
  });
  const merged = new THREE.BufferGeometry();
  merged.setAttribute('position', new THREE.BufferAttribute(positions, 3));
  merged.setAttribute('normal', new THREE.BufferAttribute(normals, 3));
  return merged;
}

function poppyGeometry() {
  const petal = new THREE.CircleGeometry(0.28, 10);
  const petals = [];
  for (let index = 0; index < 5; index += 1) {
    const copy = petal.clone();
    copy.rotateZ((index * Math.PI * 2) / 5);
    copy.translate(0, 0.16, 0);
    petals.push(copy);
  }
  petal.dispose();
  const bloom = mergeBoxes(petals);
  petals.forEach((geometry) => geometry.dispose());
  return bloom;
}

function poppyHeartGeometry() {
  return new THREE.CircleGeometry(0.1, 10);
}

function wheatGeometry() {
  const stalk = new THREE.CylinderGeometry(0.025, 0.03, 0.7, 6);
  stalk.translate(0, 0.1, 0);
  const head = new THREE.SphereGeometry(0.09, 8, 6);
  head.scale(0.7, 1.6, 0.7);
  head.translate(0, 0.52, 0);
  const merged = mergeBoxes([stalk, head]);
  stalk.dispose();
  head.dispose();
  return merged;
}

function ribbonGeometry() {
  const geometry = new THREE.TorusGeometry(0.22, 0.045, 8, 18, Math.PI * 1.35);
  geometry.rotateX(Math.PI / 2);
  return geometry;
}

function sparkGeometry() {
  const geometry = new THREE.OctahedronGeometry(0.16, 0);
  geometry.scale(0.55, 1.15, 0.55);
  return geometry;
}

function candyGeometry() {
  const geometry = new THREE.CylinderGeometry(0.08, 0.08, 0.42, 10);
  geometry.rotateZ(Math.PI / 2);
  return geometry;
}

function ghostGeometry() {
  const geometry = new THREE.SphereGeometry(0.22, 14, 12);
  geometry.scale(1, 1.25, 0.9);
  return geometry;
}

function chickGeometry() {
  const geometry = new THREE.SphereGeometry(0.16, 12, 10);
  geometry.scale(1, 0.92, 1.05);
  return geometry;
}

function flowerGeometry() {
  const bloom = new THREE.SphereGeometry(0.12, 10, 8);
  bloom.scale(1.3, 0.45, 1.3);
  return bloom;
}

const KIND_GEOMETRY = {
  egg: () => createAsteroidGeometry('easter', 0.28),
  pumpkin: () => createThemeBodyGeometry('pumpkin', 0.28),
  'jack-o-lantern': () => createThemeBodyGeometry('jack-o-lantern', 0.28),
  ornament: () => createThemeBodyGeometry('ornament', 0.22),
  'gold-orb': () => createThemeBodyGeometry('gold-orb', 0.2),
  'silver-orb': () => createThemeBodyGeometry('silver-orb', 0.2),
  'maple-leaf': () => mapleLeafGeometry(0.34),
  'fleur-de-lis': () => fleurGeometry(0.34),
  heart: () => heartGeometry(0.28),
  petal: petalGeometry,
  snowflake: snowflakeGeometry,
  poppy: poppyGeometry,
  'poppy-heart': poppyHeartGeometry,
  wheat: wheatGeometry,
  ribbon: ribbonGeometry,
  spark: sparkGeometry,
  candy: candyGeometry,
  ghost: ghostGeometry,
  chick: chickGeometry,
  flower: flowerGeometry,
  gift: () => new THREE.BoxGeometry(0.28, 0.24, 0.28),
};

const KIND_MATERIAL = {
  egg: () => createThemeBodyMaterial('easter-egg'),
  pumpkin: () => createThemeBodyMaterial('pumpkin'),
  'jack-o-lantern': () => createThemeBodyMaterial('jack-o-lantern'),
  ornament: () => createThemeBodyMaterial('ornament'),
  'gold-orb': () => createThemeBodyMaterial('gold-orb'),
  'silver-orb': () => createThemeBodyMaterial('silver-orb'),
  'maple-leaf': () => createThemeBodyMaterial('maple-leaf'),
  'fleur-de-lis': () => createThemeBodyMaterial('fleur-de-lis'),
  heart: () => createThemeBodyMaterial('heart'),
  petal: () => physical(0xffc1dc, { side: THREE.DoubleSide, roughness: 0.6 }),
  snowflake: () => physical(0xf4f8ff, { roughness: 0.28, metalness: 0.08 }),
  poppy: () => physical(0xc81e32, { side: THREE.DoubleSide, roughness: 0.58 }),
  'poppy-heart': () => physical(0x1a1014, { side: THREE.DoubleSide, roughness: 0.7 }),
  wheat: () => physical(0xd9a441, { roughness: 0.7 }),
  ribbon: () => physical(0xffffff, { roughness: 0.4 }),
  spark: () => physical(0xffe08a, { roughness: 0.22, metalness: 0.18, emissive: 0x5a3a00, emissiveIntensity: 0.18 }),
  candy: () => physical(0xff4f6d, { roughness: 0.35 }),
  ghost: () => physical(0xe8f0ff, { roughness: 0.7, transparent: true, opacity: 0.82 }),
  chick: () => physical(0xffe066, { roughness: 0.55 }),
  flower: () => physical(0xff9ec8, { roughness: 0.5 }),
  gift: () => physical(0xd62f3e, { roughness: 0.48 }),
};

export function holidayGeometry(kind) {
  const build = KIND_GEOMETRY[kind];
  if (!build) throw new Error(`Unknown holiday kind: ${kind}`);
  return cachedGeometry(kind, build);
}

export function holidayMaterial(kind) {
  const build = KIND_MATERIAL[kind];
  if (!build) throw new Error(`Unknown holiday material: ${kind}`);
  return cachedMaterial(kind, build);
}

export function holidayInstanceColor(kind, index) {
  if (kind === 'egg') return easterEggColorFor(index);
  if (kind === 'ornament') {
    const palette = [0xd62f3e, 0x2f9d58, 0xffd05a, 0xf6f8ff];
    return new THREE.Color(palette[Math.abs(index) % palette.length]);
  }
  if (kind === 'maple-leaf') {
    const palette = [0xd82333, 0xe07a2f, 0xc9a227, 0xb71f2d];
    return new THREE.Color(palette[Math.abs(index) % palette.length]);
  }
  if (kind === 'petal') {
    const palette = [0xffc1dc, 0xffe6f2, 0xffd0ea, 0xf7b7d4];
    return new THREE.Color(palette[Math.abs(index) % palette.length]);
  }
  if (kind === 'ribbon') {
    const palette = [0xffffff, 0x79b5ff, 0xff6b6b];
    return new THREE.Color(palette[Math.abs(index) % palette.length]);
  }
  if (kind === 'flower') {
    const palette = [0xff9ec8, 0xffe08a, 0xc8b4ff, 0xaeefff];
    return new THREE.Color(palette[Math.abs(index) % palette.length]);
  }
  return null;
}

function addMesh(group, geometry, material, x, y, z, scale = null) {
  const mesh = new THREE.Mesh(geometry, material);
  mesh.position.set(x, y, z);
  if (scale) mesh.scale.set(scale[0], scale[1], scale[2]);
  mesh.castShadow = false;
  mesh.receiveShadow = false;
  group.add(mesh);
  return mesh;
}

/** A small hopping bunny that stays beside the gallery, never on a drawing. */
export function createHolidayBunny() {
  const group = new THREE.Group();
  group.userData.kidsGalaxyHolidayKind = 'bunny';
  const fur = cachedMaterial('bunny-fur', () => physical(0xf8f7f3, { roughness: 0.58 }));
  const pink = cachedMaterial('bunny-pink', () => physical(0xf5a9bd, { roughness: 0.54 }));
  const eye = cachedMaterial('bunny-eye', () => physical(0x22242a, { roughness: 0.38 }));
  const body = cachedGeometry('bunny-body', () => new THREE.SphereGeometry(0.16, 12, 10));
  const ear = cachedGeometry('bunny-ear', () => new THREE.SphereGeometry(0.07, 10, 8));
  addMesh(group, body, fur, 0, 0, 0, [1, 1.18, 0.92]);
  addMesh(group, body, fur, 0, 0.2, 0.02, [0.78, 0.78, 0.78]);
  addMesh(group, ear, fur, -0.06, 0.4, 0, [0.55, 1.7, 0.45]);
  addMesh(group, ear, fur, 0.06, 0.4, 0, [0.55, 1.7, 0.45]);
  addMesh(group, ear, pink, -0.06, 0.41, 0.03, [0.32, 1.35, 0.22]);
  addMesh(group, ear, pink, 0.06, 0.41, 0.03, [0.32, 1.35, 0.22]);
  addMesh(group, ear, eye, -0.045, 0.22, 0.11, [0.22, 0.22, 0.22]);
  addMesh(group, ear, eye, 0.045, 0.22, 0.11, [0.22, 0.22, 0.22]);
  return group;
}

/** A small bat silhouette for Halloween sky motion. */
export function createHolidayBat() {
  const group = new THREE.Group();
  group.userData.kidsGalaxyHolidayKind = 'bat';
  const hide = cachedMaterial('bat-hide', () => physical(0x2a1838, { roughness: 0.7 }));
  const body = cachedGeometry('bat-body', () => new THREE.SphereGeometry(0.08, 10, 8));
  const wing = cachedGeometry('bat-wing', () => {
    const geometry = new THREE.CircleGeometry(0.2, 8, 0, Math.PI);
    geometry.rotateX(Math.PI / 2);
    return geometry;
  });
  addMesh(group, body, hide, 0, 0, 0, [1.1, 0.8, 1.3]);
  addMesh(group, wing, hide, -0.16, 0, 0, [1, 1, 0.7]);
  addMesh(group, wing, hide, 0.16, 0, 0, [-1, 1, 0.7]);
  return group;
}

export function createHolidayFigure(kind) {
  if (kind === 'bunny') return createHolidayBunny();
  if (kind === 'bat') return createHolidayBat();
  return null;
}

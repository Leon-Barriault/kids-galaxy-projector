/**
 * Two shapes for one planet.
 *
 * The full body carries every brush stroke in its points. In the wide view all
 * twelve planets are on the wall and each is only as wide as a hand, so drawing
 * the full one there costs a lot and shows nothing more. The light body is every
 * fourth point of the full one, and the light still falls on every stroke: the
 * directions of the full surface are kept in a picture that both bodies use.
 */
import * as THREE from 'three';

import { weldSeamAndPoleNormals } from './BeveledPatchRelief.js';

const STEP = 4;

/** Both bodies are grids like the one SphereGeometry makes. */
function gridOf(geometry) {
  const { widthSegments, heightSegments } = geometry?.parameters ?? {};
  const points = geometry?.attributes?.position?.count;
  return points === (widthSegments + 1) * (heightSegments + 1)
    ? { columns: widthSegments, rows: heightSegments }
    : null;
}

/**
 * Which way the surface faces at every point of the full body, as a picture.
 *
 * @param {any} full a body from buildBeveledReliefGeometry, after every change of shape
 */
export function pictureOfNormals(full) {
  const grid = gridOf(full);
  if (!grid) return null;
  const [width, height] = [grid.columns + 1, grid.rows + 1];
  const normal = full.attributes.normal;
  const pixels = new Uint16Array(width * height * 4);
  const half = THREE.DataUtils.toHalfFloat;
  const opaque = half(1);
  for (let row = 0; row < height; row += 1) {
    for (let column = 0; column < width; column += 1) {
      const point = row * width + column;
      // Row 0 is the north pole, which a texture keeps at its top edge.
      const pixel = ((height - 1 - row) * width + column) * 4;
      pixels[pixel] = half(normal.getX(point) * 0.5 + 0.5);
      pixels[pixel + 1] = half(normal.getY(point) * 0.5 + 0.5);
      pixels[pixel + 2] = half(normal.getZ(point) * 0.5 + 0.5);
      pixels[pixel + 3] = opaque;
    }
  }
  const texture = new THREE.DataTexture(pixels, width, height, THREE.RGBAFormat, THREE.HalfFloatType);
  texture.magFilter = THREE.LinearFilter;
  texture.minFilter = THREE.LinearMipmapLinearFilter;
  texture.generateMipmaps = true;
  texture.anisotropy = 4;
  // A point of the grid lies in the middle of its pixel, not on the pixel's edge.
  texture.repeat.set(grid.columns / width, grid.rows / height);
  texture.offset.set(0.5 / width, 0.5 / height);
  texture.needsUpdate = true;
  return texture;
}

/** The same planet with one point in sixteen. */
export function createLightBody(full) {
  const grid = gridOf(full);
  if (!grid || grid.columns % STEP || grid.rows % STEP) return null;
  const [columns, rows] = [grid.columns / STEP, grid.rows / STEP];
  const source = full.attributes;
  const positions = new Float32Array((columns + 1) * (rows + 1) * 3);
  const uvs = new Float32Array((columns + 1) * (rows + 1) * 2);
  const indices = [];
  for (let row = 0; row <= rows; row += 1) {
    for (let column = 0; column <= columns; column += 1) {
      const from = row * STEP * (grid.columns + 1) + column * STEP;
      const to = row * (columns + 1) + column;
      for (let axis = 0; axis < 3; axis += 1) positions[to * 3 + axis] = source.position.array[from * 3 + axis];
      uvs[to * 2] = source.uv.array[from * 2];
      uvs[to * 2 + 1] = source.uv.array[from * 2 + 1];
      if (row === rows || column === columns) continue;
      const [here, below] = [to, to + columns + 1];
      if (row > 0) indices.push(here + 1, here, below + 1);
      if (row < rows - 1) indices.push(here, below, below + 1);
    }
  }
  const light = new THREE.BufferGeometry();
  light.setAttribute('position', new THREE.BufferAttribute(positions, 3));
  light.setAttribute('uv', new THREE.BufferAttribute(uvs, 2));
  light.setAttribute('uv1', light.attributes.uv);
  light.setIndex(indices);
  light.computeVertexNormals();
  weldSeamAndPoleNormals(light, columns, rows);
  light.boundingSphere = full.boundingSphere?.clone() ?? null;
  light.parameters = { ...full.parameters, widthSegments: columns, heightSegments: rows };
  // The same planet, so everything that is known about the full body holds here.
  Object.assign(light.userData, full.userData);
  return light;
}

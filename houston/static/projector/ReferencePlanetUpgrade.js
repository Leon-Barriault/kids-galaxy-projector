import * as THREE from 'three';

import { enableShadows } from './PlanetShadows.js';
import { createWhiteBunny, normalizeTheme } from './ThemeVisualFactory.js';

/**
 * Almost-imperceptible molded body softness on the high-fidelity sphere.
 *
 * @param {import('./PlanetEntity.js').PlanetEntity} entity
 * @param {any} geometry
 * @returns {any}
 */
export function applyHandmadeSoftness(entity, geometry) {
  if (geometry.userData.kidsGalaxyReferenceBody) return geometry;
  const position = geometry.getAttribute('position');
  const vertex = new THREE.Vector3();
  const normal = new THREE.Vector3();
  const seed = entity.animator.hashId(`${entity.id}-reference-body`);
  const phaseA = ((seed >>> 3) & 0xff) / 255 * Math.PI * 2;
  const phaseB = ((seed >>> 11) & 0xff) / 255 * Math.PI * 2;

  for (let index = 0; index < position.count; index += 1) {
    vertex.fromBufferAttribute(position, index);
    normal.copy(vertex).normalize();
    const variation =
      Math.sin(normal.x * 2.35 + normal.z * 1.45 + phaseA) * 0.0035 +
      Math.sin(normal.y * 2.7 - normal.x * 1.15 + phaseB) * 0.0028 +
      Math.sin((normal.x + normal.y + normal.z) * 3.1 + phaseA * 0.5) * 0.0018;
    vertex.multiplyScalar(1 + variation);
    position.setXYZ(index, vertex.x, vertex.y, vertex.z);
  }

  position.needsUpdate = true;
  geometry.computeVertexNormals();
  geometry.userData.kidsGalaxyReferenceBody = true;
  geometry.userData.kidsGalaxyHandmadeSoftness = true;
  geometry.userData.handmadeVariation = 0.0081;
  return geometry;
}

/**
 * Easter companion substitution. Christmas owns the Santa suit; Halloween
 * replacement stays with the high-fidelity holiday pass.
 *
 * @param {import('./PlanetEntity.js').PlanetEntity} entity
 * @param {string | undefined} theme
 */
export function syncEasterBunnies(entity, theme) {
  const easter = normalizeTheme(theme) === 'easter';
  entity.companions.forEach((record) => {
    if (record.type !== 'astronaut') return;
    // Christmas owns the Santa suit. This pass only swaps the Easter bunny.
    if (!easter && record.object?.userData?.kidsGalaxySanta) return;
    const isBunny = Boolean(record.object?.userData?.kidsGalaxyWhiteBunny);
    const isWitch = Boolean(record.object?.userData?.kidsGalaxyWitchOnBroom);

    const { visible } = record.object;
    if (easter && !isBunny) {
      entity.disposeObject(record.object);
      record.object = Object.assign(createWhiteBunny(), { visible });
      enableShadows(record.object);
      entity.scene.add(record.object);
      return;
    }

    if (!easter && isBunny) {
      entity.disposeObject(record.object);
      record.object = Object.assign(entity.createCompanion('astronaut'), { visible });
      enableShadows(record.object);
      entity.scene.add(record.object);
      return;
    }

    // Halloween replacement is owned by HighFidelityPlanetFeatures.
    if (isWitch) enableShadows(record.object);
  });
}

import * as THREE from 'three';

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

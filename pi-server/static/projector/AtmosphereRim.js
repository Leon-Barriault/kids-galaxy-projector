import * as THREE from 'three';

import { bodyRadiusOf } from './BeveledPatchRelief.js';

const RIM_VERTEX = `
  varying vec3 vNormal;
  varying vec3 vView;
  void main() {
    vec4 world = modelMatrix * vec4(position, 1.0);
    vNormal = normalize(mat3(modelMatrix) * normal);
    vView = normalize(cameraPosition - world.xyz);
    gl_Position = projectionMatrix * viewMatrix * world;
  }
`;

const RIM_FRAGMENT = `
  varying vec3 vNormal;
  varying vec3 vView;
  uniform vec3 uColor;
  uniform float uStrength;
  void main() {
    float fresnel = pow(1.0 - abs(dot(normalize(vNormal), normalize(vView))), 2.4);
    gl_FragColor = vec4(uColor, fresnel * uStrength);
  }
`;

function rimColour(entity) {
  const hex = entity.bodyColor || entity.drawingManifest?.background_color || '#8ec8ff';
  return new THREE.Color(hex);
}

/**
 * Soft atmosphere around a kid planet. Additive, no shadows, cheap enough
 * for a full gallery.
 *
 * @param {import('./PlanetEntity.js').PlanetEntity} entity
 */
export function attachAtmosphereRim(entity) {
  if (!entity?.mesh || entity.disposed) return null;
  detachAtmosphereRim(entity);

  const radius = bodyRadiusOf(entity) * 1.08;
  const material = new THREE.ShaderMaterial({
    uniforms: {
      uColor: { value: rimColour(entity) },
      uStrength: { value: 0.58 },
    },
    vertexShader: RIM_VERTEX,
    fragmentShader: RIM_FRAGMENT,
    transparent: true,
    depthWrite: false,
    blending: THREE.AdditiveBlending,
    side: THREE.BackSide,
  });
  const rim = new THREE.Mesh(new THREE.SphereGeometry(radius, 32, 24), material);
  rim.userData.kidsGalaxyAtmosphereRim = true;
  rim.castShadow = false;
  rim.receiveShadow = false;
  rim.renderOrder = 3;
  entity.mesh.add(rim);
  entity.atmosphereRim = rim;
  return rim;
}

/** @param {import('./PlanetEntity.js').PlanetEntity} entity */
export function detachAtmosphereRim(entity) {
  const rim = entity?.atmosphereRim;
  if (!rim) return;
  entity.mesh.remove(rim);
  rim.geometry?.dispose();
  rim.material?.dispose();
  entity.atmosphereRim = null;
}

/**
 * @param {import('./PlanetEntity.js').PlanetEntity} entity
 * @param {{ theme?: string } | null} behavior
 */
export function tuneAtmosphereRim(entity, behavior = {}) {
  const rim = entity?.atmosphereRim;
  if (!rim?.material?.uniforms) return;
  const night = behavior?.theme === 'night-sky' || behavior?.theme === 'remembrance-day';
  rim.material.uniforms.uStrength.value = night ? 0.26 : 0.58;
}

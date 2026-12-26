import * as THREE from 'three';

import { bodyRadiusOf } from './BeveledPatchRelief.js';

/** How far the air reaches above the ground, as a share of the planet. */
const DEPTH = 0.2;
const DAY_STRENGTH = 0.42;
const NIGHT_STRENGTH = 0.2;
const SKY_BLUE = 0x6fb4ff;

const VERTEX = `
  varying vec3 vWorld;
  varying vec3 vCentre;
  varying float vScale;
  void main() {
    vec4 world = modelMatrix * vec4(position, 1.0);
    vWorld = world.xyz;
    vCentre = modelMatrix[3].xyz;
    vScale = length(modelMatrix[0].xyz);
    gl_Position = projectionMatrix * viewMatrix * world;
  }
`;

// Light in the air: brightest at the ground, nothing at the top, and only where
// the sun reaches. It is measured where the line of sight passes nearest to the
// planet, so there is no hard outline.
const FRAGMENT = `
  varying vec3 vWorld;
  varying vec3 vCentre;
  varying float vScale;
  uniform vec3 uColour;
  uniform float uStrength;
  uniform float uGround;
  void main() {
    vec3 look = normalize(vWorld - cameraPosition);
    vec3 nearest = cameraPosition + look * dot(vCentre - cameraPosition, look) - vCentre;
    float ground = uGround * vScale;
    float height = (length(nearest) - ground) / (ground * ${DEPTH.toFixed(2)});
    if (height > 1.0) discard;
    float air = height < 0.0 ? 1.0 : exp(-height * 5.5) * (1.0 - height);
    // The sun is at the middle of the galaxy.
    float day = smoothstep(-0.55, 0.75, dot(normalize(nearest + 1e-5), normalize(1e-4 - vCentre)));
    float light = air * uStrength * (0.10 + 1.25 * day);
    gl_FragColor = vec4(uColour * light, 1.0);
    #include <tonemapping_fragment>
    #include <colorspace_fragment>
  }
`;

/** Mostly sky blue, leaning towards the colour the child chose. */
function airColour(entity) {
  const body = new THREE.Color(entity.bodyColor || entity.drawingManifest?.background_color || '#8ec8ff');
  const { h, s } = body.getHSL({ h: 0, s: 0, l: 0 });
  const own = new THREE.Color().setHSL(h, Math.min(0.9, s + 0.1), 0.62);
  return new THREE.Color(SKY_BLUE).lerp(own, s > 0.15 ? 0.5 : 0.1);
}

/**
 * A thin layer of air around a kid planet, lit by the sun. It belongs to the wall:
 * the printed card has a rim of its own, see CardLight.js.
 *
 * @param {import('./PlanetEntity.js').PlanetEntity} entity
 */
export function attachAtmosphereRim(entity) {
  if (!entity?.mesh || entity.disposed) return null;
  detachAtmosphereRim(entity);

  const ground = bodyRadiusOf(entity) * 1.012;
  const rim = new THREE.Mesh(
    // Few faces are enough: the shader draws the air, the ball only makes room.
    new THREE.SphereGeometry(ground * (1 + DEPTH) * 1.03, 32, 20),
    new THREE.ShaderMaterial({
      uniforms: {
        uColour: { value: airColour(entity) },
        uStrength: { value: DAY_STRENGTH },
        uGround: { value: ground },
      },
      vertexShader: VERTEX,
      fragmentShader: FRAGMENT,
      transparent: true,
      depthWrite: false,
      blending: THREE.AdditiveBlending,
      // The far half of the ball: the planet itself hides everything but the edge.
      side: THREE.BackSide,
    }),
  );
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

/** Night sky and Remembrance Day keep the light low. */
export function isQuietNight(theme) {
  return theme === 'night-sky' || theme === 'remembrance-day';
}

/**
 * @param {import('./PlanetEntity.js').PlanetEntity} entity
 * @param {{ theme?: string } | null} behavior
 */
export function tuneAtmosphereRim(entity, behavior = {}) {
  const strength = entity?.atmosphereRim?.material?.uniforms?.uStrength;
  if (strength) strength.value = isQuietNight(behavior?.theme) ? NIGHT_STRENGTH : DAY_STRENGTH;
}

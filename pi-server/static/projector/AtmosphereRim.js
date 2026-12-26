import * as THREE from 'three';

import { bodyRadiusOf } from './BeveledPatchRelief.js';

/** How far the air reaches above the ground, as a share of the planet. */
const DEPTH = 0.2;

const VERTEX = `
  varying vec3 vWorld; varying vec3 vCentre; varying float vRadius;
  void main() {
    vec4 world = modelMatrix * vec4(position, 1.0); vWorld = world.xyz; vCentre = modelMatrix[3].xyz; vRadius = length(modelMatrix[0].xyz);
    gl_Position = projectionMatrix * viewMatrix * world;
  }
`;
/**
 * Light in the air: brightest at the ground, nothing at the top, and only where
 * the sun reaches. Measured along the line of sight, so there is no hard ring.
 */
const FRAGMENT = `
  varying vec3 vWorld; varying vec3 vCentre; varying float vRadius;
  uniform vec3 uColor; uniform float uStrength; uniform float uBody; uniform float uDepth;
  void main() {
    vec3 ray = normalize(vWorld - cameraPosition), toCentre = vCentre - cameraPosition;
    vec3 nearest = cameraPosition + ray * dot(toCentre, ray) - vCentre;
    float body = uBody * vRadius, height = (length(nearest) - body) / (body * uDepth);
    if (height > 1.0) discard;
    float air = height < 0.0 ? 1.0 : exp(-height * 5.5) * (1.0 - height);
    float day = smoothstep(-0.55, 0.75, dot(normalize(nearest + 1e-5), normalize(vec3(1e-4) - vCentre)));
    gl_FragColor = vec4(uColor * air * uStrength * (0.10 + 1.25 * day), 1.0);
    #include <tonemapping_fragment>
    #include <colorspace_fragment>
  }
`;
/** Mostly sky blue, leaning towards the colour the child chose. */
function airColour(entity) {
  const body = new THREE.Color(entity.bodyColor || entity.drawingManifest?.background_color || '#8ec8ff');
  const hsl = body.getHSL({ h: 0, s: 0, l: 0 });
  const own = new THREE.Color().setHSL(hsl.h, Math.min(0.9, hsl.s + 0.1), 0.62);
  return new THREE.Color(0x6fb4ff).lerp(own, hsl.s > 0.15 ? 0.5 : 0.1);
}

export function attachAtmosphereRim(entity) {
  if (!entity?.mesh || entity.disposed) return null;
  detachAtmosphereRim(entity);
  const body = bodyRadiusOf(entity) * 1.012;
  const uniforms = { uColor: { value: airColour(entity) }, uStrength: { value: 0.42 }, uBody: { value: body }, uDepth: { value: DEPTH } };
  const shared = { uniforms, vertexShader: VERTEX, transparent: true, depthWrite: false, blending: THREE.AdditiveBlending };
  const rim = new THREE.Mesh(new THREE.SphereGeometry(body * (1 + DEPTH) * 1.01, 64, 40), new THREE.ShaderMaterial({ ...shared, fragmentShader: FRAGMENT, side: THREE.BackSide }));
  rim.userData.kidsGalaxyAtmosphereRim = true;
  rim.renderOrder = 3;
  entity.mesh.add(rim);
  entity.atmosphereRim = rim;
  return rim;
}

export function detachAtmosphereRim(entity) {
  const rim = entity?.atmosphereRim;
  if (!rim) return;
  entity.mesh.remove(rim);
  rim.traverse((part) => { part.geometry?.dispose(); part.material?.dispose(); });
  entity.atmosphereRim = null;
}

export function tuneAtmosphereRim(entity, behavior = {}) {
  const uniforms = entity?.atmosphereRim?.material?.uniforms;
  if (!uniforms) return;
  uniforms.uStrength.value = behavior?.theme === 'night-sky' || behavior?.theme === 'remembrance-day' ? 0.2 : 0.42;
}

import * as THREE from 'three';

import { NOISE, PaintedOnce } from './PaintedOnce.js';

export const SUN_RADIUS = 2;
/** The light around the sun reaches this far, in radii. */
const CORONA_REACH = 4.4;
/** And a thin veil of it lies over what stands in front, as in a photograph. */
const VEIL_REACH = 3.2;

// Two layers of fire cells and one of dark spots.
const FIRE = `
  varying vec2 vUv;
  ${NOISE}
  void main() {
    vec3 at = directionAt(vUv) * 3.4;
    vec3 stir = vec3(fbm(at), fbm(at + 5.2), fbm(at + 9.7)) - 0.5;
    float cells = fbm(at * 3.2 + stir * 3.0);
    float others = fbm(at * 3.4 + stir * 2.6 + 41.0);
    float spots = fbm(at * 0.9 + stir + 21.0);
    gl_FragColor = vec4(cells, others, spots, 1.0);
  }
`;

const SURFACE_VERTEX = `
  varying vec2 vUv;
  varying vec3 vFacing;
  varying vec3 vView;
  void main() {
    vUv = uv;
    vec4 world = modelMatrix * vec4(position, 1.0);
    vFacing = normalize(mat3(modelMatrix) * normal);
    vView = normalize(cameraPosition - world.xyz);
    gl_Position = projectionMatrix * viewMatrix * world;
  }
`;

// The two layers drift past each other, so the cells keep changing.
const SURFACE_FRAGMENT = `
  varying vec2 vUv;
  varying vec3 vFacing;
  varying vec3 vView;
  uniform sampler2D uFire;
  uniform float uTime;
  void main() {
    float drift = uTime * 0.0011;
    vec3 stir = texture2D(uFire, vec2(vUv.x - drift * 0.6, vUv.y)).rgb;
    float cells = texture2D(uFire, vUv + vec2(drift, (stir.g - 0.5) * 0.02)).r;
    float others = texture2D(uFire, vUv + vec2(0.37 - drift * 1.4, (stir.r - 0.5) * 0.02)).g;
    float heat = 0.55 + (cells + others) * 0.375 - smoothstep(0.60, 0.72, stir.b) * 0.42;
    vec3 ember = vec3(0.86, 0.13, 0.01);
    vec3 gold = vec3(1.0, 0.42, 0.05);
    vec3 white = vec3(1.0, 0.80, 0.42);
    vec3 colour = mix(ember, gold, smoothstep(0.38, 0.78, heat));
    colour = mix(colour, white, smoothstep(0.80, 1.12, heat));
    // A star is darker and redder at its edge.
    float middle = pow(clamp(dot(normalize(vFacing), normalize(vView)), 0.0, 1.0), 0.46);
    colour = mix(ember * 0.8, colour, middle);
    gl_FragColor = vec4(colour * (0.42 + 0.72 * middle * heat), 1.0);
    #include <tonemapping_fragment>
    #include <colorspace_fragment>
  }
`;

const LIGHT_VERTEX = `
  varying vec2 vAt;
  uniform float uReach;
  void main() {
    vAt = position.xy;
    vec4 centre = modelViewMatrix * vec4(0.0, 0.0, 0.0, 1.0);
    centre.xy += position.xy * uReach;
    gl_Position = projectionMatrix * centre;
  }
`;

const CORONA_FRAGMENT = `
  varying vec2 vAt;
  uniform sampler2D uFire;
  uniform float uTime;
  uniform float uEdge;
  void main() {
    float reach = length(vAt);
    if (reach > 1.0) discard;
    float out1 = max(0.0, (reach - uEdge) / (1.0 - uEdge));
    float round = atan(vAt.y, vAt.x) / 6.2831853;
    // The same fire, read along the edge of the sun, makes the rays.
    float rays = texture2DLodEXT(uFire, vec2(round + uTime * 0.0009, 0.5), 2.0).r * 0.6
      + texture2DLodEXT(uFire, vec2(round * 2.0 - uTime * 0.0013, 0.42 + reach * 0.12), 2.0).g * 0.4;
    float close = exp(-out1 * 7.0) * 0.45;
    float far = exp(-out1 * (2.2 + 1.3 * (1.0 - rays)));
    float light = (close + far * (0.86 + 0.32 * rays)) * pow(1.0 - reach, 1.3);
    // White gold at the edge of the sun, amber further out.
    vec3 colour = mix(vec3(1.0, 0.54, 0.02), vec3(1.0, 0.90, 0.58), exp(-out1 * 5.0));
    gl_FragColor = vec4(colour * light, 1.0);
  }
`;

const VEIL_FRAGMENT = `
  varying vec2 vAt;
  void main() {
    float reach = length(vAt);
    if (reach > 1.0) discard;
    float light = pow(1.0 - reach, 2.2) * 0.18;
    gl_FragColor = vec4(vec3(1.0, 0.74, 0.36) * light, 1.0);
  }
`;

function lightAround(reach, fragmentShader, uniforms, options) {
  const light = new THREE.Mesh(
    new THREE.PlaneGeometry(2, 2),
    new THREE.ShaderMaterial({
      uniforms: { ...uniforms, uReach: { value: reach } },
      vertexShader: LIGHT_VERTEX,
      fragmentShader,
      transparent: true,
      depthWrite: false,
      blending: THREE.AdditiveBlending,
      ...options,
    }),
  );
  light.frustumCulled = false;
  light.userData.kidsGalaxySunLight = true;
  return light;
}

/** A star with a moving surface and a soft edge. Its fire is painted once. */
export class LivingSun {
  constructor(renderer) {
    this.fire = new PaintedOnce(renderer, {
      width: 1024,
      height: 512,
      fragmentShader: FIRE,
      type: THREE.UnsignedByteType,
      mipmaps: true,
    });
    this.time = { value: 0 };
    const shared = { uFire: { value: this.fire.texture }, uTime: this.time };
    this.surface = new THREE.Mesh(
      new THREE.SphereGeometry(SUN_RADIUS, 48, 32),
      new THREE.ShaderMaterial({
        uniforms: shared,
        vertexShader: SURFACE_VERTEX,
        fragmentShader: SURFACE_FRAGMENT,
      }),
    );
    const corona = lightAround(SUN_RADIUS * CORONA_REACH, CORONA_FRAGMENT, {
      ...shared,
      uEdge: { value: 0.95 / CORONA_REACH },
    });
    corona.renderOrder = -1;
    const veil = lightAround(SUN_RADIUS * VEIL_REACH, VEIL_FRAGMENT, {}, { depthTest: false });
    veil.renderOrder = 20;
    this.group = new THREE.Group();
    this.group.add(this.surface, corona, veil);
  }

  update(t) {
    this.time.value = t;
    this.surface.rotation.y = t * 0.02;
  }

  /** The graphics card lost its pictures and has them back empty. */
  repaint() {
    this.fire.paint();
  }
}

/**
 * What happens in the sky above the galaxy: northern lights, a great moon, a rainbow.
 *
 * Every show stands far behind the planets and is only light: it hides nothing.
 */
import * as THREE from 'three';

import { NOISE } from '../PaintedOnce.js';

/** A cheap wave without a pattern the eye can find. */
const WAVES = `
  float hash1(float n) { return fract(sin(n * 127.1) * 43758.5453); }
  float wave(float x) {
    float i = floor(x);
    float f = fract(x);
    return mix(hash1(i), hash1(i + 1.0), f * f * (3.0 - 2.0 * f));
  }
`;

const CURTAIN_VERTEX = `
  varying vec2 vUv;
  uniform float uTime;
  uniform float uPhase;
  uniform vec2 uSize;
  void main() {
    vUv = uv;
    vec3 at = position;
    float along = uv.x * 6.2832 + uPhase;
    at.y += (sin(along * 1.15 + uTime * 0.09) * 0.11 + sin(along * 2.6 - uTime * 0.13) * 0.05) * uSize.y;
    at.z += sin(along * 1.7 + uTime * 0.11) * 3.0;
    gl_Position = projectionMatrix * modelViewMatrix * vec4(at, 1.0);
  }
`;

const CURTAIN_FRAGMENT = `
  varying vec2 vUv;
  uniform float uTime;
  uniform float uPhase;
  uniform float uStrength;
  uniform vec3 uFoot;
  uniform vec3 uTop;
  ${WAVES}
  void main() {
    float along = vUv.x * 46.0 + uPhase * 20.0;
    float rays = 0.45 * wave(along * 0.32 + uTime * 0.05) + 0.35 * wave(along + uTime * 0.16) + 0.2 * wave(along * 3.1 - uTime * 0.21);
    float reach = 0.42 + 0.58 * wave(along * 0.5 - uTime * 0.07);
    float up = vUv.y / reach;
    float light = smoothstep(0.0, 0.07, vUv.y) * exp(-up * 2.6) * (0.25 + 1.15 * rays * rays);
    light *= smoothstep(0.0, 0.2, vUv.x) * smoothstep(1.0, 0.74, vUv.x);
    vec3 colour = mix(uFoot, uTop, smoothstep(0.05, 0.72, up * 0.7));
    gl_FragColor = vec4(colour * light * uStrength, 1.0);
    #include <tonemapping_fragment>
    #include <colorspace_fragment>
  }
`;

/** Northern lights over the whole top of the wall. */
export function northernLights(clock) {
  const group = new THREE.Group();
  [
    { at: [-10, 12.6, -74], wide: 78, high: 17, phase: 0.4, strength: 0.3, foot: 0x2be08a, top: 0x5a3fd6 },
    { at: [16, 15.4, -78], wide: 68, high: 16, phase: 2.7, strength: 0.24, foot: 0x27c7b4, top: 0x8a3fd0 },
  ].forEach(({ at, wide, high, phase, strength, foot, top }) => {
    const geometry = new THREE.PlaneGeometry(wide, high, 90, 1);
    const curtain = new THREE.Mesh(geometry, new THREE.ShaderMaterial({
      uniforms: {
        uTime: clock.uTime,
        uPhase: { value: phase },
        uSize: { value: new THREE.Vector2(wide, high) },
        uStrength: { value: strength },
        uFoot: { value: new THREE.Color(foot) },
        uTop: { value: new THREE.Color(top) },
      },
      vertexShader: CURTAIN_VERTEX,
      fragmentShader: CURTAIN_FRAGMENT,
      transparent: true,
      depthWrite: false,
      side: THREE.DoubleSide,
      blending: THREE.AdditiveBlending,
    }));
    curtain.position.set(at[0], at[1] + high / 2 - 4, at[2]);
    curtain.renderOrder = -8;
    group.add(curtain);
  });
  return group;
}

const HALO_FRAGMENT = `
  varying vec2 vUv;
  uniform vec3 uTint;
  uniform float uEdge;
  void main() {
    float reach = length(vUv * 2.0 - 1.0);
    if (reach > 1.0) discard;
    float out1 = max(0.0, (reach - uEdge) / (1.0 - uEdge));
    float light = (exp(-out1 * 9.0) * 0.34 + exp(-out1 * 2.6) * 0.2) * pow(1.0 - reach, 1.2);
    gl_FragColor = vec4(uTint * light, 1.0);
    #include <tonemapping_fragment>
    #include <colorspace_fragment>
  }
`;

const HALO_VERTEX = `
  varying vec2 vUv;
  void main() {
    vUv = uv;
    gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0);
  }
`;

const MOON_VERTEX = `
  varying vec3 vAt;
  varying vec3 vFacing;
  void main() {
    vAt = normalize(position);
    vFacing = normalize(normalMatrix * normal);
    gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0);
  }
`;

// Dark seas, a dozen round craters and the long bright rays of a young one.
const MOON_FRAGMENT = `
  varying vec3 vAt;
  varying vec3 vFacing;
  uniform vec3 uTint;
  uniform vec4 uCraters[12];
  ${NOISE}
  void main() {
    vec3 at = normalize(vAt);
    vec3 stir = vec3(fbm(at * 2.4 + 5.0), fbm(at * 2.4 + 17.0), fbm(at * 2.4 + 29.0)) - 0.5;
    float seas = smoothstep(0.45, 0.62, fbm(at * 1.45 + stir * 0.9 + 3.7));
    float light = 0.98 - 0.34 * seas + 0.16 * (fbm(at * 9.0) - 0.5);
    for (int one = 0; one < 12; one++) {
      float far = acos(clamp(dot(at, uCraters[one].xyz), -1.0, 1.0)) / uCraters[one].w;
      light -= 0.16 * smoothstep(0.95, 0.4, far);
      light += 0.14 * exp(-pow((far - 1.0) / 0.16, 2.0));
    }
    vec3 ray = at - uCraters[0].xyz;
    float spoke = pow(0.5 + 0.5 * sin(atan(ray.y, ray.x) * 9.0 + stir.x * 5.0), 5.0);
    light += 0.13 * spoke * exp(-length(ray) * 2.3) * smoothstep(0.1, 0.24, length(ray));
    light *= 0.74 + 0.26 * smoothstep(0.0, 0.62, vFacing.z);
    gl_FragColor = vec4(uTint * light * 0.62, 1.0);
    #include <tonemapping_fragment>
    #include <colorspace_fragment>
  }
`;

const CRATERS = [
  [-0.12, -0.62, 0.77, 0.13], [0.42, 0.34, 0.84, 0.09], [-0.5, 0.18, 0.85, 0.11], [0.12, 0.62, 0.77, 0.08],
  [0.55, -0.32, 0.77, 0.12], [-0.38, -0.3, 0.87, 0.07], [0.2, -0.12, 0.97, 0.06], [-0.18, 0.4, 0.9, 0.055],
  [0.7, 0.1, 0.7, 0.07], [-0.72, -0.12, 0.68, 0.09], [0.3, -0.72, 0.62, 0.07], [-0.44, 0.66, 0.6, 0.08],
];

/** A full moon with its seas and craters, larger than life. */
export function greatMoon({ at, radius, tint = 0xffe9b8, glow = 1 }) {
  const group = new THREE.Group();
  const craters = CRATERS.map(([x, y, z, wide]) => {
    const middle = new THREE.Vector3(x, y, z).normalize();
    return new THREE.Vector4(middle.x, middle.y, middle.z, wide);
  });
  const moon = new THREE.Mesh(new THREE.SphereGeometry(radius, 56, 40), new THREE.ShaderMaterial({
    uniforms: { uTint: { value: new THREE.Color(tint).multiplyScalar(glow) }, uCraters: { value: craters } },
    vertexShader: MOON_VERTEX,
    fragmentShader: MOON_FRAGMENT,
    // Solid, but drawn after the star dust: no star shines through a moon.
    transparent: true,
  }));
  moon.renderOrder = 0.5;
  const reach = 3.1;
  const halo = new THREE.Mesh(
    new THREE.PlaneGeometry(radius * 2 * reach, radius * 2 * reach),
    new THREE.ShaderMaterial({
      uniforms: { uTint: { value: new THREE.Color(tint) }, uEdge: { value: 0.96 / reach } },
      vertexShader: HALO_VERTEX,
      fragmentShader: HALO_FRAGMENT,
      transparent: true,
      depthWrite: false,
      blending: THREE.AdditiveBlending,
    }),
  );
  halo.position.z = -radius;
  halo.renderOrder = -8;
  group.add(halo, moon);
  group.position.set(at[0], at[1], at[2]);
  return group;
}

const RAINBOW_FRAGMENT = `
  varying vec2 vUv;
  uniform float uLight;
  uniform float uPot;
  // Red outside and violet inside, soft at both edges. It is strongest at the pot of gold
  // and fades out on the way to the other side. Without the pot it fades on both sides.
  vec3 band(float at) {
    vec3 colour = mix(vec3(0.42, 0.12, 0.85), vec3(0.1, 0.34, 1.0), smoothstep(0.06, 0.24, at));
    colour = mix(colour, vec3(0.05, 0.72, 0.42), smoothstep(0.24, 0.44, at));
    colour = mix(colour, vec3(0.98, 0.86, 0.12), smoothstep(0.44, 0.62, at));
    colour = mix(colour, vec3(1.0, 0.42, 0.05), smoothstep(0.62, 0.78, at));
    return mix(colour, vec3(0.95, 0.08, 0.12), smoothstep(0.78, 0.92, at));
  }
  void main() {
    float light = smoothstep(0.0, 0.14, vUv.y) * smoothstep(1.0, 0.86, vUv.y);
    light *= smoothstep(0.0, 0.42, vUv.x) * mix(smoothstep(1.0, 0.58, vUv.x), 0.62 + 0.38 * vUv.x, uPot);
    gl_FragColor = vec4(band(vUv.y) * light * uLight * 0.3, 1.0);
    #include <tonemapping_fragment>
    #include <colorspace_fragment>
  }
`;

const BOW_DEPTH = 72;
/** How high the bow reaches, in shares of the wall. */
const BOW_TOP = 0.8;

/** A rainbow over the whole galaxy that ends in the pot of gold. It comes and goes. */
export class Rainbow {
  /** @param {{ foot: (edge: number[]) => number[], seconds?: number, rest?: number }} wish where it ends, in shares of the wall */
  constructor({ foot, seconds = 45, rest = 60 }) {
    this.foot = foot;
    this.seconds = seconds;
    this.rest = rest;
    const arc = new THREE.PlaneGeometry(1, 1, 120, 1);
    const places = arc.attributes.position;
    for (let point = 0; point < places.count; point += 1) {
      const angle = Math.PI * (0.5 - places.getX(point)) * 1.03;
      const reach = 1 + places.getY(point) * 0.13;
      places.setXYZ(point, Math.cos(angle) * reach, Math.sin(angle) * reach, 0);
    }
    this.light = { value: 0 };
    this.pot = { value: 0 };
    this.visitor = new THREE.Mesh(arc, new THREE.ShaderMaterial({
      uniforms: { uLight: this.light, uPot: this.pot },
      vertexShader: HALO_VERTEX,
      fragmentShader: RAINBOW_FRAGMENT,
      transparent: true,
      depthWrite: false,
      side: THREE.DoubleSide,
      blending: THREE.AdditiveBlending,
    }));
    this.visitor.frustumCulled = false;
    this.visitor.renderOrder = -8;
  }

  /** @param {number} time @param {number[]} edge @param {number} lift how much of the little moon is there */
  update(time, edge, lift) {
    const now = time % (this.seconds + this.rest);
    this.visitor.visible = now < this.seconds;
    if (!this.visitor.visible) return;
    const [x, y] = this.foot(edge);
    const [right, low] = [x * edge[0] * BOW_DEPTH, y * edge[1] * BOW_DEPTH];
    const top = BOW_TOP * edge[1] * BOW_DEPTH;
    // Half a circle that stands on the pot, wide enough for the galaxy.
    const reach = Math.max(top - low, edge[0] * BOW_DEPTH * 0.76);
    this.visitor.position.set(right - reach, low, -BOW_DEPTH);
    this.visitor.scale.set(reach, top - low, 1);
    this.light.value = THREE.MathUtils.smoothstep(now, 0, 5) * (1 - THREE.MathUtils.smoothstep(now, this.seconds - 6, this.seconds));
    this.pot.value = lift;
  }
}

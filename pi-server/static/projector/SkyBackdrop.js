import * as THREE from 'three';

import { wallPrefersCalmMotion } from './MotionPolicy.js';
import { normalizeTheme, themeDefinition } from './ThemeRegistry.js';

const PANORAMA_WIDTH = 2048;
const PANORAMA_HEIGHT = 1024;
/** The plane of our own galaxy, tilted so the band crosses behind the sun. */
const GALACTIC_NORTH = new THREE.Vector3(-0.47, 0.85, -0.235).normalize();
const GALACTIC_CENTRE = new THREE.Vector3(0.40, -0.035, -0.92);

const PANORAMA_VERTEX = `
  varying vec2 vUv;
  void main() { vUv = uv; gl_Position = vec4(position.xy, 0.0, 1.0); }
`;

const NOISE = `
  float hash(vec3 p) { p = fract(p * 0.3183099 + 0.1); p *= 17.0; return fract(p.x * p.y * p.z * (p.x + p.y + p.z)); }
  float noise(vec3 x) {
    vec3 i = floor(x), f = fract(x); f = f * f * (3.0 - 2.0 * f);
    return mix(mix(mix(hash(i), hash(i + vec3(1,0,0)), f.x), mix(hash(i + vec3(0,1,0)), hash(i + vec3(1,1,0)), f.x), f.y),
               mix(mix(hash(i + vec3(0,0,1)), hash(i + vec3(1,0,1)), f.x), mix(hash(i + vec3(0,1,1)), hash(i + vec3(1,1,1)), f.x), f.y), f.z);
  }
  float fbm(vec3 p) { float a = 0.5, s = 0.0; for (int i = 0; i < 6; i++) { s += a * noise(p); p = p * 2.03 + 7.1; a *= 0.5; } return s; }
`;

/** Painted once, then only looked up: a sky this rich costs one texture read. */
const PANORAMA_FRAGMENT = `
  varying vec2 vUv;
  uniform vec3 uNorth; uniform vec3 uCentre; uniform vec3 uBase; uniform vec3 uTintA; uniform vec3 uTintB; uniform vec3 uDeep; uniform vec2 uSeason; uniform float uRichness;
  ${NOISE}
  void main() {
    float lon = (vUv.x - 0.5) * 6.2831853, lat = (vUv.y - 0.5) * 3.1415927;
    vec3 d = vec3(cos(lat) * cos(lon), sin(lat), cos(lat) * sin(lon));
    vec3 warp = vec3(fbm(d * 2.1 + 3.0), fbm(d * 2.1 + 9.0), fbm(d * 2.1 + 17.0)) - 0.5;
    float height = dot(d, uNorth) + warp.x * 0.16;
    float toCentre = max(0.0, dot(d, uCentre));
    float bulge = pow(toCentre, 5.0);
    float width = mix(0.13, 0.24, bulge);
    float band = exp(-pow(height / width, 2.0));
    float clouds = fbm(d * 5.2 + warp * 2.4);
    float fine = fbm(d * 23.0 + warp * 4.0);
    float glow = band * (0.32 + 0.9 * bulge) * smoothstep(0.26, 0.86, clouds * 0.66 + fine * 0.46);
    // The dark rift: dust in front of the stars, thickest near the plane.
    float dust = smoothstep(0.47, 0.66, fbm(d * 6.4 + warp * 3.4 + 31.0)) * exp(-pow(height / (width * 0.62), 2.0));
    glow *= 1.0 - 0.86 * dust;
    vec3 warm = vec3(1.0, 0.78, 0.62), cool = vec3(0.46, 0.60, 1.0);
    vec3 colour = uBase + mix(cool, warm, clamp(bulge * 1.15 + 0.02, 0.0, 1.0)) * pow(glow, 1.7) * 0.10;
    // Hydrogen: small pink clouds that sit on the band.
    float hydrogen = smoothstep(0.63, 0.80, fbm(d * 8.5 + 51.0)) * band * (1.0 - dust);
    colour += vec3(0.95, 0.24, 0.50) * hydrogen * 0.05;
    // Colour of the season, far away and wide.
    float veilA = smoothstep(0.46, 0.84, fbm(d * 1.6 + 71.0 + warp)), veilB = smoothstep(0.48, 0.86, fbm(d * 1.9 + 113.0 + warp));
    colour += (uTintA * veilA * uSeason.x + uTintB * veilB * uSeason.y) * (1.0 - 0.6 * band);
    // A deep blue breath along the band, so the dark is never a flat black.
    colour += uDeep * exp(-pow(height / 0.40, 2.0)) * (0.02 + 0.13 * clouds);
    gl_FragColor = vec4(mix(uBase, colour, uRichness), 1.0);
  }
`;

const DOME_VERTEX = `
  varying vec3 vDirection;
  void main() { vDirection = position; vec4 p = projectionMatrix * mat4(mat3(modelViewMatrix)) * vec4(position, 1.0); gl_Position = p.xyww; }
`;
const DOME_FRAGMENT = `
  varying vec3 vDirection; uniform sampler2D uPanorama;
  void main() {
    vec3 d = normalize(vDirection);
    vec2 at = vec2(atan(d.z, d.x) / 6.2831853 + 0.5, asin(clamp(d.y, -1.0, 1.0)) / 3.1415927 + 0.5);
    gl_FragColor = vec4(textureLod(uPanorama, at, 0.0).rgb, 1.0);
    #include <tonemapping_fragment>
    #include <colorspace_fragment>
  }
`;

const STAR_VERTEX = `
  attribute float starSize; attribute float starPhase;
  varying vec3 vColor; varying float vSize;
  uniform float uTime; uniform float uTwinkle; uniform float uPixels;
  void main() {
    vColor = color; vSize = starSize;
    vec4 p = projectionMatrix * mat4(mat3(modelViewMatrix)) * vec4(position, 1.0);
    float pulse = 1.0 + uTwinkle * 0.22 * sin(uTime * (0.5 + starPhase) + starPhase * 6.2832);
    gl_PointSize = max(1.6, starSize * uPixels * pulse);
    gl_Position = p.xyww;
  }
`;
const STAR_FRAGMENT = `
  varying vec3 vColor; varying float vSize; uniform float uOpacity;
  void main() {
    vec2 c = gl_PointCoord * 2.0 - 1.0; float r = length(c); if (r > 1.0) discard;
    float core = exp(-r * r * 9.0), halo = pow(1.0 - r, 3.0) * 0.32;
    // Only the brightest few get the fine cross a lens gives them.
    float cross = smoothstep(7.0, 11.0, vSize) * 0.45 * (exp(-abs(c.x) * 42.0) + exp(-abs(c.y) * 42.0)) * pow(1.0 - r, 1.6);
    gl_FragColor = vec4(vColor * (core * 1.5 + halo + cross) * uOpacity, 1.0);
    #include <tonemapping_fragment>
    #include <colorspace_fragment>
  }
`;

/** Star colours follow temperature: most are white, a few are blue or amber. */
const STAR_COLOURS = [[0.62, 0.75, 1.0], [0.78, 0.86, 1.0], [0.95, 0.97, 1.0], [1.0, 0.97, 0.92], [1.0, 0.88, 0.70], [1.0, 0.74, 0.50]];

function createStarLayer({ count, onPlane, sizeMin, sizeMax, falloff, opacity }) {
  const geometry = new THREE.BufferGeometry();
  const positions = new Float32Array(count * 3);
  const colors = new Float32Array(count * 3);
  const sizes = new Float32Array(count);
  const phases = new Float32Array(count);
  const direction = new THREE.Vector3();
  for (let index = 0; index < count; index += 1) {
    // Stars crowd towards the band, as they do in a real sky.
    do {
      const z = Math.random() * 2 - 1;
      const angle = Math.random() * Math.PI * 2;
      const flat = Math.sqrt(1 - z * z);
      direction.set(flat * Math.cos(angle), z, flat * Math.sin(angle));
    } while (Math.random() > 1 - onPlane + onPlane * Math.exp(-((direction.dot(GALACTIC_NORTH) / 0.3) ** 2)));
    direction.multiplyScalar(100).toArray(positions, index * 3);
    const tint = STAR_COLOURS[Math.min(5, Math.floor(Math.abs(Math.random() + Math.random() - 1) * 4 + Math.random() * 2.4))];
    const strength = 0.65 + Math.random() * 0.35;
    colors.set(tint.map((channel) => channel * strength), index * 3);
    // Few bright stars and very many faint ones.
    sizes[index] = sizeMin + (sizeMax - sizeMin) * Math.random() ** falloff;
    phases[index] = Math.random();
  }
  geometry.setAttribute('position', new THREE.BufferAttribute(positions, 3));
  geometry.setAttribute('color', new THREE.BufferAttribute(colors, 3));
  geometry.setAttribute('starSize', new THREE.BufferAttribute(sizes, 1));
  geometry.setAttribute('starPhase', new THREE.BufferAttribute(phases, 1));
  const points = new THREE.Points(geometry, new THREE.ShaderMaterial({
    uniforms: { uTime: { value: 0 }, uTwinkle: { value: 1 }, uOpacity: { value: opacity }, uPixels: { value: 1 } },
    vertexShader: STAR_VERTEX, fragmentShader: STAR_FRAGMENT, vertexColors: true,
    transparent: true, depthWrite: false, blending: THREE.AdditiveBlending,
  }));
  points.userData.kidsGalaxyStarLayer = true;
  points.frustumCulled = false;
  points.renderOrder = -9;
  return points;
}

const EVERYDAY = new THREE.Color().setRGB(0.04, 0.08, 0.24);

/** The colour of the dark: the season's background, brought to one brightness. */
function deepColour(theme) {
  if (theme === 'default') return EVERYDAY;
  const { h, s } = new THREE.Color(themeDefinition(theme).background).getHSL({ h: 0, s: 0, l: 0 });
  return new THREE.Color().setHSL(h, Math.max(0.55, s), 0.2);
}

function tintsOf(theme) {
  const [first, second] = themeDefinition(theme).particles ?? [];
  return [new THREE.Color(first ?? 0x2d58c8), new THREE.Color(second ?? 0x7a34b8)];
}

/** A Milky Way, painted once on the GPU, with real star colours in front of it. */
export class SkyBackdrop {
  constructor(scene, renderer = null) {
    this.scene = scene;
    this.renderer = renderer;
    this.group = new THREE.Group();
    this.group.userData.kidsGalaxySkyBackdrop = true;
    this.theme = 'default';
    this.calm = false;
    this.starRotationSpeed = 0.00035;
    this.rebuild('default');
    scene.add(this.group);
  }

  paintPanorama(theme, night) {
    const definition = themeDefinition(theme);
    const [tintA, tintB] = tintsOf(theme);
    const target = new THREE.WebGLRenderTarget(PANORAMA_WIDTH, PANORAMA_HEIGHT, { type: THREE.HalfFloatType, depthBuffer: false });
    target.texture.wrapS = THREE.RepeatWrapping;
    const material = new THREE.ShaderMaterial({
      uniforms: {
        uNorth: { value: GALACTIC_NORTH }, uCentre: { value: GALACTIC_CENTRE.clone().normalize() },
        uBase: { value: new THREE.Color(definition.background).multiplyScalar(0.34) },
        uTintA: { value: tintA }, uTintB: { value: tintB }, uRichness: { value: night ? 0.5 : 1 },
        // An everyday sky is blue. A season brings its own colour, far away and wide.
        uDeep: { value: deepColour(theme) }, uSeason: { value: theme === 'default' ? new THREE.Vector2(0.012, 0.01) : new THREE.Vector2(0.05, 0.04) },
      },
      vertexShader: PANORAMA_VERTEX, fragmentShader: PANORAMA_FRAGMENT, depthTest: false, depthWrite: false,
    });
    const quad = new THREE.Mesh(new THREE.PlaneGeometry(2, 2), material);
    quad.frustumCulled = false;
    const previous = this.renderer.getRenderTarget();
    this.renderer.setRenderTarget(target);
    this.renderer.render(quad, new THREE.Camera());
    this.renderer.setRenderTarget(previous);
    quad.geometry.dispose();
    material.dispose();
    return target;
  }

  rebuild(theme) {
    this.disposeContents();
    this.theme = normalizeTheme(theme);
    const night = this.theme === 'night-sky' || this.theme === 'remembrance-day';
    this.stars = new THREE.Group();
    this.stars.add(
      createStarLayer({ count: night ? 9000 : 26000, onPlane: 0.88, sizeMin: 1.2, sizeMax: 2.1, falloff: 2.0, opacity: night ? 0.4 : 0.8 }),
      createStarLayer({ count: night ? 1800 : 3000, onPlane: 0.35, sizeMin: 2.2, sizeMax: 5.0, falloff: 2.6, opacity: night ? 0.55 : 0.95 }),
      createStarLayer({ count: night ? 60 : 150, onPlane: 0.1, sizeMin: 7, sizeMax: 17, falloff: 2.6, opacity: night ? 0.55 : 1 }),
    );
    this.stars.userData.kidsGalaxyStarField = true;
    this.group.add(this.stars);
    if (this.renderer) {
      this.panorama = this.paintPanorama(this.theme, night);
      this.nebula = new THREE.Mesh(new THREE.SphereGeometry(100, 48, 32), new THREE.ShaderMaterial({
        uniforms: { uPanorama: { value: this.panorama.texture } },
        vertexShader: DOME_VERTEX, fragmentShader: DOME_FRAGMENT, side: THREE.BackSide, depthWrite: false, depthTest: true,
      }));
      this.nebula.userData.kidsGalaxyNebula = true;
      this.nebula.frustumCulled = false;
      this.nebula.renderOrder = -10;
      this.group.add(this.nebula);
    }
    this.applyMotion();
  }

  applyBehavior(behavior) {
    const theme = normalizeTheme(behavior?.theme);
    const definition = themeDefinition(theme);
    const ambientEnabled = behavior?.ambient_effects !== false;
    this.starRotationSpeed = ambientEnabled ? definition.starRotationSpeed : theme === 'remembrance-day' ? 0.00005 : 0.0002;
    this.calm = wallPrefersCalmMotion(behavior);
    if (theme !== this.theme) this.rebuild(theme);
    else this.applyMotion();
  }

  applyMotion() {
    const twinkle = this.calm || this.theme === 'night-sky' || this.theme === 'remembrance-day' ? 0 : 1;
    this.eachStarMaterial((material) => { material.uniforms.uTwinkle.value = twinkle; });
  }

  eachStarMaterial(action) {
    this.stars?.children.forEach(({ material }) => action(material));
  }

  update(t) {
    this.group.rotation.y += this.starRotationSpeed * (this.calm ? 0.25 : 1);
    const pixels = (this.renderer?.domElement.height || 900) / 900;
    this.eachStarMaterial(({ uniforms }) => { uniforms.uTime.value = t; uniforms.uPixels.value = pixels; });
  }

  disposeContents() {
    this.group.traverse((child) => { child.geometry?.dispose(); child.material?.dispose(); });
    this.panorama?.dispose();
    this.panorama = null;
    this.group.clear();
  }

  dispose() {
    this.disposeContents();
    this.scene.remove(this.group);
  }
}

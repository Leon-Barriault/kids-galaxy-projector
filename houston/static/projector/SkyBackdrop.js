import * as THREE from 'three';

import { isQuietNight } from './AtmosphereRim.js';
import { holidaySkyFor } from './HolidayRegistry.js';
import { wallPrefersCalmMotion } from './MotionPolicy.js';
import { NOISE, PaintedOnce } from './PaintedOnce.js';
import { normalizeTheme, themeDefinition } from './ThemeRegistry.js';

const [WIDTH, HEIGHT] = [2048, 1024];
/** The plane of our own galaxy, tilted so that its band crosses behind the sun. */
const NORTH = new THREE.Vector3(-0.47, 0.85, -0.235).normalize();
const CENTRE = new THREE.Vector3(0.4, -0.035, -0.92).normalize();
const EVERYDAY_BLUE = new THREE.Color().setRGB(0.04, 0.08, 0.24);

const PANORAMA = `
  varying vec2 vUv;
  uniform vec3 uNorth;
  uniform vec3 uCentre;
  uniform vec3 uBase;
  uniform vec3 uDeep;
  uniform vec3 uTintA;
  uniform vec3 uTintB;
  uniform vec3 uTintC;
  uniform vec3 uTintD;
  uniform vec3 uTintE;
  uniform vec2 uSeason;
  uniform float uPastel;
  uniform float uRichness;
  ${NOISE}
  void main() {
    vec3 at = directionAt(vUv);
    vec3 stir = vec3(fbm(at * 2.1 + 3.0), fbm(at * 2.1 + 9.0), fbm(at * 2.1 + 17.0)) - 0.5;
    float height = dot(at, uNorth) + stir.x * 0.16;
    float bulge = pow(max(0.0, dot(at, uCentre)), 5.0);
    float width = mix(0.13, 0.24, bulge);
    float band = exp(-pow(height / width, 2.0));
    float clouds = fbm(at * 5.2 + stir * 2.4);
    float fine = fbm(at * 23.0 + stir * 4.0);
    float glow = band * (0.32 + 0.9 * bulge) * smoothstep(0.26, 0.86, clouds * 0.66 + fine * 0.46);
    // The dark rift: dust in front of the stars, thickest near the middle.
    float dust = smoothstep(0.47, 0.66, fbm(at * 6.4 + stir * 3.4 + 31.0)) * exp(-pow(height / (width * 0.62), 2.0));
    glow *= 1.0 - 0.86 * dust;
    vec3 warm = vec3(1.0, 0.78, 0.62);
    vec3 cool = vec3(0.46, 0.60, 1.0);
    vec3 colour = uBase + mix(cool, warm, clamp(bulge * 1.15 + 0.02, 0.0, 1.0)) * pow(glow, 1.7) * 0.10;
    // Hydrogen: small pink clouds that sit on the band.
    float hydrogen = smoothstep(0.63, 0.80, fbm(at * 8.5 + 51.0)) * band * (1.0 - dust);
    colour += vec3(0.95, 0.24, 0.50) * hydrogen * 0.05;
    // The colours of the season, far away and wide.
    float veilA = smoothstep(0.46, 0.84, fbm(at * 1.6 + 71.0 + stir));
    float veilB = smoothstep(0.48, 0.86, fbm(at * 1.9 + 113.0 + stir));
    colour += (uTintA * veilA * uSeason.x + uTintB * veilB * uSeason.y) * (1.0 - 0.6 * band);
    // Easter alone lays extra pastel veils: pink, lilac and sky blue.
    if (uPastel > 0.5) {
      float veilC = smoothstep(0.50, 0.88, fbm(at * 1.35 + 151.0 + stir));
      float veilD = smoothstep(0.52, 0.90, fbm(at * 1.75 + 193.0 + stir));
      float veilE = smoothstep(0.48, 0.86, fbm(at * 2.05 + 227.0 + stir));
      colour += (uTintC * veilC * 0.11 + uTintD * veilD * 0.09 + uTintE * veilE * 0.12)
        * (1.0 - 0.55 * band);
    }
    // A deep blue breath along the band, so the dark is never a flat black.
    colour += uDeep * exp(-pow(height / 0.40, 2.0)) * (0.02 + 0.13 * clouds);
    gl_FragColor = vec4(mix(uBase, colour, uRichness), 1.0);
  }
`;

// The dome turns with the sky but never comes nearer.
const DOME_VERTEX = `
  varying vec3 vDirection;
  void main() {
    vDirection = position;
    gl_Position = (projectionMatrix * mat4(mat3(modelViewMatrix)) * vec4(position, 1.0)).xyww;
  }
`;

const DOME_FRAGMENT = `
  varying vec3 vDirection;
  uniform sampler2D uPanorama;
  void main() {
    vec3 at = normalize(vDirection);
    vec2 place = vec2(atan(at.z, at.x) / 6.2831853 + 0.5, asin(clamp(at.y, -1.0, 1.0)) / 3.1415927 + 0.5);
    gl_FragColor = vec4(texture2DLodEXT(uPanorama, place, 0.0).rgb, 1.0);
    #include <tonemapping_fragment>
    #include <colorspace_fragment>
  }
`;

const STAR_VERTEX = `
  attribute float starSize;
  attribute float starPhase;
  varying vec3 vColor;
  varying float vSize;
  uniform float uTime;
  uniform float uTwinkle;
  uniform float uPixels;
  void main() {
    vColor = color;
    vSize = starSize;
    float pulse = 1.0 + uTwinkle * 0.22 * sin(uTime * (0.5 + starPhase) + starPhase * 6.2832);
    gl_PointSize = max(1.6, starSize * uPixels * pulse);
    gl_Position = (projectionMatrix * mat4(mat3(modelViewMatrix)) * vec4(position, 1.0)).xyww;
  }
`;

const STAR_FRAGMENT = `
  varying vec3 vColor;
  varying float vSize;
  uniform float uOpacity;
  void main() {
    vec2 from = gl_PointCoord * 2.0 - 1.0;
    float reach = length(from);
    if (reach > 1.0) discard;
    float core = exp(-reach * reach * 9.0);
    float halo = pow(1.0 - reach, 3.0) * 0.32;
    // Only the brightest few get the fine cross that a lens gives them.
    float cross = smoothstep(7.0, 11.0, vSize) * 0.45 * (exp(-abs(from.x) * 42.0) + exp(-abs(from.y) * 42.0)) * pow(1.0 - reach, 1.6);
    gl_FragColor = vec4(vColor * (core * 1.5 + halo + cross) * uOpacity, 1.0);
    #include <tonemapping_fragment>
    #include <colorspace_fragment>
  }
`;

/** Star colours follow temperature: most are white, a few are blue or amber. */
const STAR_COLOURS = [
  [0.62, 0.75, 1.0],
  [0.78, 0.86, 1.0],
  [0.95, 0.97, 1.0],
  [1.0, 0.97, 0.92],
  [1.0, 0.88, 0.7],
  [1.0, 0.74, 0.5],
];

/** Many faint stars, fewer clear ones and a handful that shine. */
const LAYERS = [
  { count: 26000, quiet: 9000, onBand: 0.88, from: 1.2, to: 2.1, rare: 2.0, opacity: 0.8, dim: 0.4 },
  { count: 3000, quiet: 1800, onBand: 0.35, from: 2.2, to: 5.0, rare: 2.6, opacity: 0.95, dim: 0.55 },
  { count: 150, quiet: 60, onBand: 0.1, from: 7, to: 17, rare: 2.6, opacity: 1, dim: 0.55 },
];

function randomDirection(target) {
  const height = Math.random() * 2 - 1;
  const angle = Math.random() * Math.PI * 2;
  const flat = Math.sqrt(1 - height * height);
  return target.set(flat * Math.cos(angle), height, flat * Math.sin(angle));
}

function createStarLayer({ count, onBand, from, to, rare, opacity }) {
  const positions = new Float32Array(count * 3);
  const colours = new Float32Array(count * 3);
  const sizes = new Float32Array(count);
  const phases = new Float32Array(count);
  const direction = new THREE.Vector3();
  for (let index = 0; index < count; index += 1) {
    // Stars crowd towards the band, as they do in a real sky.
    do {
      randomDirection(direction);
    } while (Math.random() > 1 - onBand + onBand * Math.exp(-((direction.dot(NORTH) / 0.3) ** 2)));
    direction.multiplyScalar(100).toArray(positions, index * 3);
    const middling = Math.abs(Math.random() + Math.random() - 1) * 4 + Math.random() * 2.4;
    const tint = STAR_COLOURS[Math.min(STAR_COLOURS.length - 1, Math.floor(middling))];
    const strength = 0.65 + Math.random() * 0.35;
    colours.set(tint.map((channel) => channel * strength), index * 3);
    sizes[index] = from + (to - from) * Math.random() ** rare;
    phases[index] = Math.random();
  }
  const geometry = new THREE.BufferGeometry();
  geometry.setAttribute('position', new THREE.BufferAttribute(positions, 3));
  geometry.setAttribute('color', new THREE.BufferAttribute(colours, 3));
  geometry.setAttribute('starSize', new THREE.BufferAttribute(sizes, 1));
  geometry.setAttribute('starPhase', new THREE.BufferAttribute(phases, 1));
  const points = new THREE.Points(
    geometry,
    new THREE.ShaderMaterial({
      uniforms: {
        uTime: { value: 0 },
        uTwinkle: { value: 1 },
        uOpacity: { value: opacity },
        uPixels: { value: 1 },
      },
      vertexShader: STAR_VERTEX,
      fragmentShader: STAR_FRAGMENT,
      vertexColors: true,
      transparent: true,
      depthWrite: false,
      blending: THREE.AdditiveBlending,
    }),
  );
  points.userData.kidsGalaxyStarLayer = true;
  points.frustumCulled = false;
  points.renderOrder = -9;
  return points;
}

/** The colour of the dark: the background of the season, brought to one brightness. */
function deepColour(theme) {
  if (theme === 'default') return EVERYDAY_BLUE;
  const { h, s } = new THREE.Color(themeDefinition(theme).background).getHSL({ h: 0, s: 0, l: 0 });
  return new THREE.Color().setHSL(h, Math.max(0.55, s), 0.2);
}

/**
 * A Milky Way, painted once by the graphics card, with real star colours in front
 * of it. Motion stays gentle, and calm, night and reduced-motion skies do not
 * twinkle.
 */
export class SkyBackdrop {
  constructor(scene, renderer) {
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

  rebuild(theme) {
    this.disposeContents();
    this.theme = normalizeTheme(theme);
    const quiet = isQuietNight(this.theme);
    this.stars = new THREE.Group();
    this.stars.userData.kidsGalaxyStarField = true;
    this.stars.add(
      ...LAYERS.map((layer) =>
        createStarLayer(quiet ? { ...layer, count: layer.quiet, opacity: layer.dim } : layer),
      ),
    );
    this.panorama = this.paintPanorama(quiet);
    this.nebula = new THREE.Mesh(
      new THREE.SphereGeometry(100, 48, 32),
      new THREE.ShaderMaterial({
        uniforms: { uPanorama: { value: this.panorama.texture } },
        vertexShader: DOME_VERTEX,
        fragmentShader: DOME_FRAGMENT,
        side: THREE.BackSide,
        depthWrite: false,
      }),
    );
    this.nebula.userData.kidsGalaxyNebula = true;
    this.nebula.frustumCulled = false;
    this.nebula.renderOrder = -10;
    this.group.add(this.stars, this.nebula);
    this.applyMotion();
  }

  paintPanorama(quiet) {
    const { background, particles } = themeDefinition(this.theme);
    const holidaySky = holidaySkyFor(this.theme);
    const [first = 0x2d58c8, second = 0x7a34b8] = particles ?? [];
    const everyday = this.theme === 'default';
    const season = holidaySky?.season
      || (everyday ? [0.012, 0.01] : quiet ? [0.05, 0.04] : [0.08, 0.06]);
    return new PaintedOnce(this.renderer, {
      width: WIDTH,
      height: HEIGHT,
      fragmentShader: PANORAMA,
      uniforms: {
        uNorth: { value: NORTH },
        uCentre: { value: CENTRE },
        uBase: { value: new THREE.Color(background).multiplyScalar(0.34) },
        uDeep: { value: deepColour(this.theme) },
        uTintA: { value: new THREE.Color(holidaySky?.tintA ?? first) },
        uTintB: { value: new THREE.Color(holidaySky?.tintB ?? second) },
        uTintC: { value: new THREE.Color(holidaySky?.tintC ?? 0x000000) },
        uTintD: { value: new THREE.Color(holidaySky?.tintD ?? 0x000000) },
        uTintE: { value: new THREE.Color(holidaySky?.tintE ?? 0x000000) },
        // An everyday sky is blue. A season brings its own colours.
        uSeason: { value: new THREE.Vector2(season[0], season[1]) },
        uPastel: { value: holidaySky?.pastel ? 1 : 0 },
        uRichness: { value: quiet ? 0.55 : 1 },
      },
    });
  }

  applyBehavior(behavior) {
    const theme = normalizeTheme(behavior?.theme);
    const ambientEnabled = behavior?.ambient_effects !== false;
    this.starRotationSpeed = ambientEnabled
      ? themeDefinition(theme).starRotationSpeed
      : theme === 'remembrance-day'
        ? 0.00005
        : 0.0002;
    this.calm = wallPrefersCalmMotion(behavior);
    if (theme !== this.theme) this.rebuild(theme);
    else this.applyMotion();
  }

  applyMotion() {
    const twinkle = this.calm || isQuietNight(this.theme) ? 0 : 1;
    this.eachStarLayer(({ uTwinkle }) => { uTwinkle.value = twinkle; });
  }

  eachStarLayer(change) {
    this.stars.children.forEach(({ material }) => change(material.uniforms));
  }

  update(t) {
    this.group.rotation.y += this.starRotationSpeed * (this.calm ? 0.25 : 1);
    // Stars are a share of the picture, so a sharper wall does not have smaller ones.
    const pixels = this.renderer.domElement.height / 900;
    this.eachStarLayer(({ uTime, uPixels }) => {
      uTime.value = t;
      uPixels.value = pixels;
    });
  }

  /** The graphics card lost its pictures and has them back empty. */
  repaint() {
    this.panorama.paint();
  }

  disposeContents() {
    this.group.traverse((child) => {
      child.geometry?.dispose();
      child.material?.dispose();
    });
    this.panorama?.dispose();
    this.panorama = null;
    this.group.clear();
  }

  dispose() {
    this.disposeContents();
    this.scene.remove(this.group);
  }
}

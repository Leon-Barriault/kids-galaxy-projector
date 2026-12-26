import * as THREE from 'three';

import { bodyRadiusOf } from './BeveledPatchRelief.js';
import { BARE_ROUGHNESS } from './ManifestMaps.js';

export const STROKE_REPLAY_MS = 3000;

const CALM_THEMES = new Set(['night-sky', 'remembrance-day']);
/** One shader for every planet, so none has to be prepared while a child waits. */
const SHADER_KEY = 'kids-galaxy-stroke-reveal';

/**
 * Whether a newly arrived planet should paint its strokes on. A calm sky does it
 * too: it is a quiet moment, and the only one that belongs to one child.
 *
 * @param {import('./PlanetEntity.js').PlanetEntity} entity
 * @param {{ theme?: string } | null} behavior
 * @param {boolean} [reducedMotion]
 */
export function shouldReplayStrokes(entity, behavior = {}, reducedMotion = false) {
  if (!entity?.celebrate) return false;
  if (!entity.drawingManifest?.strokes?.length) return false;
  if (!entity.mesh?.material?.userData?.kidsGalaxyStrokeRevealMap) return false;
  return !reducedMotion && !CALM_THEMES.has(behavior?.theme);
}

let nothingToHide = null;

/** A time of 0 everywhere: this is all bare planet, there is nothing to wait for. */
function noPaintTimes() {
  if (!nothingToHide) {
    nothingToHide = new THREE.DataTexture(new Uint8Array(4), 1, 1);
    nothingToHide.needsUpdate = true;
  }
  return nothingToHide;
}

/** The first match only, and loudly: a silent miss would paint nothing at all. */
function insert(shader, at, code) {
  if (!shader.includes(at)) throw new Error(`three.js no longer has ${at}`);
  return shader.replace(at, code);
}

const after = (chunk, code) => (shader) => insert(shader, `#include <${chunk}>`, `#include <${chunk}>\n${code}`);

const TIMES = `
  uniform sampler2D uPaintedAt;
  uniform float uPaintedUpTo;
  // Whether a line that comes at this time can be seen already. 0 is no line.
  float seenAt(float time) {
    return step(0.002, time) * (1.0 - smoothstep(uPaintedUpTo - 0.012, uPaintedUpTo, time));
  }
`;

const VERTEX = [
  after('common', `varying vec3 vFromCentre;\nuniform float uGround;\n${TIMES}`),
  after('begin_vertex', `
    vFromCentre = position;
    if (uPaintedUpTo < 0.9999) {
      // A line rises from the planet as it is painted.
      vec2 times = texture2D(uPaintedAt, vMapUv).rg;
      float flatStill = step(0.002, times.r) * (1.0 - smoothstep(times.r - 0.04, times.r, uPaintedUpTo)) * (1.0 - seenAt(times.g));
      transformed *= mix(1.0, min(1.0, uGround / length(position)), flatStill);
    }`),
];

const FRAGMENT = [
  after('common', `varying vec3 vFromCentre;\nuniform sampler2D uBeneath;\nuniform vec3 uBarePlanet;\n${TIMES}`),
  after('map_fragment', `
    // What is still to come here, and how much of that shows the bare planet.
    float toCome = 0.0;
    float bare = 0.0;
    if (uPaintedUpTo < 0.9999) {
      vec2 times = texture2D(uPaintedAt, vMapUv).rg;
      toCome = step(0.002, times.r) * (1.0 - seenAt(times.r));
      bare = toCome * (1.0 - seenAt(times.g));
      diffuseColor.rgb = mix(diffuseColor.rgb, texture2D(uBeneath, vMapUv).rgb, toCome);
      diffuseColor.rgb = mix(diffuseColor.rgb, uBarePlanet, bare);
    }`),
  after('roughnessmap_fragment', `
    roughnessFactor = mix(roughnessFactor, roughness * ${(BARE_ROUGHNESS / 255).toFixed(3)}, bare);`),
  after('normal_fragment_maps', `
    vec3 plainNormal = normalize(normalMatrix * vFromCentre);
    normal = normalize(mix(normal, plainNormal, toCome));`),
  // The varnish follows the shape of the body itself, and from close by it would
  // give the outline of the drawing away.
  after('clearcoat_normal_fragment_maps', `
    #ifdef USE_CLEARCOAT
      clearcoatNormal = normalize(mix(clearcoatNormal, plainNormal, toCome));
    #endif`),
  (shader) => insert(
    shader,
    '#include <aomap_fragment>',
    insert(THREE.ShaderChunk.aomap_fragment, '* aoMapIntensity', '* aoMapIntensity * (1.0 - toCome)'),
  ),
];

/**
 * Teach the surface of a planet to hide the strokes that are still to come.
 *
 * The graphics card does it while it draws: where a stroke has not come yet, the
 * stroke beneath it shows, or the bare planet, without the colour, the shine, the
 * edge or the crease of what is to come. Nothing is copied per picture, so the
 * drawing can have any size.
 *
 * @param {any} entity
 * @param {any} material the finished surface
 */
export function prepareStrokeReveal(entity, material) {
  const body = entity.bodyColor || entity.drawingManifest?.background_color || '#ffffff';
  const uniforms = {
    uPaintedAt: { value: noPaintTimes() },
    uBeneath: { value: noPaintTimes() },
    uPaintedUpTo: { value: 1 },
    uBarePlanet: { value: new THREE.Color(body) },
    uGround: { value: bodyRadiusOf(entity) },
  };
  material.onBeforeCompile = (shader) => {
    Object.assign(shader.uniforms, uniforms);
    shader.vertexShader = VERTEX.reduce((code, change) => change(code), shader.vertexShader);
    shader.fragmentShader = FRAGMENT.reduce((code, change) => change(code), shader.fragmentShader);
  };
  material.customProgramCacheKey = () => SHADER_KEY;
  entity.strokeReveal = uniforms;
}

/** Free the pictures of the painting of a planet that is finished or gone. */
export function forgetStrokeReveal(entity) {
  if (!entity?.strokeReveal) return;
  for (const picture of [entity.strokeReveal.uPaintedAt, entity.strokeReveal.uBeneath]) {
    if (picture.value === noPaintTimes()) continue;
    picture.value.dispose();
    picture.value = noPaintTimes();
  }
}

/** Read where it is painted, never averaged with what lies far away. */
function pictureOfPainting(canvas, colorSpace) {
  const picture = new THREE.CanvasTexture(canvas);
  picture.colorSpace = colorSpace;
  picture.wrapS = THREE.RepeatWrapping;
  picture.generateMipmaps = false;
  picture.minFilter = THREE.LinearFilter;
  return picture;
}

function setProgress(entity, progress) {
  if (entity.strokeReveal) entity.strokeReveal.uPaintedUpTo.value = progress;
  const facts = entity.mesh?.material?.userData;
  if (facts) facts.kidsGalaxyStrokeReplayProgress = progress;
}

/**
 * Show the bare planet before it appears, so the finished drawing never flashes
 * up ahead of the painting.
 *
 * @param {any} entity
 */
export function armStrokeReplay(entity) {
  const facts = entity?.mesh?.material?.userData;
  if (!entity?.strokeReveal || !facts?.kidsGalaxyStrokeRevealMap) return false;
  if (facts.kidsGalaxyStrokeReplayArmed) return true;

  entity.strokeReveal.uPaintedAt.value = pictureOfPainting(facts.kidsGalaxyStrokeRevealMap, THREE.NoColorSpace);
  entity.strokeReveal.uBeneath.value = pictureOfPainting(facts.kidsGalaxyStrokeBeneathMap, THREE.SRGBColorSpace);
  facts.kidsGalaxyStrokeReplayActive = true;
  facts.kidsGalaxyStrokeReplayArmed = true;
  entity.strokeReplayComplete = false;
  setProgress(entity, 0);
  return true;
}

/** Show the finished surface, now or at the end of the painting. */
export function skipStrokeReplay(entity) {
  if (!entity) return;
  entity.strokeReplayComplete = true;
  setProgress(entity, 1);
  forgetStrokeReveal(entity);
  const facts = entity.mesh?.material?.userData;
  if (!facts) return;
  facts.kidsGalaxyStrokeReplayActive = false;
  facts.kidsGalaxyStrokeReplayArmed = false;
}

/**
 * Paint the child's strokes onto the spinning planet, in the order they were
 * drawn. Resolves immediately when there is nothing to paint.
 *
 * @param {any} entity
 * @param {{ durationMs?: number, now?: () => number, nextFrame?: (step: () => void) => void }} [options]
 */
export function playStrokeReplay(entity, options = {}) {
  if (!armStrokeReplay(entity)) {
    skipStrokeReplay(entity);
    return Promise.resolve(false);
  }
  const {
    durationMs = STROKE_REPLAY_MS,
    now = () => performance.now(),
    nextFrame = (step) => requestAnimationFrame(step),
  } = options;
  const started = now();
  return new Promise((resolve) => {
    const step = () => {
      if (entity.disposed) {
        resolve(false);
        return;
      }
      const progress = Math.min(1, Math.max(0, (now() - started) / durationMs));
      if (progress < 1) {
        setProgress(entity, progress);
        nextFrame(step);
        return;
      }
      skipStrokeReplay(entity);
      resolve(true);
    };
    nextFrame(step);
  });
}

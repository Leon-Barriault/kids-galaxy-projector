import * as THREE from 'three';

import { wallPrefersCalmMotion } from './MotionPolicy.js';

export const STROKE_REPLAY_MS = 3000;

const CALM_THEMES = new Set(['night-sky', 'remembrance-day']);
/** One shader for every planet, so none has to be prepared while a child waits. */
const SHADER_KEY = 'kids-galaxy-stroke-reveal';

/**
 * Whether a newly arrived planet should paint its strokes on.
 *
 * @param {import('./PlanetEntity.js').PlanetEntity} entity
 * @param {{ calm_mode?: boolean, theme?: string } | null} behavior
 * @param {boolean} [reducedMotion]
 */
export function shouldReplayStrokes(entity, behavior = {}, reducedMotion = false) {
  if (!entity?.celebrate) return false;
  if (!entity.drawingManifest?.strokes?.length) return false;
  if (!entity.mesh?.material?.userData?.kidsGalaxyStrokeRevealMap) return false;
  if (wallPrefersCalmMotion(behavior, reducedMotion)) return false;
  if (CALM_THEMES.has(behavior?.theme)) return false;
  return true;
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

/**
 * Teach the surface of a planet to hide the strokes that are still to come.
 *
 * The graphics card does it while it draws: a stroke whose time has not come
 * shows the bare planet, without its colour, its edge or its crease. Nothing is
 * copied per picture, so the drawing can have any size.
 *
 * @param {any} entity
 * @param {any} material the finished surface
 */
export function prepareStrokeReveal(entity, material) {
  const body = entity.bodyColor || entity.drawingManifest?.background_color || '#ffffff';
  const uniforms = {
    uPaintedAt: { value: noPaintTimes() },
    uPaintedUpTo: { value: 1 },
    uBarePlanet: { value: new THREE.Color(body) },
  };
  material.onBeforeCompile = (shader) => {
    Object.assign(shader.uniforms, uniforms);
    shader.vertexShader = insert(
      insert(shader.vertexShader, '#include <common>', '#include <common>\nvarying vec3 vFromCentre;'),
      '#include <begin_vertex>',
      '#include <begin_vertex>\nvFromCentre = position;',
    );
    let fragment = insert(
      shader.fragmentShader,
      '#include <common>',
      `#include <common>
      varying vec3 vFromCentre;
      uniform sampler2D uPaintedAt;
      uniform float uPaintedUpTo;
      uniform vec3 uBarePlanet;`,
    );
    fragment = insert(
      fragment,
      '#include <map_fragment>',
      `#include <map_fragment>
      float paintedAt = texture2D(uPaintedAt, vMapUv).r;
      float bare = step(0.002, paintedAt) * step(uPaintedUpTo, 0.9999) * smoothstep(uPaintedUpTo - 0.012, uPaintedUpTo, paintedAt);
      diffuseColor.rgb = mix(diffuseColor.rgb, uBarePlanet, bare);`,
    );
    fragment = insert(
      fragment,
      '#include <normal_fragment_maps>',
      `#include <normal_fragment_maps>
      normal = normalize(mix(normal, normalize(normalMatrix * vFromCentre), bare));`,
    );
    shader.fragmentShader = insert(
      fragment,
      '#include <aomap_fragment>',
      insert(THREE.ShaderChunk.aomap_fragment, '* aoMapIntensity', '* aoMapIntensity * (1.0 - bare)'),
    );
  };
  material.customProgramCacheKey = () => SHADER_KEY;
  entity.strokeReveal = uniforms;
}

/** Free the paint times of a planet that is finished or gone. */
export function forgetStrokeReveal(entity) {
  const times = entity?.strokeReveal?.uPaintedAt;
  if (!times || times.value === noPaintTimes()) return;
  times.value.dispose();
  times.value = noPaintTimes();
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

  const times = new THREE.CanvasTexture(facts.kidsGalaxyStrokeRevealMap);
  times.wrapS = THREE.RepeatWrapping;
  // Read where it is painted, never averaged with what lies far away.
  times.generateMipmaps = false;
  times.minFilter = THREE.LinearFilter;
  entity.strokeReveal.uPaintedAt.value = times;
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

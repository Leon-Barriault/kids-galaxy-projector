import * as THREE from 'three';

import { wallPrefersCalmMotion } from './MotionPolicy.js';

export const STROKE_REPLAY_MS = 3000;

const CALM_THEMES = new Set(['night-sky', 'remembrance-day']);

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

function bodyRgb(entity) {
  const colour = new THREE.Color(
    entity.bodyColor || entity.drawingManifest?.background_color || '#ffffff',
  );
  return [
    Math.round(colour.r * 255),
    Math.round(colour.g * 255),
    Math.round(colour.b * 255),
  ];
}

function readCanvas(canvas) {
  const context = canvas?.getContext?.('2d');
  if (!context) return null;
  return context.getImageData(0, 0, canvas.width, canvas.height);
}

/**
 * Paint the finished albedo onto a working canvas, hiding strokes whose
 * paint-time is still ahead of `progress`.
 */
export function paintReplayFrame(target, colourImage, revealImage, body, progress) {
  const context = target.getContext('2d');
  const frame = context.createImageData(target.width, target.height);
  const threshold = Math.round(Math.min(1, Math.max(0, progress)) * 255);
  for (let index = 0; index < frame.data.length; index += 4) {
    const paintedAt = revealImage.data[index];
    const hide = paintedAt > 0 && paintedAt > threshold;
    frame.data[index] = hide ? body[0] : colourImage.data[index];
    frame.data[index + 1] = hide ? body[1] : colourImage.data[index + 1];
    frame.data[index + 2] = hide ? body[2] : colourImage.data[index + 2];
    frame.data[index + 3] = 255;
  }
  context.putImageData(frame, 0, 0);
}

function setProgress(material, progress) {
  if (material?.userData) material.userData.kidsGalaxyStrokeReplayProgress = progress;
}

/**
 * Put the planet on its body colour before it is shown, so the finished
 * drawing never flashes up ahead of the replay.
 *
 * @param {import('./PlanetEntity.js').PlanetEntity} entity
 */
export function armStrokeReplay(entity) {
  const material = entity?.mesh?.material;
  const revealCanvas = material?.userData?.kidsGalaxyStrokeRevealMap;
  const colourCanvas = material?.map?.image;
  if (!material || !revealCanvas || !colourCanvas) return false;
  if (material.userData.kidsGalaxyStrokeReplayArmed) return true;

  const colourImage = readCanvas(colourCanvas);
  const revealImage = readCanvas(revealCanvas);
  if (!colourImage || !revealImage) return false;

  const working = document.createElement('canvas');
  working.width = colourCanvas.width;
  working.height = colourCanvas.height;
  paintReplayFrame(working, colourImage, revealImage, bodyRgb(entity), 0);

  const texture = new THREE.CanvasTexture(working);
  texture.wrapS = THREE.RepeatWrapping;
  texture.wrapT = THREE.ClampToEdgeWrapping;
  texture.anisotropy = material.map.anisotropy || 8;
  texture.colorSpace = THREE.SRGBColorSpace;
  texture.needsUpdate = true;

  entity.strokeReplayColourMap = material.map;
  entity.strokeReplayWorkingCanvas = working;
  entity.strokeReplayColourImage = colourImage;
  entity.strokeReplayRevealImage = revealImage;
  entity.strokeReplayBody = bodyRgb(entity);
  entity.strokeReplayAoMap = material.aoMap;
  entity.strokeReplayRoughnessMap = material.roughnessMap;
  material.map = texture;
  material.aoMap = null;
  material.roughnessMap = null;
  material.userData.kidsGalaxyStrokeReplayActive = true;
  material.userData.kidsGalaxyStrokeReplayArmed = true;
  setProgress(material, 0);
  entity.strokeReplayComplete = false;
  return true;
}

function restoreFinishedSurface(entity, material) {
  if (entity.strokeReplayColourMap) material.map = entity.strokeReplayColourMap;
  material.aoMap = entity.strokeReplayAoMap || null;
  material.roughnessMap = entity.strokeReplayRoughnessMap || null;
  material.userData.kidsGalaxyStrokeReplayActive = false;
  material.userData.kidsGalaxyStrokeReplayArmed = false;
  setProgress(material, 1);
  entity.strokeReplayColourMap = null;
  entity.strokeReplayWorkingCanvas = null;
  entity.strokeReplayColourImage = null;
  entity.strokeReplayRevealImage = null;
  entity.strokeReplayAoMap = null;
  entity.strokeReplayRoughnessMap = null;
  entity.strokeReplayComplete = true;
  material.needsUpdate = true;
}

/**
 * Paint the child's strokes onto the spinning planet, then restore the exact
 * finished material. Resolves immediately when replay is skipped.
 *
 * @param {import('./PlanetEntity.js').PlanetEntity} entity
 * @param {{ durationMs?: number }} [options]
 */
export function playStrokeReplay(entity, options = {}) {
  const material = entity?.mesh?.material;
  if (!armStrokeReplay(entity) || !material) {
    if (entity) entity.strokeReplayComplete = true;
    return Promise.resolve(false);
  }

  const duration = options.durationMs ?? STROKE_REPLAY_MS;
  const started = performance.now();

  return new Promise((resolve) => {
    const tick = () => {
      if (entity.disposed) {
        resolve(false);
        return;
      }
      const progress = Math.min(1, Math.max(0, (performance.now() - started) / duration));
      paintReplayFrame(
        entity.strokeReplayWorkingCanvas,
        entity.strokeReplayColourImage,
        entity.strokeReplayRevealImage,
        entity.strokeReplayBody,
        progress,
      );
      if (material.map) material.map.needsUpdate = true;
      setProgress(material, progress);
      if (progress < 1) {
        requestAnimationFrame(tick);
        return;
      }
      restoreFinishedSurface(entity, material);
      resolve(true);
    };
    requestAnimationFrame(tick);
  });
}

/** Show the finished surface immediately, with no painting animation. */
export function skipStrokeReplay(entity) {
  if (!entity) return;
  entity.strokeReplayComplete = true;
  const material = entity.mesh?.material;
  if (material?.userData) {
    material.userData.kidsGalaxyStrokeReplayActive = false;
    material.userData.kidsGalaxyStrokeReplayProgress = 1;
  }
}

import { prefersReducedMotion } from './MotionPolicy.js';
import {
  armStrokeReplay,
  playStrokeReplay,
  shouldReplayStrokes,
  skipStrokeReplay,
} from './StrokeReplay.js';
import { tuneAtmosphereRim } from './AtmosphereRim.js';

function currentBehavior() {
  return globalThis.kidsGalaxy?.engine?.behaviorController?.current || {};
}

/**
 * Hold a celebrating planet on its body colour before the mesh is shown, so
 * the finished drawing never flashes up and then disappears into a replay.
 *
 * @param {import('./PlanetEntity.js').PlanetEntity} entity
 */
export function prepareArrivalReveal(entity) {
  const behavior = currentBehavior();
  tuneAtmosphereRim(entity, behavior);
  if (!shouldReplayStrokes(entity, behavior, prefersReducedMotion())) {
    skipStrokeReplay(entity);
    return false;
  }
  return armStrokeReplay(entity);
}

/**
 * Scale a new planet in and, when allowed, replay its strokes.
 *
 * @param {import('./PlanetEntity.js').PlanetEntity} entity
 */
export function playArrivalPresentation(entity) {
  if (!entity || entity.disposed) return Promise.resolve(false);
  if (entity.celebrate) entity.animator?.scaleIn(entity.mesh);

  const behavior = currentBehavior();
  if (!shouldReplayStrokes(entity, behavior, prefersReducedMotion())) {
    skipStrokeReplay(entity);
    return Promise.resolve(false);
  }
  return playStrokeReplay(entity);
}

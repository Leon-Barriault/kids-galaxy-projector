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
 * Let a new planet grow into its place. Its strokes follow when its moment has
 * come: when the camera is near, or at once if the camera does not come.
 *
 * @param {import('./PlanetEntity.js').PlanetEntity} entity
 */
export async function playArrivalPresentation(entity) {
  if (!entity.celebrate) return false;
  entity.animator.scaleIn(entity.mesh);
  await entity.turnToPaint;
  if (entity.disposed) return false;
  if (!shouldReplayStrokes(entity, currentBehavior(), prefersReducedMotion())) {
    skipStrokeReplay(entity);
    return false;
  }
  return playStrokeReplay(entity);
}

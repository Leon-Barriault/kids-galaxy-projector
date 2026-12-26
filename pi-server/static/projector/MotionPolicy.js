/** Wall motion policy: manager calm mode and the browser reduced-motion hint. */

export const CALM_PLANET_SPEED = 0.25;

export function prefersReducedMotion(media = globalThis.matchMedia) {
  try {
    return Boolean(media?.('(prefers-reduced-motion: reduce)')?.matches);
  } catch (_error) {
    return false;
  }
}

export function wallPrefersCalmMotion(behavior, reducedMotion = prefersReducedMotion()) {
  // Missing calm_mode means the room default: calm sky is on.
  return behavior?.calm_mode !== false || reducedMotion;
}

export function effectivePlanetSpeed(behavior, reducedMotion = prefersReducedMotion()) {
  const requested = Number(behavior?.planet_speed);
  const speed = Number.isFinite(requested) && requested > 0 ? requested : 1;
  if (wallPrefersCalmMotion(behavior, reducedMotion)) {
    return Math.min(speed, CALM_PLANET_SPEED);
  }
  return speed;
}

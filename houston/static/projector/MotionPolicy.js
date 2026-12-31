/** Wall motion policy: manager calm mode and the browser reduced-motion hint. */

export const CALM_PLANET_SPEED = 0.25;
/** A friend goes round its planet in about eighteen seconds, so that children see it move. */
export const FRIEND_SPEED = 0.8;
/** On these days nothing on the wall hurries. */
export const QUIET_THEMES = new Set(['night-sky', 'remembrance-day']);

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

/** The calm sky slows the planets down. Their moons would seem to stand still then. */
export function effectiveFriendSpeed(behavior, reducedMotion = prefersReducedMotion()) {
  const planets = effectivePlanetSpeed(behavior, reducedMotion);
  const quiet = reducedMotion || QUIET_THEMES.has(behavior?.theme);
  return quiet ? planets : Math.max(planets, FRIEND_SPEED);
}

/**
 * Where the wall looks from.
 *
 * The whole gallery fits in one view: no planet leaves the wall, and none is
 * smaller than 75 pixels on a 1080p projector. check_orbit_lanes.mjs measures
 * both with these numbers, so change them together with the orbits.
 */
const DESIGNED_FOR = 16 / 9;
const FOV_DEGREES = 34;

/** @type {readonly [number, number, number]} */
export const GALLERY_EYE = Object.freeze([0, 9, 33]);
/**
 * A little low, so the words have the bottom of the wall to themselves.
 * @type {readonly [number, number, number]}
 */
export const GALLERY_TARGET = Object.freeze([0, -0.9, 0]);

/**
 * Vertical field of view for the shape of the projector. A picture less wide than
 * 16:9 shows more sky above and below, so the outer orbit is never cut off.
 */
export function galleryFov(aspect) {
  const half = Math.tan(((FOV_DEGREES / 2) * Math.PI) / 180);
  const fitted = half * Math.max(1, DESIGNED_FOR / Math.max(0.1, aspect));
  return (Math.atan(fitted) * 360) / Math.PI;
}

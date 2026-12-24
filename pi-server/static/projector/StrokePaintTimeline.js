/**
 * When each painted texel appears during an arrival stroke replay.
 *
 * Pure arithmetic: no three.js. ManifestMaps records a 0..1 paint time per
 * texel so the projector can draw the child's strokes in order, along each
 * path, then settle on the finished surface.
 */

const clamp = (value, min, max) => Math.min(max, Math.max(min, value));

/**
 * Closest point on a polyline, as a 0..1 distance along the path.
 *
 * @param {Array<[number, number]>} points
 * @param {number} x
 * @param {number} y
 */
export function closestPathParameter(points, x, y) {
  if (!Array.isArray(points) || points.length < 2) return 0;

  const lengths = [];
  let total = 0;
  for (let index = 1; index < points.length; index += 1) {
    const length = Math.hypot(
      points[index][0] - points[index - 1][0],
      points[index][1] - points[index - 1][1],
    );
    lengths.push(length);
    total += length;
  }
  if (total <= 1e-8) return 0;

  let best = 0;
  let bestDistance = Number.POSITIVE_INFINITY;
  let walked = 0;
  for (let index = 1; index < points.length; index += 1) {
    const [x0, y0] = points[index - 1];
    const [x1, y1] = points[index];
    const dx = x1 - x0;
    const dy = y1 - y0;
    const denom = dx * dx + dy * dy;
    const t = denom <= 1e-12 ? 0 : clamp(((x - x0) * dx + (y - y0) * dy) / denom, 0, 1);
    const distance = Math.hypot(x - (x0 + dx * t), y - (y0 + dy * t));
    if (distance < bestDistance) {
      bestDistance = distance;
      best = (walked + lengths[index - 1] * t) / total;
    }
    walked += lengths[index - 1];
  }
  return best;
}

/**
 * Paint time for one stroke sample. Unpainted texels stay 0; painted texels
 * land in (0, 1] so a replay can tell body from ink.
 *
 * @param {number} strokeOrder
 * @param {number} strokeCount
 * @param {number} pathT
 */
export function paintTimeForStroke(strokeOrder, strokeCount, pathT) {
  const count = Math.max(1, strokeCount);
  const order = clamp(strokeOrder, 0, count - 1);
  const along = clamp(pathT, 0, 1);
  // Painted texels stay strictly above 0 so a replay can tell ink from body.
  return Math.max(1e-3, (order + along) / count);
}

/**
 * @param {number} strokeCount
 * @returns {Float32Array}
 */
export function createPaintTimeline(texelCount) {
  return new Float32Array(texelCount);
}

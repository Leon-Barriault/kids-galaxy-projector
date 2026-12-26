/**
 * When each painted texel appears during an arrival stroke replay.
 *
 * Pure arithmetic: no three.js. ManifestMaps records a 0..1 paint time per
 * texel so the projector can draw the child's strokes in order, along each
 * path, then settle on the finished surface.
 */

const clamp = (value, min, max) => Math.min(max, Math.max(min, value));

/** Pieces of a line that are skipped together when they are all too far away. */
const PIECES_PER_GROUP = 16;
/** So rounding can never skip a piece that is exactly as near. */
const SAFE_MARGIN = 1 + 1e-9;

/**
 * Measure a line once, then answer "how far along it is the nearest point?" for
 * as many places as needed.
 *
 * The surface builder asks for every painted texel, and a child can draw for
 * minutes without lifting the finger. Measuring the line again each time made
 * that planet take half a minute to reach the wall.
 *
 * @param {Array<[number, number]>} points
 * @returns {(x: number, y: number) => number} 0..1 distance along the line
 */
export function createPathClock(points) {
  const count = Array.isArray(points) ? points.length - 1 : 0;
  if (count < 1) return () => 0;

  const startX = new Float64Array(count);
  const startY = new Float64Array(count);
  const deltaX = new Float64Array(count);
  const deltaY = new Float64Array(count);
  const square = new Float64Array(count);
  const length = new Float64Array(count);
  const walked = new Float64Array(count);
  const groups = Math.ceil(count / PIECES_PER_GROUP);
  // Left, top, right and bottom of each group.
  const box = new Float64Array(groups * 4);
  let total = 0;
  for (let piece = 0; piece < count; piece += 1) {
    const [x0, y0] = points[piece];
    const [x1, y1] = points[piece + 1];
    startX[piece] = x0;
    startY[piece] = y0;
    deltaX[piece] = x1 - x0;
    deltaY[piece] = y1 - y0;
    square[piece] = deltaX[piece] ** 2 + deltaY[piece] ** 2;
    length[piece] = Math.hypot(deltaX[piece], deltaY[piece]);
    walked[piece] = total;
    total += length[piece];

    const at = Math.floor(piece / PIECES_PER_GROUP) * 4;
    const first = piece % PIECES_PER_GROUP === 0;
    box[at] = Math.min(first ? x0 : box[at], x0, x1);
    box[at + 1] = Math.min(first ? y0 : box[at + 1], y0, y1);
    box[at + 2] = Math.max(first ? x0 : box[at + 2], x0, x1);
    box[at + 3] = Math.max(first ? y0 : box[at + 3], y0, y1);
  }
  if (total <= 1e-8) return () => 0;

  const partOf = (piece, x, y) => {
    if (square[piece] <= 1e-12) return 0;
    const reach = (x - startX[piece]) * deltaX[piece] + (y - startY[piece]) * deltaY[piece];
    return clamp(reach / square[piece], 0, 1);
  };
  const distanceTo = (piece, part, x, y) =>
    Math.hypot(
      x - (startX[piece] + deltaX[piece] * part),
      y - (startY[piece] + deltaY[piece] * part),
    );

  // The next texel is beside the last one, so its answer is a good first guess.
  // It only decides what can be skipped: the first nearest piece still wins.
  let nearby = 0;
  return (x, y) => {
    let within = distanceTo(nearby, partOf(nearby, x, y), x, y);
    let nearest = Number.POSITIVE_INFINITY;
    let along = 0;
    for (let group = 0; group < groups; group += 1) {
      const at = group * 4;
      const outX = Math.max(box[at] - x, 0, x - box[at + 2]);
      const outY = Math.max(box[at + 1] - y, 0, y - box[at + 3]);
      if (outX * outX + outY * outY > within * within * SAFE_MARGIN) continue;

      const from = group * PIECES_PER_GROUP;
      const to = Math.min(count, from + PIECES_PER_GROUP);
      for (let piece = from; piece < to; piece += 1) {
        const part = partOf(piece, x, y);
        const distance = distanceTo(piece, part, x, y);
        if (distance >= nearest) continue;
        nearest = distance;
        nearby = piece;
        along = (walked[piece] + length[piece] * part) / total;
        within = Math.min(within, distance);
      }
    }
    return along;
  };
}

/**
 * Closest point on a polyline, as a 0..1 distance along the path. For one
 * question only: ask createPathClock when there are many.
 *
 * @param {Array<[number, number]>} points
 * @param {number} x
 * @param {number} y
 */
export function closestPathParameter(points, x, y) {
  return createPathClock(points)(x, y);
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

/** The soft edge of a line lies this far outside the line itself, in texels. */
const EDGE_REACH = 2;

/**
 * What every texel shows while a drawing is painted: when its last line comes, and
 * which earlier line can be seen there until then.
 */
export class PaintTimeline {
  /**
   * @param {number} width longitude, which wraps
   * @param {number} height
   */
  constructor(width, height) {
    this.width = width;
    const texels = width * height;
    /** The line that comes last, or -1 where the planet stays bare. */
    this.line = new Int32Array(texels).fill(-1);
    /** When it comes, 0..1. */
    this.paintAt = new Float32Array(texels);
    /** The line that can be seen until then, or -1 for the bare planet. */
    this.beneath = new Int32Array(texels).fill(-1);
    this.beneathAt = new Float32Array(texels);
  }

  /**
   * A line comes over a texel.
   *
   * @param {number} texel
   * @param {number} line
   * @param {number} time
   * @param {number} owner the line that filled this texel until now, or -1
   */
  cover(texel, line, time, owner) {
    if (this.line[texel] !== line) {
      // Under the soft edge of a line, what lies beneath is known already.
      if (this.line[texel] === owner) this.beneathAt[texel] = this.paintAt[texel];
      else if (owner < 0) this.beneathAt[texel] = 0;
      this.beneath[texel] = owner;
      this.line[texel] = line;
    }
    this.paintAt[texel] = time;
  }

  /**
   * Let every line reach a little past its edge. The picture of the times is read
   * with blending, and its texels are larger than those of the colours, so without
   * this the outline of a line would show before the line. The soft shadow beside
   * a line reaches further, but only over bare planet, which looks the same before
   * and after.
   *
   * @param {Int32Array} owner the line that fills each texel in the end, or -1
   * @param {number} reach in texels
   */
  spread(owner, reach) {
    for (let step = 0; step < reach; step += 1) this.handOn(owner, step < EDGE_REACH);
  }

  handOn(owner, overOtherLines) {
    const { width } = this;
    const [line, time] = [this.line.slice(), this.paintAt.slice()];
    for (let texel = 0; texel < time.length; texel += 1) {
      if (time[texel] > 0 && !overOtherLines) continue;
      const column = texel % width;
      let from = texel;
      for (const neighbour of [
        column + 1 < width ? texel + 1 : texel + 1 - width,
        column > 0 ? texel - 1 : texel - 1 + width,
        texel - width,
        texel + width,
      ]) {
        if (time[neighbour] > time[from] && line[neighbour] !== line[texel]) from = neighbour;
      }
      if (from !== texel) this.cover(texel, line[from], time[from], owner[texel]);
    }
  }
}

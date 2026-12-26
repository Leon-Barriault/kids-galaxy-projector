/**
 * The colours of a planet, painted at four times the size of its relief.
 *
 * The relief map only says how high the paint stands, so it can stay small. The
 * colours are what a child looks for from close by: they are drawn at full size
 * by the browser's own line renderer, and their edges are smooth.
 *
 * Canvas and arithmetic only, no three.js: this also runs in ManifestMapsWorker.
 */
import { discPointForTexel } from './FrontViewProjection.js';
import { createCanvas } from './ReliefFields.js';

export const COLOUR_SCALE = 4;
/** A pixel counts as paint when nothing of the planet shines through any more. */
const FULLY_PAINTED = 250;

function paper(width, height, colour) {
  const canvas = createCanvas(width, height);
  // Read back by the pixel, so it is kept in memory and not on the graphics card.
  const context = canvas?.getContext('2d', { alpha: false, willReadFrequently: true });
  if (!context) return null;
  context.fillStyle = colour;
  context.fillRect(0, 0, width, height);
  context.lineCap = 'round';
  context.lineJoin = 'round';
  return context;
}

const css = (rgb) => `rgb(${rgb.join(',')})`;

function traceLine(context, points) {
  context.beginPath();
  points.forEach(([x, y], index) => (index ? context.lineTo(x, y) : context.moveTo(x, y)));
  context.stroke();
}

/**
 * A line that runs round the planet: drawn three times, so that what leaves the
 * map on one side comes back in on the other.
 */
export function traceRoundPlanet(context, points, width) {
  for (const shift of [-width, 0, width]) {
    traceLine(context, points.map(([x, y]) => [x + shift, y]));
  }
}

/**
 * Bare runs between two bands, column by column.
 *
 * Only a sliver between bands counts. A run that reaches a pole, or one taller
 * than `tallest`, is the sky the child meant to leave.
 *
 * @param {{ width: number, height: number, isPainted: (index: number) => boolean,
 *   centres: number[], tallest: number }} map `centres` are the middles of the bands, 0..1
 * @returns {Generator<{ column: number, from: number, to: number }>}
 */
export function* gapsBetweenBands({ width, height, isPainted, centres, tallest }) {
  if (centres.length < 2) return;
  for (let column = 0; column < width; column += 1) {
    let row = 0;
    while (row < height) {
      if (isPainted(row * width + column)) {
        row += 1;
        continue;
      }
      const from = row;
      while (row < height && !isPainted(row * width + column)) row += 1;
      const to = row - 1;
      if (from === 0 || to === height - 1 || to - from + 1 > tallest) continue;
      const middle = ((from + to) * 0.5) / Math.max(1, height - 1);
      if (centres.some((centre) => centre < middle) && centres.some((centre) => centre > middle)) {
        yield { column, from, to };
      }
    }
  }
}

/**
 * Give each half of a gap the colour of the band it is nearest to.
 *
 * @param {Uint8ClampedArray} pixels RGBA, changed in place
 * @param {number} width
 * @param {Iterable<{ column: number, from: number, to: number }>} gaps
 */
export function paintGaps(pixels, width, gaps) {
  for (const { column, from, to } of gaps) {
    for (let row = from; row <= to; row += 1) {
      const source = (row - from <= to - row ? from - 1 : to + 1) * width + column;
      const target = row * width + column;
      for (let channel = 0; channel < 3; channel += 1) {
        pixels[target * 4 + channel] = pixels[source * 4 + channel];
      }
    }
  }
}

/**
 * The classic look: ribbons and caps painted straight onto the map of the planet.
 *
 * Sizes and points are given for a map of `width` by `height`; the result is
 * COLOUR_SCALE times as large.
 *
 * @param {{ body: number[], width: number, height: number, centres: number[], tallest: number,
 *   strokes: Array<{ colour: number[], lineWidth: number, points: number[][], caps: number[][] }> }} planet
 */
export function paintRibbons({ body, strokes, centres, tallest, width, height }) {
  const [fullWidth, fullHeight] = [width * COLOUR_SCALE, height * COLOUR_SCALE];
  const paint = (background, colourOf) => {
    const context = paper(fullWidth, fullHeight, background);
    if (!context) return null;
    context.scale(COLOUR_SCALE, COLOUR_SCALE);
    for (const stroke of strokes) {
      context.strokeStyle = context.fillStyle = colourOf(stroke);
      context.lineWidth = stroke.lineWidth;
      traceRoundPlanet(context, stroke.points, width);
      for (const [from, to] of stroke.caps) context.fillRect(0, from, width, to - from + 1);
    }
    return context;
  };
  const colour = paint(css(body), (stroke) => css(stroke.colour));
  if (!colour || centres.length < 2) return colour?.canvas ?? null;

  // The same strokes in white on black say which pixels are bare planet.
  const mask = paint('#000', () => '#fff').getImageData(0, 0, fullWidth, fullHeight).data;
  const image = colour.getImageData(0, 0, fullWidth, fullHeight);
  paintGaps(image.data, fullWidth, gapsBetweenBands({
    width: fullWidth,
    height: fullHeight,
    isPainted: (index) => mask[index * 4] >= FULLY_PAINTED,
    centres,
    tallest: tallest * COLOUR_SCALE,
  }));
  colour.putImageData(image, 0, 0);
  return colour.canvas;
}

/**
 * Wrap a square picture of the disc round the planet, blending four pixels at a
 * time. The far side is the mirror image, so half the map is the other half read
 * backwards.
 *
 * @param {Uint8ClampedArray} disc RGBA, `size` by `size`
 * @param {Uint8ClampedArray} map RGBA, `width` by `height`, filled in place
 */
export function wrapDisc(disc, size, map, width, height) {
  const half = size / 2;
  const last = size - 1.001;
  for (let row = 0; row < height; row += 1) {
    for (let column = 0; column < width / 2; column += 1) {
      const [across, down] = discPointForTexel((column + 0.5) / width, (row + 0.5) / height);
      const x = Math.min(last, Math.max(0, half + across * half - 0.5));
      const y = Math.min(last, Math.max(0, half + down * half - 0.5));
      const [left, top] = [Math.floor(x), Math.floor(y)];
      const [right, low] = [x - left, y - top];
      const source = (top * size + left) * 4;
      const below = source + size * 4;
      const target = (row * width + column) * 4;
      const mirror = (row * width + (width - 1 - column)) * 4;
      for (let channel = 0; channel < 3; channel += 1) {
        const upper = disc[source + channel] * (1 - right) + disc[source + 4 + channel] * right;
        const lower = disc[below + channel] * (1 - right) + disc[below + 4 + channel] * right;
        map[target + channel] = map[mirror + channel] = upper * (1 - low) + lower * low;
      }
      map[target + 3] = map[mirror + 3] = 255;
    }
  }
}

/**
 * The look "like the drawing": painted on the child's disc, then wrapped round.
 *
 * Points and line widths are in disc radii. The result is COLOUR_SCALE times as
 * large as a map of `width` by `height`.
 *
 * @param {{ body: number[], width: number, height: number,
 *   strokes: Array<{ colour: number[], lineWidth: number, points: number[][] }> }} planet
 */
export function paintDisc({ body, strokes, width, height }) {
  const [fullWidth, fullHeight] = [width * COLOUR_SCALE, height * COLOUR_SCALE];
  // Half the planet shows the disc once, so this keeps every pixel of it.
  const size = fullWidth / 2;
  const disc = paper(size, size, css(body));
  const map = paper(fullWidth, fullHeight, css(body));
  if (!disc || !map) return null;
  disc.translate(size / 2, size / 2);
  disc.scale(size / 2, size / 2);
  for (const stroke of strokes) {
    disc.strokeStyle = css(stroke.colour);
    disc.lineWidth = stroke.lineWidth;
    traceLine(disc, stroke.points);
  }
  const image = map.createImageData(fullWidth, fullHeight);
  wrapDisc(disc.getImageData(0, 0, size, size).data, size, image.data, fullWidth, fullHeight);
  map.putImageData(image, 0, 0);
  return map.canvas;
}

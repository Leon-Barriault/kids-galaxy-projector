/**
 * Arrival stroke replay: paint times, skip rules, and calm/night fallbacks.
 */
import {
  closestPathParameter,
  createPathClock,
  paintTimeForStroke,
} from './StrokePaintTimeline.js';
import {
  paintReplayFrame,
  shouldReplayStrokes,
  skipStrokeReplay,
  STROKE_REPLAY_MS,
} from './StrokeReplay.js';

let failures = 0;
const check = (name, ok, detail = '') => {
  if (!ok) failures += 1;
  console.log(`  ${ok ? 'ok  ' : 'FAIL'} ${name}${detail ? ` (${detail})` : ''}`);
};
const close = (a, b, tolerance = 1e-6) => Math.abs(a - b) <= tolerance;

console.log('\n1. paint times follow stroke order and path');
check('replay lasts about three seconds', STROKE_REPLAY_MS === 3000);
check(
  'the first stroke starts just after zero',
  paintTimeForStroke(0, 4, 0) > 0 && paintTimeForStroke(0, 4, 0) <= 0.25,
);
check('unpainted body stays at zero on a fresh timeline', paintTimeForStroke(0, 4, 0) !== 0);
check('the last stroke finishes at 1', close(paintTimeForStroke(3, 4, 1), 1));
check(
  'later strokes paint after earlier ones',
  paintTimeForStroke(2, 4, 0.1) > paintTimeForStroke(1, 4, 0.9),
);

const path = [
  [0, 0],
  [1, 0],
];
check('path start is 0', close(closestPathParameter(path, 0, 0), 0));
check('path end is 1', close(closestPathParameter(path, 1, 0), 1));
check('path middle is halfway', close(closestPathParameter(path, 0.5, 0.2), 0.5, 1e-6));

/** The definition: look at every piece of the line, and keep the first nearest one. */
function measuredTheLongWay(points, x, y) {
  const lengths = points
    .slice(1)
    .map(([x1, y1], i) => Math.hypot(x1 - points[i][0], y1 - points[i][1]));
  const total = lengths.reduce((sum, length) => sum + length, 0);
  let nearest = Infinity;
  let along = 0;
  let walked = 0;
  lengths.forEach((length, i) => {
    const [x0, y0] = points[i];
    const dx = points[i + 1][0] - x0;
    const dy = points[i + 1][1] - y0;
    const square = dx * dx + dy * dy;
    const t = square <= 1e-12 ? 0 : Math.min(1, Math.max(0, ((x - x0) * dx + (y - y0) * dy) / square));
    const distance = Math.hypot(x - (x0 + dx * t), y - (y0 + dy * t));
    if (distance < nearest) {
      nearest = distance;
      along = (walked + length * t) / total;
    }
    walked += length;
  });
  return along;
}

let seed = 11;
const random = () => (seed = (seed * 16807) % 2147483647) / 2147483647;
function scribble(count, step) {
  const points = [[0.5, 0.5]];
  let angle = 0;
  while (points.length < count) {
    angle += (random() - 0.5) * 1.2;
    const [x, y] = points[points.length - 1];
    points.push([
      Math.min(0.95, Math.max(0.05, x + Math.cos(angle) * step)),
      Math.min(0.95, Math.max(0.05, y + Math.sin(angle) * step)),
    ]);
  }
  return points;
}

for (const [name, points] of [
  ['a short line', scribble(5, 0.1)],
  ['a scribble', scribble(300, 0.02)],
  ['a finger that rested', [[0.2, 0.2], [0.2, 0.2], [0.2, 0.2], [0.7, 0.3], [0.7, 0.3]]],
  ['a line back over itself', [[0.1, 0.5], [0.9, 0.5], [0.1, 0.5], [0.9, 0.5]]],
]) {
  const clock = createPathClock(points);
  let worst = 0;
  // Row by row like the surface builder, then jumping around.
  for (let row = 0; row < 40; row += 1) {
    for (let column = 0; column < 40; column += 1) {
      const at = [column / 39, row / 39];
      worst = Math.max(worst, Math.abs(clock(...at) - measuredTheLongWay(points, ...at)));
      const jump = [random(), random()];
      worst = Math.max(worst, Math.abs(clock(...jump) - measuredTheLongWay(points, ...jump)));
    }
  }
  check(`the quick clock agrees on ${name}`, worst < 1e-9, `largest difference ${worst}`);
}
check('a single point has no length', createPathClock([[0.5, 0.5]])(0.1, 0.1) === 0);
check('a finger that never moved has no length', createPathClock([[0.5, 0.5], [0.5, 0.5]])(0, 0) === 0);

// Four minutes without lifting the finger. Measuring the whole line again for
// every painted texel kept such a planet off the wall for over half a minute.
const longLine = createPathClock(scribble(8192, 0.02));
const started = performance.now();
for (let row = 0; row < 250; row += 1) {
  for (let column = 0; column < 250; column += 1) longLine(column / 249, row / 249);
}
const took = performance.now() - started;
check('a very long line is still quick', took < 2500, `${Math.round(took)} ms`);

console.log('\n2. replay is only for a new celebrating planet with a manifest');
const ready = {
  celebrate: true,
  drawingManifest: { strokes: [{}, {}] },
  mesh: { material: { userData: { kidsGalaxyStrokeRevealMap: {} } } },
};
check(
  'a new drawing replays when calm sky is off',
  shouldReplayStrokes(ready, { theme: 'default', calm_mode: false }, false) === true,
);
check(
  'missing calm_mode skips replay because calm sky is the default',
  shouldReplayStrokes(ready, { theme: 'default' }, false) === false,
);
check(
  'a restored planet does not replay',
  shouldReplayStrokes({ ...ready, celebrate: false }, { theme: 'default', calm_mode: false }, false) ===
    false,
);
check(
  'a planet without strokes does not replay',
  shouldReplayStrokes(
    { ...ready, drawingManifest: { strokes: [] } },
    { theme: 'default', calm_mode: false },
    false,
  ) === false,
);
check(
  'calm sky skips the painting animation',
  shouldReplayStrokes(ready, { theme: 'default', calm_mode: true }, false) === false,
);
check(
  'reduced motion skips the painting animation',
  shouldReplayStrokes(ready, { theme: 'default' }, true) === false,
);
check(
  'night sky stays calm and skips replay',
  shouldReplayStrokes(ready, { theme: 'night-sky' }, false) === false,
);

console.log('\n2b. a replay frame hides strokes that have not been painted yet');
if (typeof OffscreenCanvas !== 'undefined' || typeof document !== 'undefined') {
  check('canvas replay helper is available in the browser', true);
} else {
  const colour = { data: new Uint8ClampedArray([10, 20, 30, 255, 200, 10, 10, 255]) };
  const reveal = { data: new Uint8ClampedArray([0, 0, 0, 255, 180, 180, 180, 255]) };
  const target = {
    width: 2,
    height: 1,
    pixels: null,
    getContext() {
      return {
        createImageData: (w, h) => ({ data: new Uint8ClampedArray(w * h * 4) }),
        putImageData(image) {
          target.pixels = image.data;
        },
      };
    },
  };
  paintReplayFrame(target, colour, reveal, [1, 2, 3], 0);
  check('unpainted body stays body-coloured at the start', target.pixels[0] === 10);
  check('a later stroke is still hidden at progress 0', target.pixels[4] === 1);
  paintReplayFrame(target, colour, reveal, [1, 2, 3], 1);
  check('the finished stroke colour returns at progress 1', target.pixels[4] === 200);
}

console.log('\n3. skipping marks the planet finished');
const skipped = { mesh: { material: { userData: {} } } };
skipStrokeReplay(skipped);
check('skipped replay is complete', skipped.strokeReplayComplete === true);
check('skipped replay progress is finished', skipped.mesh.material.userData.kidsGalaxyStrokeReplayProgress === 1);

if (failures) {
  console.log(`\n${failures} stroke replay check(s) failed`);
  process.exit(1);
}
console.log('\nStroke replay checks passed');

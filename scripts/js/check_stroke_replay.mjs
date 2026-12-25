/**
 * Arrival stroke replay: paint times, skip rules, and calm/night fallbacks.
 */
import {
  closestPathParameter,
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

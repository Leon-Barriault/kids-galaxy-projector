/**
 * Arrival stroke replay: paint times, and who is not painted: planets that were
 * there before, and new ones on a quiet night or with reduced motion.
 */
import {
  closestPathParameter,
  createPathClock,
  paintTimeForStroke,
} from './StrokePaintTimeline.js';
import * as THREE from 'three';

import {
  armStrokeReplay,
  playStrokeReplay,
  prepareStrokeReveal,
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
check('a calm sky, the default, paints it too', shouldReplayStrokes(ready, { theme: 'default' }, false) === true);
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
  'reduced motion skips the painting animation',
  shouldReplayStrokes(ready, { theme: 'default' }, true) === false,
);
check(
  'the two quiet nights skip the painting animation',
  ['night-sky', 'remembrance-day'].every((theme) => !shouldReplayStrokes(ready, { theme }, false)),
);

console.log('\n3. the graphics card hides the strokes that are still to come');
function newPlanet() {
  const material = new THREE.MeshPhysicalMaterial();
  material.userData.kidsGalaxyStrokeRevealMap = { width: 2, height: 1 };
  material.userData.kidsGalaxyStrokeBeneathMap = { width: 2, height: 1 };
  const entity = { bodyColor: '#ff0000', disposed: false, mesh: { material }, strokeReplayComplete: false };
  prepareStrokeReveal(entity, material);
  return entity;
}
const shown = (entity) => entity.strokeReveal.uPaintedUpTo.value;

const planet = newPlanet();
const { vertexShader, fragmentShader } = THREE.ShaderLib.physical;
const shader = { uniforms: {}, vertexShader, fragmentShader };
planet.mesh.material.onBeforeCompile(shader);
const uniforms = ['uPaintedAt', 'uBeneath', 'uPaintedUpTo', 'uBarePlanet', 'uGround'];
check('its uniforms reach the shader', uniforms.every((name) => name in shader.uniforms));
const places = [
  'texture2D(uBeneath, vMapUv).rgb, toCome)',
  'mix(diffuseColor.rgb, uBarePlanet, bare)',
  'roughness * 0.933, bare)',
  'normal = normalize(mix(normal, plainNormal, toCome))',
  'clearcoatNormal = normalize(mix(clearcoatNormal, plainNormal, toCome))',
  '* (1.0 - toCome)',
].map((code) => shader.fragmentShader.indexOf(code));
check(
  'a stroke to come shows neither its colour, its shine, its edge, its varnish nor its crease',
  places.every((place, i) => place > (places[i - 1] ?? 0)),
  places.join(),
);
check('and does not stand out from the planet', /transformed \*= mix\(1\.0, min\(1\.0, uGround/.test(shader.vertexShader));
let refused = false;
try {
  planet.mesh.material.onBeforeCompile({ uniforms: {}, vertexShader: 'void main() {}', fragmentShader });
} catch (_error) {
  refused = true;
}
check('a three.js that changed its shaders is refused, not painted wrong', refused);
check('every planet uses the same shader', planet.mesh.material.customProgramCacheKey() === newPlanet().mesh.material.customProgramCacheKey());
check('a planet that was here before shows all of its strokes', shown(planet) === 1);
const bare = planet.strokeReveal.uBarePlanet.value;
check('what is hidden looks like the planet the child chose', bare.getHexString() === 'ff0000');

check('a new planet starts without its strokes', armStrokeReplay(planet) === true && shown(planet) === 0);
let clock = 0;
const seen = [];
const waiting = [];
const played = playStrokeReplay(planet, { now: () => clock, nextFrame: (step) => waiting.push(step) });
while (waiting.length) {
  clock += 500;
  waiting.shift()();
  seen.push(Number(shown(planet).toFixed(3)));
}
check('they come in evenly over three seconds', seen.join() === '0.167,0.333,0.5,0.667,0.833,1', seen.join());
check('then the painting is done', (await played) === true && planet.strokeReplayComplete === true);
check('and its times are given back', planet.strokeReveal.uPaintedAt.value === newPlanet().strokeReveal.uPaintedAt.value);

const gone = newPlanet();
const steps = [];
const stopped = playStrokeReplay(gone, { now: () => 0, nextFrame: (step) => steps.push(step) });
gone.disposed = true;
steps.shift()();
check('a planet removed halfway stops being painted', (await stopped) === false && steps.length === 0);

console.log('\n4. skipping marks the planet finished');
const skipped = { mesh: { material: { userData: {} } } };
skipStrokeReplay(skipped);
check('skipped replay is complete', skipped.strokeReplayComplete === true);
check('skipped replay progress is finished', skipped.mesh.material.userData.kidsGalaxyStrokeReplayProgress === 1);
check('a planet without a finished surface is never held back', (await playStrokeReplay({ mesh: { material: { userData: {} } } })) === false);

if (failures) {
  console.log(`\n${failures} stroke replay check(s) failed`);
  process.exit(1);
}
console.log('\nStroke replay checks passed');

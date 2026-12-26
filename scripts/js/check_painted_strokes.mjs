/**
 * A brush stroke is clean from close by.
 *
 * The arithmetic behind Story 2 of the wall's new look, without a canvas or a
 * graphics card: the relief edge is measured against the line that was drawn, the
 * colours are wrapped round the planet without steps, slivers between two bands
 * are closed at full size, and nothing of a line shows before it is painted.
 * check_stroke_edges.py looks at the same promises on real pixels.
 */
import { buildBeveledReliefGeometry, RELIEF_SEGMENTS_H, RELIEF_SEGMENTS_W } from './BeveledPatchRelief.js';
import { roundedRelief } from './ManifestStrokeSurface.js';
import { gapsBetweenBands, paintGaps, wrapDisc } from './PaintedColour.js';
import { createLightBody, pictureOfNormals } from './PlanetBody.js';
import { PAINT_TIME_REACH } from './ManifestMaps.js';
import { AO_TEXELS, chamferDistance, softenRelief } from './ReliefFields.js';
import { PaintTimeline } from './StrokePaintTimeline.js';

let failures = 0;
const check = (name, ok, detail = '') => {
  if (!ok) failures += 1;
  console.log(`  ${ok ? 'ok  ' : 'FAIL'} ${name}${detail ? ` (${detail})` : ''}`);
};

const W = 512;
const H = 256;
const between = (value) => Math.min(1, Math.max(0, value));

console.log('\n1. the edge of the paint follows the line that was drawn');
// A wavy band, covered the way the canvas covers it: texels on the edge in part.
const topAt = (u) => 96.3 + 15 * Math.sin((2 * Math.PI * 2 * u) / W);
const BAND = 26;
const owner = new Int32Array(W * H).fill(-1);
const coverage = new Float32Array(W * H);
for (let v = 0; v < H; v += 1) {
  for (let u = 0; u < W; u += 1) {
    const covered = between(v - topAt(u) + 0.5) * between(topAt(u) + BAND - v + 0.5);
    coverage[v * W + u] = covered;
    if (covered >= 0.5) owner[v * W + u] = 0;
  }
}
const { height: sharp } = roundedRelief(owner, [{ strokeIndex: 0, level: 1, shoulderTexels: 5 }], coverage);
const soft = softenRelief(sharp, coverage, W, H);

/**
 * How rough the edge is, in pixels of a planet 720 pixels wide: the distance of
 * every point from the smooth line through its neighbours.
 */
function roughness(field) {
  const geometry = buildBeveledReliefGeometry({ heightField: field, fieldWidth: W, fieldHeight: H, displacement: 1 });
  const position = geometry.attributes.position.array;
  const columns = RELIEF_SEGMENTS_W + 1;
  const strays = [];
  for (let column = 0; column < RELIEF_SEGMENTS_W; column += 1) {
    const heightAt = (row) => {
      const at = (row * columns + column) * 3;
      return Math.hypot(position[at], position[at + 1], position[at + 2]) - 1.05;
    };
    let row = 0;
    while (row < RELIEF_SEGMENTS_H && heightAt(row + 1) < 0.5) row += 1;
    const [low, high] = [heightAt(row), heightAt(row + 1)];
    const edge = row + (0.5 - low) / (high - low);
    strays.push((edge / RELIEF_SEGMENTS_H) * H - topAt((column / RELIEF_SEGMENTS_W) * W));
  }
  const REACH = 6;
  const texels = strays.map((stray, index) => {
    let nearby = 0;
    for (let step = -REACH; step <= REACH; step += 1) nearby += strays[(index + step + strays.length) % strays.length];
    return stray - nearby / (REACH * 2 + 1);
  });
  return Math.sqrt(texels.reduce((sum, off) => sum + off * off, 0) / texels.length) * (Math.PI / H) * 360;
}
const [before, after] = [roughness(sharp), roughness(soft)];
check('its edge is smooth to a third of a pixel from close by', after < 0.33, `${after.toFixed(2)} px, ${before.toFixed(2)} px before`);
check('the fixture would catch a ragged edge', before > 0.7, `${before.toFixed(2)} px`);
check('the middle of a stroke keeps its height', soft[Math.round(topAt(0) + BAND / 2) * W] > 0.98);
check('bare planet stays flat', soft[20 * W] === 0 && soft[(H - 20) * W] === 0);

const across = new Float32Array(W * H);
for (let v = 100; v < 110; v += 1) for (const u of [W - 3, W - 2, W - 1, 0, 1, 2]) across[v * W + u] = 1;
const wrapped = softenRelief(across, across, W, H);
check('a stroke across the back seam is one stroke', Math.abs(wrapped[105 * W] - wrapped[105 * W + W - 1]) < 1e-6);

console.log('\n2. the light body of the wide view is the same planet');
const full = buildBeveledReliefGeometry({ heightField: soft, fieldWidth: W, fieldHeight: H, displacement: 0.065 });
const light = createLightBody(full);
const pointOf = (geometry, index) => [0, 1, 2].map((axis) => geometry.attributes.position.array[index * 3 + axis]);
check('it has a sixteenth of the triangles', light.index.count * 15 < full.index.count, `${light.index.count / 3} instead of ${full.index.count / 3}`);
const [row, column] = [12, 31];
check(
  'its points are points of the full body',
  pointOf(light, row * (light.parameters.widthSegments + 1) + column).join() ===
    pointOf(full, row * 4 * (full.parameters.widthSegments + 1) + column * 4).join(),
);
check('it is still known as raised paint', light.userData.kidsGalaxyBeveledRelief === true);
let inward = 0;
for (let face = 0; face < light.index.count; face += 3) {
  const [a, b, c] = [0, 1, 2].map((corner) => pointOf(light, light.index.array[face + corner]));
  const [e, f] = [b.map((value, axis) => value - a[axis]), c.map((value, axis) => value - a[axis])];
  const normal = [e[1] * f[2] - e[2] * f[1], e[2] * f[0] - e[0] * f[2], e[0] * f[1] - e[1] * f[0]];
  if (normal[0] * a[0] + normal[1] * a[1] + normal[2] * a[2] < 0) inward += 1;
}
check('every face looks outwards', inward === 0, `${inward}`);
const picture = pictureOfNormals(full);
check('the light falls on every stroke of the full body', picture.image.width === RELIEF_SEGMENTS_W + 1 && picture.image.height === RELIEF_SEGMENTS_H + 1);

console.log('\n3. the drawing is wrapped round the planet without steps');
const size = 256;
const [mapWidth, mapHeight] = [size * 2, size];
const disc = new Uint8ClampedArray(size * size * 4);
for (let y = 0; y < size; y += 1) for (let x = 0; x < size; x += 1) disc.set([x, y, 128, 255], (y * size + x) * 4);
const map = new Uint8ClampedArray(mapWidth * mapHeight * 4);
wrapDisc(disc, size, map, mapWidth, mapHeight);
const texel = (u, v) => Array.from(map.subarray((v * mapWidth + u) * 4, (v * mapWidth + u) * 4 + 4));
const front = texel(mapWidth / 4, mapHeight / 2);
check('the middle of the drawing is the middle of the front', Math.abs(front[0] - 128) <= 1 && Math.abs(front[1] - 128) <= 1, front.join());
let mirrored = true;
let jump = 0;
for (let v = 0; v < mapHeight; v += 7) {
  for (let u = 0; u < mapWidth / 2; u += 1) {
    if (texel(u, v).join() !== texel(mapWidth - 1 - u, v).join()) mirrored = false;
    if (u > 0) jump = Math.max(jump, Math.abs(texel(u, v)[0] - texel(u - 1, v)[0]));
  }
}
check('the far side is the mirror image', mirrored);
check('neighbours on the planet are neighbours on the drawing', jump <= 2, `largest step ${jump} of 255`);

console.log('\n4. a sliver between two bands is closed, the sky is not');
const [red, blue, body] = [[220, 40, 40], [40, 90, 220], [30, 30, 40]];
const bandAt = (y) => (y >= 40 && y < 60 ? red : y >= 70 && y < 90 ? blue : null);
const pixels = new Uint8ClampedArray(4 * 128 * 4);
for (let y = 0; y < 128; y += 1) for (let x = 0; x < 4; x += 1) pixels.set([...(bandAt(y) ?? body), 255], (y * 4 + x) * 4);
const gapsOf = (centres, tallest) => [...gapsBetweenBands({ width: 4, height: 128, isPainted: (index) => bandAt(Math.floor(index / 4)) !== null, centres, tallest })];
const gaps = gapsOf([50 / 127, 80 / 127], 28);
check('one gap in every column', gaps.length === 4 && gaps.every((gap) => gap.from === 60 && gap.to === 69), JSON.stringify(gaps[0]));
paintGaps(pixels, 4, gaps);
const colourAt = (y) => Array.from(pixels.subarray(y * 16, y * 16 + 3)).join();
check('each half takes the colour of its nearer band', colourAt(62) === red.join() && colourAt(67) === blue.join(), `${colourAt(62)} / ${colourAt(67)}`);
check('the sky towards the poles is untouched', colourAt(10) === body.join() && colourAt(120) === body.join());
check('a wide stretch of background is left alone', gapsOf([50 / 127, 80 / 127], 8).length === 0);
check('one band has no gap', gapsOf([50 / 127], 28).length === 0);

console.log('\n5. a drawing is painted line by line');
{
  const [width, height, row] = [16, 8, 3];
  const texel = (column) => row * width + ((column + width) % width);
  const [LAND, RING] = [0, 1];
  const owner = new Int32Array(width * height).fill(-1);
  const timeline = new PaintTimeline(width, height);
  const paint = (line, time, columns, softEdge) => {
    for (const column of columns) {
      timeline.cover(texel(column), line, time, owner[texel(column)]);
      owner[texel(column)] = line;
    }
    timeline.cover(texel(softEdge), line, time, owner[texel(softEdge)]);
  };
  paint(LAND, 0.2, [3, 4, 5, 6, 7, 8, 9], 10);
  paint(RING, 0.8, [5, 6], 7);
  timeline.cover(texel(5), RING, 0.81, RING);
  const shows = (place) => [timeline.paintAt, timeline.beneath, timeline.beneathAt].map((map) => Number(map[place].toFixed(2))).join();
  const at = (column) => shows(texel(column));
  check('the land shows until the ring is painted over it', at(6) === '0.8,0,0.2', at(6));
  check('also where a line crosses itself', at(5) === '0.81,0,0.2', at(5));
  check('and under the soft edge of the ring', at(7) === '0.8,0,0.2', at(7));
  timeline.spread(owner, 4);
  check('nothing of the ring shows beside it too early', at(8) === '0.8,0,0.2' && at(4) === '0.81,0,0.2', `${at(8)} ${at(4)}`);
  check('the rest of the land comes with the land', at(3) === '0.81,0,0.2' && at(2) === '0.2,-1,0', `${at(3)} ${at(2)}`);
  check('the planet beside the land waits for the land', at(11) === '0.2,-1,0', at(11));
  check('it goes round the back', at(-1) === '0.2,-1,0', at(-1));
  check('far away the planet is bare for good', shows(7 * width + 13) === '0,-1,0', shows(7 * width + 13));
}
{
  // A round dab: the soft shadow beside it leans in every direction.
  const size = 64;
  const dab = Uint8Array.from({ length: size * size }, (_, i) => Number(Math.hypot((i % size) - 32, Math.floor(i / size) - 32) < 9));
  const beside = chamferDistance(dab, size, size);
  const timeline = new PaintTimeline(size, size);
  const owner = Int32Array.from(dab, (painted) => painted - 1);
  dab.forEach((painted, texel) => painted && timeline.cover(texel, 0, 0.5, -1));
  timeline.spread(owner, PAINT_TIME_REACH);
  const early = Array.from(beside.keys()).filter((i) => beside[i] < AO_TEXELS && !(timeline.paintAt[i] > 0));
  check('the soft shadow beside a line comes with the line', early.length === 0, `${early.length} texels too early`);
}

if (failures) {
  console.log(`\n${failures} painted stroke check(s) failed`);
  process.exit(1);
}
console.log('\nPainted stroke checks passed');

/**
 * The per-planet surface maps, built from a drawing manifest: colour, the relief
 * height field, crease occlusion and roughness, plus the per-stroke diagnostics
 * the acceptance scripts read. The colours are painted by PaintedColour.js.
 *
 * Pure data work - no three.js, no DOM beyond a 2D canvas - so the same code
 * runs in ManifestMapsWorker.js off the main thread, or on the page as a
 * fallback. Building these maps used to freeze the wall for a moment every
 * time a planet arrived. ManifestStrokeSurface turns the result into the
 * material and the raised geometry.
 */

import {
  canvasPointToDisc,
  discGeometryOf,
  normalizePlanetRendering,
  PLANET_RENDERING_FRONT_VIEW,
  sampleDiscOntoSphere,
  strokeWidthInDiscRadii,
} from './FrontViewProjection.js';
import { gapsBetweenBands, paintDisc, paintRibbons, traceRoundPlanet } from './PaintedColour.js';
import {
  AO_TEXELS,
  bevelProfile,
  buildCreaseAoCanvas,
  createCanvas,
  edgeSeedDistance,
  softenRelief,
} from './ReliefFields.js';
import { createPathClock, PaintTimeline, paintTimeForStroke } from './StrokePaintTimeline.js';

const clamp = (value, min, max) => Math.min(max, Math.max(min, value));
const lerp = (a, b, t) => a + (b - a) * t;

export const TEXTURE_WIDTH = 512;
export const TEXTURE_HEIGHT = 256;
/** How dull the bare planet is, of 255. Paint is shinier the higher it stands. */
export const BARE_ROUGHNESS = 238;
/**
 * The soft shadow beside a line appears together with the line. The time is handed
 * on from neighbour to neighbour, and a slanted way takes a few steps more.
 */
export const PAINT_TIME_REACH = AO_TEXELS + 3;
const POLE_CLAIM_THRESHOLD = 0.22;
// The widest run of background the gap fill will bridge, as a fraction of
// latitude. Without a ceiling it bridged any gap at all, so a child drawing two
// bands near the top and bottom of the disc had the whole 40% of planet between
// them painted in - the trench-filler treating deliberate background as a
// trench, and the body colour they chose surviving only as two thin caps.
//
// A trench is a sliver the projection left between neighbouring marks. Anything
// approaching a quarter of the planet is a decision. 0.22 sits above the 0.16
// that the export contract requires be bridgeable and well below the 0.40 that
// was being swallowed.
const TALLEST_GAP = 0.22 * TEXTURE_HEIGHT;
const VERTICAL_ASPECT_THRESHOLD = 1.55;
const HORIZONTAL_POLE_ASPECT_THRESHOLD = 1.1;
const WRAP_ASPECT_THRESHOLD = 0.72;
const SEAM_BLEND_FRACTION = 0.14;
// Shoulder widths brought in around the shared BEVEL_TEXELS. The 5-11 range
// this replaced was tuned for a smoothstep ramp, which is tangent-flat where it
// leaves the body and so had no crease to protect; a bevel profile puts a wall
// there, and eleven texels of arc on top of it reads as a dome rather than a
// rounded edge. Per-stroke variation is kept - a broad deliberate band should
// still round more softly than a quick thin line - just over a tighter range.
const DEFAULT_SHOULDER_TEXELS = 5;
const MIN_SHOULDER_TEXELS = 3;
const MAX_SHOULDER_TEXELS = 7;
// Relief is real geometry now, so this is a height in world units rather than a
// displacementScale over a 0..1 map. The 0.145 it replaces was not a comparable
// number: displacement of a smoothstep field only ever reached full height at
// the centre of a wide stroke, so most of that scale was never spent. Applied to
// a profile that stands at full height across a whole patch it would put paint
// an eighth of a planet radius proud of the body.
// Raised from 0.048 after seeing it rendered: the patches read as raised but
// thin, where the reference has paint with obvious thickness. The wall is a
// one-texel step, so this is also the wall's steepness - 0.065 puts it at about
// 66 degrees at the equator, up from 59. Past roughly 0.08 the wall approaches
// vertical and the patch stops reading as a laid-on pad and starts reading as a
// mesa, so this is near the top of the useful range rather than the middle.
export const RELIEF_DISPLACEMENT = 0.065;
const MIN_LAYER_LEVEL = 0.42;
const MAX_LAYER_LEVEL = 1.0;
const ORDER_WEIGHT = 0.35;
const WIDTH_WEIGHT = 0.25;
const COVERAGE_WEIGHT = 0.2;
const POLE_WEIGHT = 0.1;
const JITTER_WEIGHT = 0.1;
const RGB_HEX = /^#[0-9a-fA-F]{6}$/;
// Front-view rasterising happens in the disc the child painted in before it is
// looked up onto the sphere. The front hemisphere of the 512x256 body gets 256
// texels across, so twice that in the disc leaves nearest-neighbour sampling
// with nothing to alias.
const DISC_RASTER_SIZE = 512;
// The tablet clips strokes at the guide circle, and so does this - a few
// percent wide. The rim is where the front and its mirror image meet, and a
// clip exactly on it leaves a half-covered texel ring there that reads as a
// faint seam wherever a stroke crosses the limb.
const DISC_CLIP_OVERSCAN = 1.03;

function rgbOf(value, fallback = '#ffffff') {
  const colour = typeof value === 'string' && RGB_HEX.test(value) ? value : fallback;
  return [
    Number.parseInt(colour.slice(1, 3), 16),
    Number.parseInt(colour.slice(3, 5), 16),
    Number.parseInt(colour.slice(5, 7), 16),
  ];
}

export function validManifest(manifest) {
  return (
    manifest?.version === 1 &&
    manifest?.coordinate_space === 'normalized-canvas-v1' &&
    RGB_HEX.test(manifest?.background_color || '') &&
    Array.isArray(manifest?.strokes)
  );
}

function normalizedPoints(stroke) {
  if (!Array.isArray(stroke?.points)) return [];
  return stroke.points
    .filter(
      (point) =>
        Array.isArray(point) &&
        point.length === 2 &&
        Number.isFinite(point[0]) &&
        Number.isFinite(point[1]),
    )
    .map(([x, y]) => [clamp(x, 0, 1), clamp(y, 0, 1)]);
}

function stableStrokeId(stroke, strokeIndex) {
  const value = typeof stroke?.stroke_id === 'string' ? stroke.stroke_id.trim() : '';
  return value || `stroke-${String(strokeIndex).padStart(4, '0')}`;
}

function stableUnitHash(value) {
  let hash = 0x811c9dc5;
  for (let index = 0; index < value.length; index += 1) {
    hash ^= value.charCodeAt(index);
    hash = Math.imul(hash, 0x01000193) >>> 0;
  }
  return hash / 0xffffffff;
}

function smoothstep(value) {
  const t = clamp(value, 0, 1);
  return t * t * (3 - 2 * t);
}

function makePeriodic(points) {
  if (points.length < 2) return points;
  const seamY = (points[0][1] + points[points.length - 1][1]) * 0.5;
  const adjusted = points.map(([x, y]) => {
    const seamDistance = Math.min(x, 1 - x);
    const seamWeight = 1 - smoothstep(seamDistance / SEAM_BLEND_FRACTION);
    return [x, lerp(y, seamY, seamWeight)];
  });
  adjusted[0] = [0, seamY];
  adjusted[adjusted.length - 1] = [1, seamY];
  return adjusted;
}

function strokeProjection(stroke, strokeIndex) {
  const points = normalizedPoints(stroke);
  if (points.length < 2) return null;

  let minX = 1;
  let maxX = 0;
  let minY = 1;
  let maxY = 0;
  let sumY = 0;
  let pathLength = 0;
  points.forEach(([x, y], index) => {
    minX = Math.min(minX, x);
    maxX = Math.max(maxX, x);
    minY = Math.min(minY, y);
    maxY = Math.max(maxY, y);
    sumY += y;
    if (index > 0) {
      pathLength += Math.hypot(x - points[index - 1][0], y - points[index - 1][1]);
    }
  });

  const spanX = Math.max(0.0001, maxX - minX);
  const spanY = Math.max(0.0001, maxY - minY);
  const verticalAspect = spanY / spanX;
  const horizontalAspect = spanX / spanY;
  const nearVertical = verticalAspect >= VERTICAL_ASPECT_THRESHOLD;
  const wrapsLongitude = !nearVertical && horizontalAspect >= WRAP_ASPECT_THRESHOLD;
  const horizontalPoleCandidate =
    !nearVertical && horizontalAspect >= HORIZONTAL_POLE_ASPECT_THRESHOLD;
  const projected = wrapsLongitude
    ? makePeriodic(points.map(([x, y]) => [(x - minX) / spanX, y]))
    : points;

  const widthNormalized = clamp(
    Number(stroke.width_normalized) || Number(stroke.width_px) / 512 || 0.02,
    0.003,
    0.35,
  );
  const halfWidth = widthNormalized * 0.5;
  const colourHex = RGB_HEX.test(stroke?.color || '') ? stroke.color.toLowerCase() : '#ffffff';
  const order = Number.isFinite(Number(stroke?.order)) ? Number(stroke.order) : strokeIndex;
  const coverageMetric = clamp(
    spanX * 0.55 + spanY * 0.25 + Math.min(1, pathLength) * 0.2,
    0,
    1,
  );

  return {
    strokeIndex,
    strokeId: stableStrokeId(stroke, strokeIndex),
    order,
    points: projected,
    minY,
    maxY,
    centerY: sumY / points.length,
    bandFrom: clamp(minY - halfWidth, 0, 1),
    bandTo: clamp(maxY + halfWidth, 0, 1),
    horizontalPoleCandidate,
    // Exposed because the internal gap fill needs the same notion of "a band
    // that goes right round the planet" to decide which background runs are
    // trapped between paint and which are the child's actual sky.
    wrapsLongitude,
    widthNormalized,
    coverageMetric,
    colourHex,
    colour: rgbOf(colourHex, '#ffffff'),
  };
}

/**
 * Close background gaps that are trapped between two wrapped bands.
 *
 * A child who paints two ribbons with a sliver of background between them gets
 * a trench: the base sphere sits a whole relief height below the paint on either
 * side, falls into shadow, and reads as a black stripe rather than as their
 * background colour. Only *internal* runs are filled - anything reaching a pole
 * is the sky they meant to leave, and stays.
 *
 * This ran as a separate outermost stage, ManifestInternalGapFill, which patched
 * the finished albedo canvas and then bridged the relief by rewriting the
 * displacementMap. When relief became geometry that texture stopped existing,
 * and because the stage null-guards carefully it did not fail - it silently
 * stopped bridging, leaving the colour filled and the trench still there.
 * Running here instead means there is nothing to patch afterwards: fill the
 * ownership map and the relief follows, because relief is computed from
 * ownership a few lines further down.
 *
 * It reads the ownership map, which is exact: a test on colours cannot tell
 * unpainted body from a stroke painted in the background colour. The colours of
 * the same gaps are closed at full size by PaintedColour, with the same rule.
 */
export function fillInternalBandGaps(owner, coverage, projections, timeline = null) {
  let texels = 0;
  let widestRun = 0;
  const gaps = gapsBetweenBands({
    width: TEXTURE_WIDTH,
    height: TEXTURE_HEIGHT,
    isPainted: (texel) => owner[texel] >= 0,
    centres: bandCentres(projections),
    tallest: TALLEST_GAP,
  });
  for (const { column, from, to } of gaps) {
    widestRun = Math.max(widestRun, to - from + 1);
    // The bands meet now, so what used to be their edge is inside the paint.
    for (const row of [from - 2, from - 1, to + 1, to + 2]) {
      const edge = row * TEXTURE_WIDTH + column;
      if (owner[edge] >= 0) coverage[edge] = 1;
    }
    for (let row = from; row <= to; row += 1) {
      const texel = row * TEXTURE_WIDTH + column;
      // Nearer neighbour wins, so a gap between two strokes splits down the
      // middle rather than picking one arbitrarily.
      owner[texel] = owner[(row - from <= to - row ? from - 1 : to + 1) * TEXTURE_WIDTH + column];
      // Filled, not feathered: this texel is interior paint now, so it must
      // not be treated as a partly covered edge by the relief pass.
      coverage[texel] = 1;
      // Gap fill is part of the finished surface, so it appears as the
      // replay settles rather than while a neighbouring stroke is drawing.
      timeline?.cover(texel, owner[texel], 1, -1);
      texels += 1;
    }
  }
  return { texels, widestRun };
}

/** Where the bands that go right round the planet sit, from pole to pole. */
function bandCentres(projections) {
  return projections
    .filter((projection) => projection.wrapsLongitude)
    .map((projection) => projection.centerY);
}

/** A stroke of the classic look in texels of the map: a line that may run right round. */
function ribbonOf(projection) {
  return {
    lineWidth: Math.max(2, projection.widthNormalized * TEXTURE_HEIGHT),
    points: projection.points.map(([x, y]) => [x * TEXTURE_WIDTH, y * (TEXTURE_HEIGHT - 1)]),
  };
}

function drawRibbon(mask, ribbon) {
  const context = mask?.getContext('2d', { alpha: true, willReadFrequently: true });
  if (!context) return null;
  context.clearRect(0, 0, TEXTURE_WIDTH, TEXTURE_HEIGHT);
  context.strokeStyle = '#ffffff';
  context.lineCap = 'round';
  context.lineJoin = 'round';
  context.lineWidth = ribbon.lineWidth;
  traceRoundPlanet(context, ribbon.points, TEXTURE_WIDTH);
  return context.getImageData(0, 0, TEXTURE_WIDTH, TEXTURE_HEIGHT).data;
}

function choosePoleOwners(projections) {
  const candidates = projections.filter((projection) => projection.horizontalPoleCandidate);
  // Judged on where a stroke sits, not on how far it reaches.
  //
  // bandFrom/bandTo are the extreme edges anywhere along a stroke, so a mark
  // that merely points at a pole floods the whole cap. Two bands drawn near the
  // top and bottom of a drawing therefore claimed one cap each, flooded inward,
  // met in the middle, and erased the body colour the child chose - the planet
  // came back entirely in the stroke's colour. A tall mark sitting at the
  // equator qualified too, because one of its ends reached far enough north.
  //
  // A stroke that genuinely belongs at a pole has its middle there, not just a
  // fingertip. The centre also cannot be tied by several strokes sharing a
  // baseline, which is how a rainbow's four nested arcs all reported the same
  // bandTo and handed a hemisphere to whichever sorted first.
  const north = candidates
    .filter((projection) => projection.centerY <= POLE_CLAIM_THRESHOLD)
    .sort((a, b) => a.centerY - b.centerY)[0];
  const south = candidates
    .filter((projection) => projection.centerY >= 1 - POLE_CLAIM_THRESHOLD)
    .sort((a, b) => b.centerY - a.centerY)[0];
  return { north: north?.strokeIndex ?? -1, south: south?.strokeIndex ?? -1 };
}

/** Rows of the map a stroke covers all the way round because it closes a pole. */
function capRows(projection, poleOwners) {
  const last = TEXTURE_HEIGHT - 1;
  const caps = [];
  if (projection.strokeIndex === poleOwners.north) {
    caps.push([0, Math.min(last, Math.ceil(projection.bandTo * last))]);
  }
  if (projection.strokeIndex === poleOwners.south) {
    caps.push([Math.max(0, Math.floor(projection.bandFrom * last)), last]);
  }
  return caps;
}

function normalizedMetricScores(projections, selector) {
  const scores = [];
  if (!projections.length) return scores;
  const values = projections.map(selector);
  const minimum = Math.min(...values);
  const maximum = Math.max(...values);
  projections.forEach((projection, index) => {
    scores[projection.strokeIndex] =
      maximum - minimum < 1e-6 ? 0.5 : (values[index] - minimum) / (maximum - minimum);
  });
  return scores;
}

function strokeProfiles(projections, poleOwners) {
  const orderScores = normalizedMetricScores(projections, (projection) => projection.order);
  const widthScores = normalizedMetricScores(projections, (projection) => projection.widthNormalized);
  const coverageScores = normalizedMetricScores(projections, (projection) => projection.coverageMetric);
  return projections.map((projection) => {
    const order = orderScores[projection.strokeIndex] ?? 0.5;
    const width = widthScores[projection.strokeIndex] ?? 0.5;
    const coverage = coverageScores[projection.strokeIndex] ?? 0.5;
    let pole = 0;
    if (projection.strokeIndex === poleOwners.north || projection.strokeIndex === poleOwners.south) {
      pole = 1;
    } else if (
      projection.horizontalPoleCandidate &&
      (projection.bandFrom <= POLE_CLAIM_THRESHOLD * 1.35 ||
        projection.bandTo >= 1 - POLE_CLAIM_THRESHOLD * 1.35)
    ) {
      pole = 0.5;
    }
    const jitter = stableUnitHash(projection.strokeId);
    const score = clamp(
      ORDER_WEIGHT * order +
        WIDTH_WEIGHT * width +
        COVERAGE_WEIGHT * coverage +
        POLE_WEIGHT * pole +
        JITTER_WEIGHT * jitter,
      0,
      1,
    );
    const shoulderScore = clamp(width * 0.65 + coverage * 0.25 + jitter * 0.1, 0, 1);
    return {
      strokeIndex: projection.strokeIndex,
      strokeId: projection.strokeId,
      colour: projection.colourHex,
      level: lerp(MIN_LAYER_LEVEL, MAX_LAYER_LEVEL, score),
      shoulderTexels: lerp(MIN_SHOULDER_TEXELS, MAX_SHOULDER_TEXELS, shoulderScore),
      score,
      components: { order, width, coverage, pole, jitter },
    };
  });
}

export function roundedRelief(owner, profiles, coverage) {
  const texels = TEXTURE_WIDTH * TEXTURE_HEIGHT;
  const far = TEXTURE_WIDTH + TEXTURE_HEIGHT;
  const distance = new Float32Array(texels);
  const profileByStroke = [];
  profiles.forEach((profile) => {
    profileByStroke[profile.strokeIndex] = profile;
  });
  const ownerAt = (v, u) => {
    if (v < 0 || v >= TEXTURE_HEIGHT) return null;
    return owner[v * TEXTURE_WIDTH + ((u + TEXTURE_WIDTH) % TEXTURE_WIDTH)];
  };

  for (let v = 0; v < TEXTURE_HEIGHT; v += 1) {
    for (let u = 0; u < TEXTURE_WIDTH; u += 1) {
      const texel = v * TEXTURE_WIDTH + u;
      const strokeIndex = owner[texel];
      if (strokeIndex < 0) {
        // Half a texel outside rather than zero - see edgeSeedDistance.
        distance[texel] = edgeSeedDistance(0);
        continue;
      }
      const neighbours = [ownerAt(v - 1, u), ownerAt(v + 1, u), ownerAt(v, u - 1), ownerAt(v, u + 1)];
      // Sub-texel seed rather than a flat 1. Coverage says where inside this
      // texel the edge fell, so a sloping band's wall slides smoothly along it
      // instead of snapping to whole rows and growing a staircase of facets.
      distance[texel] = neighbours.some((neighbour) => neighbour !== null && neighbour !== strokeIndex)
        ? edgeSeedDistance(coverage ? coverage[texel] : 1)
        : far;
    }
  }

  const relax = (v, u, dv, du) => {
    const nv = v + dv;
    if (nv < 0 || nv >= TEXTURE_HEIGHT) return;
    const nu = (u + du + TEXTURE_WIDTH) % TEXTURE_WIDTH;
    const texel = v * TEXTURE_WIDTH + u;
    const neighbour = nv * TEXTURE_WIDTH + nu;
    if (owner[texel] < 0 || owner[neighbour] !== owner[texel]) return;
    const candidate = distance[neighbour] + (dv && du ? 1.414 : 1);
    if (candidate < distance[texel]) distance[texel] = candidate;
  };

  for (let pass = 0; pass < 2; pass += 1) {
    for (let v = 0; v < TEXTURE_HEIGHT; v += 1) {
      for (let u = 0; u < TEXTURE_WIDTH; u += 1) {
        relax(v, u, -1, 0);
        relax(v, u, -1, -1);
        relax(v, u, -1, 1);
        relax(v, u, 0, -1);
      }
    }
    for (let v = TEXTURE_HEIGHT - 1; v >= 0; v -= 1) {
      for (let u = TEXTURE_WIDTH - 1; u >= 0; u -= 1) {
        relax(v, u, 1, 0);
        relax(v, u, 1, 1);
        relax(v, u, 1, -1);
        relax(v, u, 0, 1);
      }
    }
  }

  const height = new Float32Array(texels);
  for (let index = 0; index < texels; index += 1) {
    const strokeIndex = owner[index];
    if (strokeIndex < 0) continue;
    const profile = profileByStroke[strokeIndex];
    height[index] =
      (profile?.level || 0.75) *
      bevelProfile(distance[index], profile?.shoulderTexels || DEFAULT_SHOULDER_TEXELS);
  }
  // The distance field goes out with the height because the crease shading needs
  // the identical numbers to darken in the identical place. Note this transform
  // only relaxes within a single owner, so a stroke laid across another is
  // bevelled against its neighbour as well as against the body - which is the
  // layered look the manifest path exists to preserve, and the reason it does
  // not use the shared body-versus-paint transform.
  return { height, distance };
}

/** A picture as large as the relief. `paint` writes the three channels of a texel. */
function paintedCanvas(paint) {
  const canvas = createCanvas(TEXTURE_WIDTH, TEXTURE_HEIGHT);
  const context = canvas?.getContext('2d', { alpha: false });
  if (!context) return null;
  const picture = context.createImageData(TEXTURE_WIDTH, TEXTURE_HEIGHT);
  const { data } = picture;
  for (let texel = 0, at = 0; at < data.length; texel += 1, at += 4) {
    paint(texel, data, at);
    data[at + 3] = 255;
  }
  context.putImageData(picture, 0, 0);
  return canvas;
}

/**
 * How the drawing is painted, for StrokeReplay.js: a picture of the times, the last
 * line in red and the line beneath it in green, and one of the colours beneath.
 */
function paintingOf(timeline, owner, profiles, body) {
  timeline.spread(owner, PAINT_TIME_REACH);
  const { paintAt, beneath, beneathAt } = timeline;
  const colours = new Map(profiles.map(({ strokeIndex, colour }) => [strokeIndex, rgbOf(colour)]));
  return {
    reveal: paintedCanvas((texel, data, at) => {
      data[at] = Math.round(paintAt[texel] * 255);
      data[at + 1] = Math.round(beneathAt[texel] * 255);
    }),
    beneath: paintedCanvas((texel, data, at) => {
      // Where nothing lies beneath, the line itself: blending with a neighbour must
      // not bring in a colour that neither of them has.
      const colour = colours.get(beneath[texel]) ?? colours.get(owner[texel]) ?? body;
      [data[at], data[at + 1], data[at + 2]] = colour;
    }),
  };
}

export function buildManifestMaps(manifest) {
  const texels = TEXTURE_WIDTH * TEXTURE_HEIGHT;
  const owner = new Int32Array(texels).fill(-1);
  const projections = manifest.strokes
    .map((stroke, strokeIndex) => strokeProjection(stroke, strokeIndex))
    .filter(Boolean);
  const poleOwners = choosePoleOwners(projections);
  const profiles = strokeProfiles(projections, poleOwners);
  const mask = createCanvas(TEXTURE_WIDTH, TEXTURE_HEIGHT);
  if (!mask) return null;

  // How much of each texel the owning stroke actually covers. The canvas
  // rasteriser anti-aliases, so this is free - it was being thresholded away at
  // alpha 32 and discarded, which is what quantised every edge to whole texels.
  const coverage = new Float32Array(texels);
  const timeline = new PaintTimeline(TEXTURE_WIDTH, TEXTURE_HEIGHT);
  const strokeCount = Math.max(1, projections.length);
  const strokes = [];

  projections.forEach((projection, strokeOrder) => {
    const ribbon = ribbonOf(projection);
    const alpha = drawRibbon(mask, ribbon);
    if (!alpha) return;
    const pathClock = createPathClock(projection.points);
    for (let index = 0; index < texels; index += 1) {
      const covered = alpha[index * 4 + 3] / 255;
      if (covered <= 0.01) continue;
      const u = (index % TEXTURE_WIDTH) / TEXTURE_WIDTH;
      const v = Math.floor(index / TEXTURE_WIDTH) / Math.max(1, TEXTURE_HEIGHT - 1);
      const time = paintTimeForStroke(strokeOrder, strokeCount, pathClock(u, v));
      timeline.cover(index, projection.strokeIndex, time, owner[index]);
      // Ownership flips at the halfway point, which is where the painted colour
      // changes too; coverage records where inside the texel the edge fell.
      if (covered >= 0.5) owner[index] = projection.strokeIndex;
      if (covered > coverage[index]) coverage[index] = covered;
    }
    const caps = capRows(projection, poleOwners);
    for (const [from, to] of caps) {
      const time = paintTimeForStroke(strokeOrder, strokeCount, 1);
      for (let index = from * TEXTURE_WIDTH; index < (to + 1) * TEXTURE_WIDTH; index += 1) {
        timeline.cover(index, projection.strokeIndex, time, owner[index]);
        owner[index] = projection.strokeIndex;
      }
    }
    strokes.push({ ...ribbon, caps, colour: projection.colour });
  });

  // Before the relief pass, so a bridged gap is raised by the same code that
  // raises everything else rather than by a later correction.
  const gaps = fillInternalBandGaps(owner, coverage, projections, timeline);

  return finishManifestMaps({
    owner,
    colour: paintRibbons({
      body: rgbOf(manifest.background_color),
      strokes,
      centres: bandCentres(projections),
      tallest: TALLEST_GAP,
      width: TEXTURE_WIDTH,
      height: TEXTURE_HEIGHT,
    }),
    coverage,
    profiles,
    gaps,
    renderedStrokeCount: strokes.length,
    poleOwners,
    timeline,
    body: rgbOf(manifest.background_color),
  });
}

/**
 * Relief, occlusion and roughness from finished ownership maps.
 *
 * Shared by both projections so the painted-toy finish cannot drift between
 * them: whichever way the drawing was laid onto the sphere, the paint is
 * raised, creased and coated by exactly the same code.
 */
function finishManifestMaps({
  owner,
  colour,
  coverage,
  profiles,
  gaps,
  renderedStrokeCount,
  poleOwners,
  timeline,
  body,
}) {
  if (!colour) return null;
  const { height: sharp, distance } = roundedRelief(owner, profiles, coverage);
  const height = softenRelief(sharp, coverage, TEXTURE_WIDTH, TEXTURE_HEIGHT);
  const diagnostics = profiles.map((profile) => ({
    strokeId: profile.strokeId,
    strokeIndex: profile.strokeIndex,
    colour: profile.colour,
    level: profile.level,
    score: profile.score,
    shoulderTexels: profile.shoulderTexels,
    components: { ...profile.components },
  }));
  return {
    // The stroke colours the tablet sent and nothing else. Creases are darkened
    // by the occlusion map: baked in here they made the flat colours muddy.
    colour,
    // No height canvas: the relief is in the vertices, so handing a
    // displacementMap to the material as well would raise every stroke twice.
    reliefField: height,
    occlusion: buildCreaseAoCanvas({
      owner,
      distanceIn: distance,
      width: TEXTURE_WIDTH,
      height: TEXTURE_HEIGHT,
    }),
    roughness: paintedCanvas((texel, data, at) => {
      data.fill(BARE_ROUGHNESS - height[texel] * 72, at, at + 3);
    }),
    internalGapTexels: gaps.texels,
    internalGapWidestRun: gaps.widestRun,
    strokeCount: renderedStrokeCount,
    layerLevels: diagnostics.map((profile) => profile.level),
    strokeProfiles: diagnostics,
    northPoleStroke: poleOwners.north,
    southPoleStroke: poleOwners.south,
    ...paintingOf(timeline, owner, profiles, body),
  };
}

/**
 * Rasterise the manifest strokes in the disc the child actually saw.
 *
 * Same ownership rule as the classic pass - the owning stroke flips at half
 * coverage - only in disc space and without any of the ribbon, pole or gap
 * interpretation, because in this projection nothing needs interpreting: a mark
 * stays where it was drawn.
 *
 * @param {any[]} strokes `strokeIndex`, and `points` and `lineWidth` in disc radii
 */
function rasteriseDisc(strokes) {
  const size = DISC_RASTER_SIZE;
  const texels = size * size;
  const owner = new Int32Array(texels).fill(-1);
  const coverage = new Float32Array(texels);
  const timeline = new PaintTimeline(size, size);

  const mask = createCanvas(size, size);
  const context = mask?.getContext('2d', { alpha: true, willReadFrequently: true });
  if (!context) return null;
  const half = size / 2;
  strokes.forEach((stroke, strokeOrder) => {
    /** @type {Array<[number, number]>} */
    const points = stroke.points.map(([x, y]) => [half + x * half, half + y * half]);
    const lineWidth = stroke.lineWidth * half;
    const pathClock = createPathClock(points);

    // Only the stroke's own footprint is read back. A full-disc read per stroke
    // is a quarter of a million texels each, almost all of them empty.
    const pad = lineWidth / 2 + 2;
    const xs = points.map(([x]) => x);
    const ys = points.map(([, y]) => y);
    const left = Math.max(0, Math.floor(Math.min(...xs) - pad));
    const top = Math.max(0, Math.floor(Math.min(...ys) - pad));
    const right = Math.min(size, Math.ceil(Math.max(...xs) + pad));
    const bottom = Math.min(size, Math.ceil(Math.max(...ys) + pad));
    if (right <= left || bottom <= top) return;

    context.clearRect(0, 0, size, size);
    context.save();
    context.beginPath();
    context.arc(half, half, half * DISC_CLIP_OVERSCAN, 0, Math.PI * 2);
    context.clip();
    context.strokeStyle = '#ffffff';
    context.lineCap = 'round';
    context.lineJoin = 'round';
    context.lineWidth = lineWidth;
    context.beginPath();
    points.forEach(([x, y], index) => {
      if (index === 0) context.moveTo(x, y);
      else context.lineTo(x, y);
    });
    context.stroke();
    context.restore();

    const boxWidth = right - left;
    const alpha = context.getImageData(left, top, boxWidth, bottom - top).data;
    for (let row = top; row < bottom; row += 1) {
      for (let column = left; column < right; column += 1) {
        const covered = alpha[((row - top) * boxWidth + (column - left)) * 4 + 3] / 255;
        if (covered <= 0.01) continue;
        const index = row * size + column;
        const time = paintTimeForStroke(strokeOrder, strokes.length, pathClock(column, row));
        timeline.cover(index, stroke.strokeIndex, time, owner[index]);
        if (covered >= 0.5) owner[index] = stroke.strokeIndex;
        if (covered > coverage[index]) coverage[index] = covered;
      }
    }
  });

  const { line, paintAt, beneath, beneathAt } = timeline;
  return { size, owner, coverage, line, paintAt, beneath, beneathAt };
}

/**
 * Front-view maps: the disc is the face of the planet, its mirror the back.
 *
 * No ribbons, no pole caps, no gap bridging. A stripe that crosses the disc
 * still becomes a ring, because that is what the mirrored lookup does to it;
 * a spot, a face or a continent stays a spot, a face or a continent.
 */
export function buildFrontViewMaps(manifest) {
  const projections = manifest.strokes
    .map((stroke, strokeIndex) => strokeProjection(stroke, strokeIndex))
    .filter(Boolean)
    // Stroke metadata (order, width, coverage) still drives relief height. The
    // pole term does not apply here - nothing is claiming a cap.
    .map((projection) => ({ ...projection, horizontalPoleCandidate: false }));
  const geometry = discGeometryOf(manifest.canvas);
  const strokes = projections.map((projection) => ({
    strokeIndex: projection.strokeIndex,
    colour: projection.colour,
    // Never thinner than two texels of the disc the relief is read from.
    lineWidth: Math.max(4 / DISC_RASTER_SIZE, strokeWidthInDiscRadii(projection.widthNormalized)),
    points: normalizedPoints(manifest.strokes[projection.strokeIndex]).map((point) =>
      canvasPointToDisc(point, geometry),
    ),
  }));
  const disc = rasteriseDisc(strokes);
  if (!disc) return null;
  const { owner, coverage, ...times } = sampleDiscOntoSphere(disc, {
    width: TEXTURE_WIDTH,
    height: TEXTURE_HEIGHT,
  });
  const timeline = Object.assign(new PaintTimeline(TEXTURE_WIDTH, TEXTURE_HEIGHT), times);
  const poleOwners = { north: -1, south: -1 };
  return finishManifestMaps({
    owner,
    colour: paintDisc({
      body: rgbOf(manifest.background_color),
      strokes,
      width: TEXTURE_WIDTH,
      height: TEXTURE_HEIGHT,
    }),
    coverage,
    profiles: strokeProfiles(projections, poleOwners),
    gaps: { texels: 0, widestRun: 0 },
    renderedStrokeCount: strokes.length,
    poleOwners,
    timeline,
    body: rgbOf(manifest.background_color),
  });
}

/** Maps for whichever rendering the operator chose on the manager tablet. */
export function buildSurfaceMaps(manifest, rendering) {
  if (!validManifest(manifest)) return null;
  return normalizePlanetRendering(rendering) === PLANET_RENDERING_FRONT_VIEW
    ? buildFrontViewMaps(manifest)
    : buildManifestMaps(manifest);
}

const CANVAS_KEYS = ['colour', 'occlusion', 'roughness', 'reveal', 'beneath'];

/**
 * Turn built maps into something postMessage can transfer: canvases become raw
 * RGBA pixels and every large buffer is listed for transfer rather than copy.
 */
export function mapsToTransferable(built) {
  const message = { ...built };
  const transfer = [];
  CANVAS_KEYS.forEach((key) => {
    const canvas = built[key];
    if (!canvas) return;
    const image = canvas.getContext('2d').getImageData(0, 0, canvas.width, canvas.height);
    message[key] = { width: image.width, height: image.height, data: image.data };
    transfer.push(image.data.buffer);
  });
  if (built.reliefField) transfer.push(built.reliefField.buffer);
  return { message, transfer };
}

/** The inverse of mapsToTransferable, on the page. */
export function mapsFromTransferable(message) {
  const built = { ...message };
  CANVAS_KEYS.forEach((key) => {
    const pixels = message[key];
    if (!pixels) return;
    const canvas = createCanvas(pixels.width, pixels.height);
    const context = canvas.getContext('2d');
    const image = context.createImageData(pixels.width, pixels.height);
    image.data.set(pixels.data);
    context.putImageData(image, 0, 0);
    built[key] = canvas;
  });
  return built;
}

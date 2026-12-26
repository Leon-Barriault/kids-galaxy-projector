/**
 * The per-planet surface maps, built from a drawing manifest: albedo, the relief
 * height field, crease occlusion and roughness, plus the per-stroke diagnostics
 * the acceptance scripts read.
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
  discPointForTexel,
  normalizePlanetRendering,
  PLANET_RENDERING_FRONT_VIEW,
  sampleDiscOntoSphere,
  strokeWidthInDiscRadii,
} from './FrontViewProjection.js';
import { bevelProfile, buildCreaseAoCanvas, createCanvas, edgeSeedDistance } from './ReliefFields.js';
import {
  createPathClock,
  createPaintTimeline,
  paintTimeForStroke,
} from './StrokePaintTimeline.js';

const clamp = (value, min, max) => Math.min(max, Math.max(min, value));
const lerp = (a, b, t) => a + (b - a) * t;

export const TEXTURE_WIDTH = 512;
export const TEXTURE_HEIGHT = 256;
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
const MAX_INTERNAL_GAP_FRACTION = 0.22;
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
 * It also drops a texel-colour distance test in favour of the ownership map,
 * which is exact. The old pass had to ask "is this pixel close to the background
 * colour", which cannot distinguish unpainted body from a stroke the child
 * happened to paint in their background colour.
 */
export function fillInternalBandGaps(owner, colour, coverage, projections, paintAt = null) {
  const bandCentres = projections
    .filter((projection) => projection.wrapsLongitude)
    .map((projection) => projection.centerY);
  if (bandCentres.length < 2) return { texels: 0, widestRun: 0 };

  let texels = 0;
  let widestRun = 0;

  for (let u = 0; u < TEXTURE_WIDTH; u += 1) {
    let v = 0;
    while (v < TEXTURE_HEIGHT) {
      if (owner[v * TEXTURE_WIDTH + u] >= 0) {
        v += 1;
        continue;
      }
      const start = v;
      while (v < TEXTURE_HEIGHT && owner[v * TEXTURE_WIDTH + u] < 0) v += 1;
      const end = v - 1;

      // Touching either pole makes this the outside, not a gap.
      if (start === 0 || end === TEXTURE_HEIGHT - 1) continue;

      const midY = ((start + end) * 0.5) / Math.max(1, TEXTURE_HEIGHT - 1);
      const bracketed =
        bandCentres.some((centre) => centre < midY) && bandCentres.some((centre) => centre > midY);
      if (!bracketed) continue;

      // Wide enough to be the child's own background rather than a sliver the
      // projection opened up.
      if (end - start + 1 > MAX_INTERNAL_GAP_FRACTION * TEXTURE_HEIGHT) continue;

      const above = (start - 1) * TEXTURE_WIDTH + u;
      const below = (end + 1) * TEXTURE_WIDTH + u;
      if (owner[above] < 0 || owner[below] < 0) continue;

      widestRun = Math.max(widestRun, end - start + 1);
      for (let row = start; row <= end; row += 1) {
        const texel = row * TEXTURE_WIDTH + u;
        // Nearer neighbour wins, so a gap between two different colours splits
        // down the middle rather than picking one arbitrarily. Ownership and
        // colour are taken from the same source texel, which is what keeps the
        // albedo edge on the bevel wall instead of a few texels off it.
        const source = row - start + 1 <= end - row + 1 ? above : below;
        owner[texel] = owner[source];
        colour[texel * 3] = colour[source * 3];
        colour[texel * 3 + 1] = colour[source * 3 + 1];
        colour[texel * 3 + 2] = colour[source * 3 + 2];
        // Filled, not feathered: this texel is interior paint now, so it must
        // not be treated as a partly covered edge by the relief pass.
        coverage[texel] = 1;
        // Gap fill is part of the finished surface, so it appears as the
        // replay settles rather than while a neighbouring stroke is drawing.
        if (paintAt) paintAt[texel] = 1;
        texels += 1;
      }
    }
  }

  return { texels, widestRun };
}

function drawProjectedStroke(mask, projection) {
  const context = mask?.getContext('2d', { alpha: true, willReadFrequently: true });
  if (!context) return null;
  context.clearRect(0, 0, TEXTURE_WIDTH, TEXTURE_HEIGHT);
  context.strokeStyle = '#ffffff';
  context.lineCap = 'round';
  context.lineJoin = 'round';
  context.lineWidth = Math.max(2, projection.widthNormalized * TEXTURE_HEIGHT);
  for (const shift of [-TEXTURE_WIDTH, 0, TEXTURE_WIDTH]) {
    context.beginPath();
    projection.points.forEach(([x, y], index) => {
      const px = x * TEXTURE_WIDTH + shift;
      const py = y * (TEXTURE_HEIGHT - 1);
      if (index === 0) context.moveTo(px, py);
      else context.lineTo(px, py);
    });
    context.stroke();
  }
  return context.getImageData(0, 0, TEXTURE_WIDTH, TEXTURE_HEIGHT).data;
}

function paintRows(owner, colour, projection, from, to, paintAt = null, strokeCount = 1, strokeOrder = 0) {
  const start = Math.max(0, Math.floor(from));
  const end = Math.min(TEXTURE_HEIGHT - 1, Math.ceil(to));
  for (let v = start; v <= end; v += 1) {
    for (let u = 0; u < TEXTURE_WIDTH; u += 1) {
      const texel = v * TEXTURE_WIDTH + u;
      owner[texel] = projection.strokeIndex;
      colour[texel * 3] = projection.colour[0];
      colour[texel * 3 + 1] = projection.colour[1];
      colour[texel * 3 + 2] = projection.colour[2];
      if (paintAt) paintAt[texel] = paintTimeForStroke(strokeOrder, strokeCount, 1);
    }
  }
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

function closePole(owner, colour, projection, poleOwners, paintAt = null, strokeCount = 1, strokeOrder = 0) {
  if (projection.strokeIndex === poleOwners.north) {
    paintRows(
      owner,
      colour,
      projection,
      0,
      projection.bandTo * (TEXTURE_HEIGHT - 1),
      paintAt,
      strokeCount,
      strokeOrder,
    );
  }
  if (projection.strokeIndex === poleOwners.south) {
    paintRows(
      owner,
      colour,
      projection,
      projection.bandFrom * (TEXTURE_HEIGHT - 1),
      TEXTURE_HEIGHT - 1,
      paintAt,
      strokeCount,
      strokeOrder,
    );
  }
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

/**
 * Round the relief off by about one step of the body grid.
 *
 * The wall used to rise within one texel, but the body has fewer vertices than
 * the relief has texels: each vertex fell on one side of the wall or the other
 * by chance, and every brush edge came out ragged. A height that changes no
 * faster than the grid can follow gives a clean, rounded edge.
 */
export function softenRelief(height, passes = 2) {
  let from = height;
  for (let pass = 0; pass < passes; pass += 1) {
    const across = new Float32Array(from.length);
    for (let v = 0; v < TEXTURE_HEIGHT; v += 1) {
      const row = v * TEXTURE_WIDTH;
      for (let u = 0; u < TEXTURE_WIDTH; u += 1) {
        const [l2, l1] = [row + ((u + TEXTURE_WIDTH - 2) % TEXTURE_WIDTH), row + ((u + TEXTURE_WIDTH - 1) % TEXTURE_WIDTH)];
        const [r1, r2] = [row + ((u + 1) % TEXTURE_WIDTH), row + ((u + 2) % TEXTURE_WIDTH)];
        across[row + u] = (from[l2] + from[r2] + 4 * (from[l1] + from[r1]) + 6 * from[row + u]) / 16;
      }
    }
    const down = new Float32Array(from.length);
    for (let v = 0; v < TEXTURE_HEIGHT; v += 1) {
      const at = (offset) => Math.min(TEXTURE_HEIGHT - 1, Math.max(0, v + offset)) * TEXTURE_WIDTH;
      const [a, b, c, d, e] = [at(-2), at(-1), v * TEXTURE_WIDTH, at(1), at(2)];
      for (let u = 0; u < TEXTURE_WIDTH; u += 1) {
        down[c + u] = (across[a + u] + across[e + u] + 4 * (across[b + u] + across[d + u]) + 6 * across[c + u]) / 16;
      }
    }
    from = down;
  }
  return from;
}

function scalarCanvas(height, writer) {
  const canvas = createCanvas(TEXTURE_WIDTH, TEXTURE_HEIGHT);
  const context = canvas?.getContext('2d', { alpha: false });
  if (!context) return null;
  const values = context.createImageData(TEXTURE_WIDTH, TEXTURE_HEIGHT);
  for (let index = 0; index < height.length; index += 1) {
    const value = writer(height[index]);
    values.data[index * 4] = value;
    values.data[index * 4 + 1] = value;
    values.data[index * 4 + 2] = value;
    values.data[index * 4 + 3] = 255;
  }
  context.putImageData(values, 0, 0);
  return canvas;
}

export function buildManifestMaps(manifest) {
  const body = rgbOf(manifest.background_color);
  const texels = TEXTURE_WIDTH * TEXTURE_HEIGHT;
  const colour = new Uint8ClampedArray(texels * 3);
  const owner = new Int32Array(texels).fill(-1);
  for (let index = 0; index < texels; index += 1) {
    colour[index * 3] = body[0];
    colour[index * 3 + 1] = body[1];
    colour[index * 3 + 2] = body[2];
  }

  const projections = manifest.strokes
    .map((stroke, strokeIndex) => strokeProjection(stroke, strokeIndex))
    .filter(Boolean);
  const poleOwners = choosePoleOwners(projections);
  const profiles = strokeProfiles(projections, poleOwners);
  const mask = createCanvas(TEXTURE_WIDTH, TEXTURE_HEIGHT);
  if (!mask) return null;
  let renderedStrokeCount = 0;

  // How much of each texel the owning stroke actually covers. The canvas
  // rasteriser anti-aliases, so this is free - it was being thresholded away at
  // alpha 32 and discarded, which is what quantised every edge to whole texels.
  const coverage = new Float32Array(texels);
  const paintAt = createPaintTimeline(texels);
  const strokeCount = Math.max(1, projections.length);

  projections.forEach((projection, strokeOrder) => {
    const alpha = drawProjectedStroke(mask, projection);
    if (!alpha) return;
    const pathClock = createPathClock(projection.points);
    for (let index = 0; index < texels; index += 1) {
      const covered = alpha[index * 4 + 3] / 255;
      if (covered <= 0.01) continue;
      // Ownership still flips at the halfway point, so the geometric edge and
      // the colour edge agree; coverage records where inside the texel it fell.
      if (covered >= 0.5) {
        owner[index] = projection.strokeIndex;
        colour[index * 3] = projection.colour[0];
        colour[index * 3 + 1] = projection.colour[1];
        colour[index * 3 + 2] = projection.colour[2];
      } else {
        // Partly covered and not claimed: blend so the albedo edge is as smooth
        // as the geometry edge rather than a hard texel step beside it.
        const keep = 1 - covered;
        colour[index * 3] = colour[index * 3] * keep + projection.colour[0] * covered;
        colour[index * 3 + 1] = colour[index * 3 + 1] * keep + projection.colour[1] * covered;
        colour[index * 3 + 2] = colour[index * 3 + 2] * keep + projection.colour[2] * covered;
      }
      if (covered > coverage[index]) coverage[index] = covered;
      const u = (index % TEXTURE_WIDTH) / TEXTURE_WIDTH;
      const v = Math.floor(index / TEXTURE_WIDTH) / Math.max(1, TEXTURE_HEIGHT - 1);
      paintAt[index] = paintTimeForStroke(
        strokeOrder,
        strokeCount,
        pathClock(u, v),
      );
    }
    closePole(owner, colour, projection, poleOwners, paintAt, strokeCount, strokeOrder);
    renderedStrokeCount += 1;
  });

  // Before the relief pass, so a bridged gap is raised by the same code that
  // raises everything else rather than by a later correction.
  const gaps = fillInternalBandGaps(owner, colour, coverage, projections, paintAt);

  return finishManifestMaps({
    owner,
    colour,
    coverage,
    profiles,
    gaps,
    renderedStrokeCount,
    poleOwners,
    paintAt,
  });
}

/**
 * Relief, albedo, occlusion and roughness from finished ownership maps.
 *
 * Shared by both projections so the painted-toy finish cannot drift between
 * them: whichever way the drawing was laid onto the sphere, the paint is
 * raised, creased and coated by exactly the same code.
 */
function revealCanvasFromTimeline(paintAt) {
  if (!paintAt) return null;
  const canvas = createCanvas(TEXTURE_WIDTH, TEXTURE_HEIGHT);
  const context = canvas?.getContext('2d', { alpha: false });
  if (!context) return null;
  const image = context.createImageData(TEXTURE_WIDTH, TEXTURE_HEIGHT);
  for (let index = 0; index < paintAt.length; index += 1) {
    const value = Math.round(clamp(paintAt[index], 0, 1) * 255);
    image.data[index * 4] = value;
    image.data[index * 4 + 1] = value;
    image.data[index * 4 + 2] = value;
    image.data[index * 4 + 3] = 255;
  }
  context.putImageData(image, 0, 0);
  return canvas;
}

function finishManifestMaps({
  owner,
  colour,
  coverage,
  profiles,
  gaps,
  renderedStrokeCount,
  poleOwners,
  paintAt = null,
  fineColour = null,
}) {
  const texels = TEXTURE_WIDTH * TEXTURE_HEIGHT;
  const { height: sharp, distance } = roundedRelief(owner, profiles, coverage);
  const height = softenRelief(sharp);
  const colourCanvas = createCanvas(TEXTURE_WIDTH, TEXTURE_HEIGHT);
  const context = colourCanvas?.getContext('2d', { alpha: false });
  if (!context) return null;
  // Albedo is the stroke colour the tablet sent and nothing else. The edge
  // darkening that used to be multiplied in here is an aoMap now: baked into the
  // colour it dimmed the diffuse term while clearcoat and environment reflection
  // carried on over the top at full strength, so the crease washed out and the
  // flat colours went muddy at the same time.
  const image = context.createImageData(TEXTURE_WIDTH, TEXTURE_HEIGHT);
  for (let index = 0; index < texels; index += 1) {
    image.data[index * 4] = colour[index * 3];
    image.data[index * 4 + 1] = colour[index * 3 + 1];
    image.data[index * 4 + 2] = colour[index * 3 + 2];
    image.data[index * 4 + 3] = 255;
  }
  context.putImageData(image, 0, 0);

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
    colour: fineColour || colourCanvas,
    // No height canvas: the relief is in the vertices, so handing a
    // displacementMap to the material as well would raise every stroke twice.
    reliefField: height,
    occlusion: buildCreaseAoCanvas({
      owner,
      distanceIn: distance,
      width: TEXTURE_WIDTH,
      height: TEXTURE_HEIGHT,
    }),
    roughness: scalarCanvas(height, (relief) => 238 - relief * 72),
    internalGapTexels: gaps.texels,
    internalGapWidestRun: gaps.widestRun,
    strokeCount: renderedStrokeCount,
    layerLevels: diagnostics.map((profile) => profile.level),
    strokeProfiles: diagnostics,
    northPoleStroke: poleOwners.north,
    southPoleStroke: poleOwners.south,
    reveal: revealCanvasFromTimeline(paintAt),
  };
}

/**
 * Rasterise the manifest strokes in the disc the child actually saw.
 *
 * Same ownership rule as the classic pass - the owning stroke flips at half
 * coverage and partial texels blend - only in disc space and without any of
 * the ribbon, pole or gap interpretation, because in this projection nothing
 * needs interpreting: a mark stays where it was drawn.
 */
function rasteriseDisc(manifest, projections) {
  const size = DISC_RASTER_SIZE;
  const texels = size * size;
  const body = rgbOf(manifest.background_color);
  const owner = new Int32Array(texels).fill(-1);
  const colour = new Uint8ClampedArray(texels * 3);
  const coverage = new Float32Array(texels);
  const paintAt = createPaintTimeline(texels);
  for (let index = 0; index < texels; index += 1) {
    colour[index * 3] = body[0];
    colour[index * 3 + 1] = body[1];
    colour[index * 3 + 2] = body[2];
  }

  const mask = createCanvas(size, size);
  const context = mask?.getContext('2d', { alpha: true, willReadFrequently: true });
  if (!context) return null;
  const geometry = discGeometryOf(manifest.canvas);
  const half = size / 2;
  const toPixel = (point) => {
    const [dx, dy] = canvasPointToDisc(point, geometry);
    return [half + dx * half, half + dy * half];
  };

  let strokeCount = 0;
  const strokeTotal = Math.max(1, projections.length);
  projections.forEach((projection, strokeOrder) => {
    const points = normalizedPoints(manifest.strokes[projection.strokeIndex]).map(toPixel);
    if (points.length < 2) return;
    const lineWidth = Math.max(2, strokeWidthInDiscRadii(projection.widthNormalized) * half);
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
        if (covered >= 0.5) {
          owner[index] = projection.strokeIndex;
          colour[index * 3] = projection.colour[0];
          colour[index * 3 + 1] = projection.colour[1];
          colour[index * 3 + 2] = projection.colour[2];
        } else {
          const keep = 1 - covered;
          colour[index * 3] = colour[index * 3] * keep + projection.colour[0] * covered;
          colour[index * 3 + 1] = colour[index * 3 + 1] * keep + projection.colour[1] * covered;
          colour[index * 3 + 2] = colour[index * 3 + 2] * keep + projection.colour[2] * covered;
        }
        if (covered > coverage[index]) coverage[index] = covered;
        paintAt[index] = paintTimeForStroke(
          strokeOrder,
          strokeTotal,
          pathClock(column, row),
        );
      }
    }
    strokeCount += 1;
  });

  return { size, owner, colour, coverage, strokeCount, paintAt };
}

const FINE_DISC = 1024;
const FINE_WIDTH = 2048;
const FINE_HEIGHT = 1024;

/**
 * The drawing itself, painted by the browser's own line renderer and wrapped
 * onto the planet with blended samples: smooth lines even in a close-up.
 */
function fineFrontColour(manifest, projections) {
  const disc = createCanvas(FINE_DISC, FINE_DISC);
  const context = disc?.getContext('2d', { alpha: false, willReadFrequently: true });
  if (!context) return null;
  const geometry = discGeometryOf(manifest.canvas);
  const half = FINE_DISC / 2;
  const [r, g, b] = rgbOf(manifest.background_color);
  context.fillStyle = `rgb(${r},${g},${b})`;
  context.fillRect(0, 0, FINE_DISC, FINE_DISC);
  context.lineCap = 'round';
  context.lineJoin = 'round';
  projections.forEach((projection) => {
    const points = normalizedPoints(manifest.strokes[projection.strokeIndex])
      .map((point) => canvasPointToDisc(point, geometry))
      .map(([dx, dy]) => [half + dx * half, half + dy * half]);
    if (points.length < 2) return;
    context.strokeStyle = `rgb(${projection.colour.join(',')})`;
    context.lineWidth = Math.max(2, strokeWidthInDiscRadii(projection.widthNormalized) * half);
    context.beginPath();
    points.forEach(([x, y], index) => (index ? context.lineTo(x, y) : context.moveTo(x, y)));
    context.stroke();
  });
  const source = context.getImageData(0, 0, FINE_DISC, FINE_DISC).data;
  const canvas = createCanvas(FINE_WIDTH, FINE_HEIGHT);
  const target = canvas.getContext('2d', { alpha: false });
  const image = target.createImageData(FINE_WIDTH, FINE_HEIGHT);
  for (let v = 0; v < FINE_HEIGHT; v += 1) {
    for (let u = 0; u < FINE_WIDTH; u += 1) {
      const [dx, dy] = discPointForTexel((u + 0.5) / FINE_WIDTH, (v + 0.5) / FINE_HEIGHT);
      const x = Math.min(FINE_DISC - 1.001, Math.max(0, half + dx * half - 0.5));
      const y = Math.min(FINE_DISC - 1.001, Math.max(0, half + dy * half - 0.5));
      const [x0, y0] = [Math.floor(x), Math.floor(y)];
      const [fx, fy] = [x - x0, y - y0];
      const at = (y0 * FINE_DISC + x0) * 4;
      const to = (v * FINE_WIDTH + u) * 4;
      for (let channel = 0; channel < 3; channel += 1) {
        const top = source[at + channel] * (1 - fx) + source[at + 4 + channel] * fx;
        const bottom = source[at + FINE_DISC * 4 + channel] * (1 - fx) + source[at + FINE_DISC * 4 + 4 + channel] * fx;
        image.data[to + channel] = top * (1 - fy) + bottom * fy;
      }
      image.data[to + 3] = 255;
    }
  }
  target.putImageData(image, 0, 0);
  return canvas;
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
  const disc = rasteriseDisc(manifest, projections);
  if (!disc) return null;
  const { owner, colour, coverage, paintAt } = sampleDiscOntoSphere(disc, {
    width: TEXTURE_WIDTH,
    height: TEXTURE_HEIGHT,
  });
  const poleOwners = { north: -1, south: -1 };
  return finishManifestMaps({
    owner,
    colour,
    coverage,
    profiles: strokeProfiles(projections, poleOwners),
    gaps: { texels: 0, widestRun: 0 },
    renderedStrokeCount: disc.strokeCount,
    poleOwners,
    paintAt,
    fineColour: fineFrontColour(manifest, projections),
  });
}


/** Maps for whichever rendering the operator chose on the manager tablet. */
export function buildSurfaceMaps(manifest, rendering) {
  if (!validManifest(manifest)) return null;
  return normalizePlanetRendering(rendering) === PLANET_RENDERING_FRONT_VIEW
    ? buildFrontViewMaps(manifest)
    : buildManifestMaps(manifest);
}

const CANVAS_KEYS = ['colour', 'occlusion', 'roughness', 'reveal'];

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

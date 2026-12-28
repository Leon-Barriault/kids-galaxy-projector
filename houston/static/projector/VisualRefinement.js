import * as THREE from 'three';

const FRONT_TARGET_WIDTH = 1.78;
const FRONT_TARGET_HEIGHT = 1.72;
const BACK_TARGET_WIDTH = 1.72;
const BACK_TARGET_HEIGHT = 1.66;
const MAX_GLOBAL_AXIS_SCALE = 1.48;
const MAX_LOCAL_WEIGHT_SCALE = 2.05;
const SPHERE_DISC_LIMIT = 0.97;
const MIN_STROKE_SPAN = 0.15;

function patchMeshes(group, back) {
  return (group?.children || []).filter((child) =>
    child.isMesh &&
    child.geometry?.userData?.kidsGalaxySculptedKidPatch &&
    Boolean(child.userData?.kidsGalaxyBackDesignEcho) === back,
  );
}

function meshBounds(mesh) {
  const position = mesh.geometry?.getAttribute?.('position');
  if (!position?.count) return null;
  const vertex = new THREE.Vector3();
  const bounds = {
    minX: Number.POSITIVE_INFINITY,
    maxX: Number.NEGATIVE_INFINITY,
    minY: Number.POSITIVE_INFINITY,
    maxY: Number.NEGATIVE_INFINITY,
  };
  for (let index = 0; index < position.count; index += 1) {
    vertex.fromBufferAttribute(position, index).normalize();
    bounds.minX = Math.min(bounds.minX, vertex.x);
    bounds.maxX = Math.max(bounds.maxX, vertex.x);
    bounds.minY = Math.min(bounds.minY, vertex.y);
    bounds.maxY = Math.max(bounds.maxY, vertex.y);
  }
  return Number.isFinite(bounds.minX) ? bounds : null;
}

function combinedBounds(meshes) {
  const bounds = {
    minX: Number.POSITIVE_INFINITY,
    maxX: Number.NEGATIVE_INFINITY,
    minY: Number.POSITIVE_INFINITY,
    maxY: Number.NEGATIVE_INFINITY,
  };
  meshes.forEach((mesh) => {
    const local = meshBounds(mesh);
    if (!local) return;
    bounds.minX = Math.min(bounds.minX, local.minX);
    bounds.maxX = Math.max(bounds.maxX, local.maxX);
    bounds.minY = Math.min(bounds.minY, local.minY);
    bounds.maxY = Math.max(bounds.maxY, local.maxY);
  });
  return Number.isFinite(bounds.minX) ? bounds : null;
}

function span(bounds, axis) {
  return bounds ? bounds[`max${axis}`] - bounds[`min${axis}`] : 0;
}

function reshapeGeometry(geometry, transform) {
  const position = geometry?.getAttribute?.('position');
  if (!position?.count) return;
  const vertex = new THREE.Vector3();

  for (let index = 0; index < position.count; index += 1) {
    vertex.fromBufferAttribute(position, index);
    const radius = vertex.length();
    if (radius <= 0.000001) continue;
    const direction = vertex.clone().multiplyScalar(1 / radius);
    const sign = direction.z < 0 ? -1 : 1;
    let x = transform.centerX + (direction.x - transform.centerX) * transform.scaleX;
    let y = transform.centerY + (direction.y - transform.centerY) * transform.scaleY;
    const radial = Math.hypot(x, y);
    if (radial > SPHERE_DISC_LIMIT) {
      const clamp = SPHERE_DISC_LIMIT / radial;
      x *= clamp;
      y *= clamp;
    }
    const z = sign * Math.sqrt(Math.max(0.025, 1 - x * x - y * y));
    position.setXYZ(index, x * radius, y * radius, z * radius);
  }

  position.needsUpdate = true;
  geometry.computeVertexNormals();
  geometry.computeBoundingBox();
  geometry.computeBoundingSphere();
}

function strengthenThinPatch(mesh) {
  const bounds = meshBounds(mesh);
  if (!bounds) return false;
  const width = span(bounds, 'X');
  const height = span(bounds, 'Y');
  const aspect = width / Math.max(height, 0.001);
  let scaleX = 1;
  let scaleY = 1;

  if (aspect >= 2.0 && height < MIN_STROKE_SPAN) {
    scaleY = THREE.MathUtils.clamp(MIN_STROKE_SPAN / Math.max(height, 0.02), 1, MAX_LOCAL_WEIGHT_SCALE);
  } else if (aspect <= 0.5 && width < MIN_STROKE_SPAN) {
    scaleX = THREE.MathUtils.clamp(MIN_STROKE_SPAN / Math.max(width, 0.02), 1, MAX_LOCAL_WEIGHT_SCALE);
  } else {
    if (width < MIN_STROKE_SPAN * 0.72) {
      scaleX = THREE.MathUtils.clamp((MIN_STROKE_SPAN * 0.72) / Math.max(width, 0.02), 1, 1.8);
    }
    if (height < MIN_STROKE_SPAN * 0.72) {
      scaleY = THREE.MathUtils.clamp((MIN_STROKE_SPAN * 0.72) / Math.max(height, 0.02), 1, 1.8);
    }
  }

  if (scaleX <= 1.01 && scaleY <= 1.01) return false;
  reshapeGeometry(mesh.geometry, {
    centerX: (bounds.minX + bounds.maxX) * 0.5,
    centerY: (bounds.minY + bounds.maxY) * 0.5,
    scaleX,
    scaleY,
  });
  mesh.geometry.userData.kidsGalaxyVisualWeightBoost = true;
  mesh.geometry.userData.kidsGalaxyVisualWeightScaleX = scaleX;
  mesh.geometry.userData.kidsGalaxyVisualWeightScaleY = scaleY;
  return true;
}

function stretchHemisphere(meshes, targetWidth, targetHeight) {
  const bounds = combinedBounds(meshes);
  if (!bounds) return null;
  const width = Math.max(0.08, span(bounds, 'X'));
  const height = Math.max(0.08, span(bounds, 'Y'));
  const scaleX = THREE.MathUtils.clamp(targetWidth / width, 1, MAX_GLOBAL_AXIS_SCALE);
  const scaleY = THREE.MathUtils.clamp(targetHeight / height, 1, MAX_GLOBAL_AXIS_SCALE);
  const transform = {
    centerX: (bounds.minX + bounds.maxX) * 0.5,
    centerY: (bounds.minY + bounds.maxY) * 0.5,
    scaleX,
    scaleY,
  };
  meshes.forEach((mesh) => reshapeGeometry(mesh.geometry, transform));
  return combinedBounds(meshes);
}

/**
 * @param {import('./PlanetEntity.js').PlanetEntity} entity
 * @returns {boolean}
 */
export function amplifyKidArtwork(entity) {
  const group = entity.sculptedArtworkGroup;
  if (!group?.userData?.kidsGalaxySculptedArtworkGroup) return false;
  const front = patchMeshes(group, false);
  const back = patchMeshes(group, true);
  if (!front.length) return false;

  let weighted = 0;
  [...front, ...back].forEach((mesh) => {
    if (strengthenThinPatch(mesh)) weighted += 1;
  });

  const frontBounds = stretchHemisphere(front, FRONT_TARGET_WIDTH, FRONT_TARGET_HEIGHT);
  const backBounds = back.length
    ? stretchHemisphere(back, BACK_TARGET_WIDTH, BACK_TARGET_HEIGHT)
    : null;

  const data = entity.mesh.material.userData;
  data.kidsGalaxyAggressiveArtworkCoverage = true;
  data.kidsGalaxyArtworkVisualWeightBoosts = weighted;
  data.kidsGalaxyAmplifiedFrontWidth = span(frontBounds, 'X');
  data.kidsGalaxyAmplifiedFrontHeight = span(frontBounds, 'Y');
  data.kidsGalaxyAmplifiedBackWidth = span(backBounds, 'X');
  data.kidsGalaxyAmplifiedBackHeight = span(backBounds, 'Y');
  group.userData.kidsGalaxyAggressiveArtworkCoverage = true;
  group.userData.kidsGalaxyArtworkVisualWeightBoosts = weighted;
  return true;
}

/**
 * @param {any[]} definitions
 * @returns {any[]}
 */
export function boostCraterDefinitions(definitions) {
  return definitions.map((definition) => ({
    ...definition,
    depth: definition.depth * 1.36,
    rimHeight: definition.rimHeight ? definition.rimHeight * 1.28 : definition.rimHeight,
    rimRadius: definition.rimRadius ? definition.rimRadius * 1.08 : definition.rimRadius,
  }));
}

/**
 * @param {import('./PlanetEntity.js').PlanetEntity} entity
 */
export function tuneCraterMaterials(entity) {
  if (entity.style !== 'cratered') return;
  entity.mesh.children.forEach((child) => {
    if (!child.userData?.kidsGalaxyCrater) return;
    child.children.forEach((part) => {
      if (!part.material?.color) return;
      if (part.geometry?.userData?.kidsGalaxyCraterBowl) {
        part.material.color.offsetHSL(0, -0.015, -0.085);
        part.material.roughness = 0.8;
        part.material.clearcoat = 0.025;
      } else if (part.geometry?.userData?.kidsGalaxyCraterRim) {
        part.material.color.offsetHSL(0, -0.01, 0.035);
        part.material.roughness = 0.54;
      }
      part.material.needsUpdate = true;
    });
  });
}


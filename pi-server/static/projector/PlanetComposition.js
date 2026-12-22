/**
 * Planet render composition.
 *
 * Former PlanetEntity prototype wrappers now run as explicit helpers in the
 * same order the nested installers used at runtime. PlanetEntity methods call
 * into this module; nothing mutates PlanetEntity.prototype.
 */

import { createFriendlyAstronaut } from './AstronautCompanionOptions.js';
import {
  deepCraterDetails,
  deepCraterShape,
  enableBodyShadows,
  enableRingShadows,
  highFidelityCraterDefinitions,
  highFidelityPlanetGeometry,
  syncThemeVisuals,
  trackMountainRanges,
} from './HighFidelityPlanetFeatures.js';
import { buildManifestSurface } from './ManifestStrokeSurface.js';
import { tuneSaturnRing } from './ReferenceFinish.js';
import { applyHandmadeSoftness, syncEasterBunnies } from './ReferencePlanetUpgrade.js';
import { disableSaturnSpeckleShadows } from './ReferenceSurfaceTuning.js';
import { preserveRingColour } from './RingColorFidelity.js';
import { addSaturnPlanetRing, rotateSaturnPlanetRings } from './SaturnPlanetRings.js';
import {
  amplifyKidArtwork,
  boostCraterDefinitions,
  tuneCraterMaterials,
} from './VisualRefinement.js';

/**
 * @param {import('./PlanetEntity.js').PlanetEntity} entity
 * @param {number} [radius]
 */
export function composePlanetGeometry(entity, radius = 1.05) {
  return applyHandmadeSoftness(entity, highFidelityPlanetGeometry(entity, radius));
}

/**
 * @param {import('./PlanetEntity.js').PlanetEntity} entity
 */
export function composeCraterDefinitions(entity) {
  return boostCraterDefinitions(highFidelityCraterDefinitions(entity));
}

/**
 * @param {import('./PlanetEntity.js').PlanetEntity} entity
 * @param {any} geometry
 */
export function composeCraterShape(entity, geometry) {
  deepCraterShape(entity, geometry);
}

/**
 * @param {import('./PlanetEntity.js').PlanetEntity} entity
 */
export function composeCraterDetails(entity) {
  deepCraterDetails(entity);
  tuneCraterMaterials(entity);
}

/**
 * @param {import('./PlanetEntity.js').PlanetEntity} entity
 * @param {() => void} addBaseMountainRanges
 */
export function composeMountainRanges(entity, addBaseMountainRanges) {
  trackMountainRanges(entity, addBaseMountainRanges);
}

/**
 * @param {import('./PlanetEntity.js').PlanetEntity} entity
 */
export function composePlanetRing(entity) {
  addSaturnPlanetRing(entity);
  enableRingShadows(entity);
  disableSaturnSpeckleShadows(entity);
  tuneSaturnRing(entity);
  preserveRingColour(entity);
}

/**
 * @param {import('./PlanetEntity.js').PlanetEntity} entity
 */
export function composeAstronaut(entity) {
  return createFriendlyAstronaut(entity);
}

/**
 * Runtime order matches the former wrapper stack:
 * sculpted base → body shadows → artwork amplify → manifest surface.
 *
 * @param {import('./PlanetEntity.js').PlanetEntity} entity
 * @param {any} texture
 * @param {(texture: any) => void} applyBaseTexture
 */
export function composeApplyTexture(entity, texture, applyBaseTexture) {
  applyBaseTexture(texture);
  enableBodyShadows(entity);
  amplifyKidArtwork(entity);
  // PlanetLoader waits on this before capturing the planet's print snapshot.
  entity.surfaceReady = buildManifestSurface(entity);
}

/**
 * Runtime order matches the former wrapper stack:
 * holiday visuals → base orbit/companions → Saturn ring spin → Easter bunnies.
 *
 * @param {import('./PlanetEntity.js').PlanetEntity} entity
 * @param {number} t
 * @param {{ planet_speed?: number, theme?: string, ambient_effects?: boolean } | undefined} behavior
 * @param {(t: number, behavior?: object) => void} updateBase
 */
export function composePlanetUpdate(entity, t, behavior, updateBase) {
  syncThemeVisuals(entity, behavior?.theme);
  updateBase(t, behavior);
  rotateSaturnPlanetRings(entity, behavior);
  syncEasterBunnies(entity, behavior?.theme);
}

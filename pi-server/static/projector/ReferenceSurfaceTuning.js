/**
 * Saturn ring tuning: the speckle particles should not cast or receive shadows.
 *
 * This stage also used to re-tune the kid-artwork relief, but the manifest
 * surface replaces that material wholesale, so only the ring half remains.
 *
 * @param {import('./PlanetEntity.js').PlanetEntity} entity
 */
export function disableSaturnSpeckleShadows(entity) {
  const ring = entity.decorations?.[entity.decorations.length - 1];
  if (!ring?.userData?.kidsGalaxySaturnParticleRing) return;
  ring.traverse((child) => {
    if (!child.isMesh && !child.isPoints) return;
    child.castShadow = false;
    child.receiveShadow = false;
  });
  ring.userData.kidsGalaxyParticleShadowsDisabled = true;
}

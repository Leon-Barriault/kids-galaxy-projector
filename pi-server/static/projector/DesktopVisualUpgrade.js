import * as THREE from 'three';

// Low enough that a planet has a day side and a night side.
const MIN_AMBIENT_INTENSITY = 0.16;
const MIN_FILL_INTENSITY = 0.14;
const STUDIO_GROUND_COLOR = 0x52617f;
const STUDIO_AMBIENT_TARGET = new THREE.Color(0xd7e0f4);
const STUDIO_SKY_TARGET = new THREE.Color(0xe2eaff);

/**
 * Pull the light without a direction towards a neutral studio, and never let it
 * go below a floor. The tint of the season stays, and saturated colours survive
 * on the night side. Used for the wall and, with higher floors, for the card.
 */
export function studioTint({ ambient, fill, ambientFloor, fillFloor }) {
  ambient.intensity = Math.max(ambientFloor, ambient.intensity);
  ambient.color.lerp(STUDIO_AMBIENT_TARGET, 0.34);
  fill.intensity = Math.max(fillFloor, fill.intensity);
  fill.color.lerp(STUDIO_SKY_TARGET, 0.32);
  // An almost black ground made every downward-facing bevel of a curved, moulded
  // piece read like an ink outline. A cool mid-value fill keeps the depth without
  // destroying the hue.
  fill.groundColor.setHex(STUDIO_GROUND_COLOR);
}

function preserveStudioFill({ ambientLight, fillLight }) {
  studioTint({
    ambient: ambientLight,
    fill: fillLight,
    ambientFloor: MIN_AMBIENT_INTENSITY,
    fillFloor: MIN_FILL_INTENSITY,
  });
}

/** Apply the high-quality rendering profile now that the projector runs from a laptop. */
export function applyDesktopVisualUpgrade(galaxyScene) {
  const { renderer, scene, sunLight } = galaxyScene;

  renderer.shadowMap.enabled = true;
  // PCFShadowMap, not PCFSoftShadowMap: the soft variant is deprecated as of
  // three r185, which warns and then silently uses this one anyway. Asking for
  // it directly changes nothing on screen and removes a warning that made a real
  // error harder to spot in the console.
  renderer.shadowMap.type = THREE.PCFShadowMap;
  renderer.userData ??= {};
  renderer.userData.kidsGalaxyQualityProfile = 'laptop-high';
  renderer.userData.kidsGalaxyRealtimeShadows = true;
  renderer.userData.kidsGalaxyStudioFill = true;
  renderer.userData.kidsGalaxyStudioAmbientFloor = MIN_AMBIENT_INTENSITY;
  renderer.userData.kidsGalaxyStudioHemisphereFloor = MIN_FILL_INTENSITY;
  renderer.userData.kidsGalaxyStudioGroundColor = STUDIO_GROUND_COLOR;

  sunLight.castShadow = true;
  // 1024 per cube face, not 2048. The sun is a point light, so this is six
  // shadow maps; at 2048 they were most of the frame on an Iris Xe (33.7 ms
  // with 12 planets). With 1024 and only ringed bodies casting, 17 ms - near the
  // 16.6 ms of no shadows at all - and ring and companion shadows still land.
  sunLight.shadow.mapSize.set(1024, 1024);
  sunLight.shadow.camera.near = 0.5;
  sunLight.shadow.camera.far = 90;
  sunLight.shadow.bias = -0.00035;
  sunLight.shadow.normalBias = 0.035;

  if (galaxyScene.sky) {
    galaxyScene.sky.rebuild('default', 7200);
    galaxyScene.stars = galaxyScene.sky.stars;
  } else if (galaxyScene.stars) {
    scene.remove(galaxyScene.stars);
    galaxyScene.stars.geometry?.dispose();
    galaxyScene.stars.material?.dispose();
    galaxyScene.stars = galaxyScene.createStarField(7200);
    scene.add(galaxyScene.stars);
  }

  const originalSeasonalParticles = galaxyScene.createSeasonalParticles.bind(galaxyScene);
  galaxyScene.createSeasonalParticles = (palette, count = 1200) =>
    originalSeasonalParticles(palette, count);

  // Theme changes used to restore the much dimmer Raspberry-Pi-era light
  // levels. Preserve the molded-toy studio floor on every live behavior update.
  const originalApplyBehavior = galaxyScene.applyBehavior.bind(galaxyScene);
  galaxyScene.applyBehavior = (behavior) => {
    originalApplyBehavior(behavior);
    preserveStudioFill(galaxyScene);
  };
  preserveStudioFill(galaxyScene);

  // The small rock takes shadows and casts none: that close to the sun, a pebble
  // would throw a shadow as large as a planet.
  galaxyScene.companions.forEach(({ mesh }) => {
    mesh.receiveShadow = true;
  });
}

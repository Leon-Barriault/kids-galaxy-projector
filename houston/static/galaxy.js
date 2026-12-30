/**
 * Kids Galaxy Projector composition root.
 *
 * Three.js scene construction, camera control, planet lifecycle, loading,
 * animation, and celebration UI live in focused modules under /projector.
 * This file only wires those pieces together and owns the render loop.
 */

import * as THREE from 'three';

import { ASTRONAUT_VARIANTS } from './projector/AstronautCompanionOptions.js';
import { CameraController } from './projector/CameraController.js';
import { CelebrationEffect } from './projector/CelebrationEffect.js';
import { applyDesktopVisualUpgrade } from './projector/DesktopVisualUpgrade.js';
import { GalaxyEnvironment } from './projector/GalaxyEnvironment.js';
import { GalaxyScene } from './projector/GalaxyScene.js';
import { HolidayName } from './projector/HolidayName.js';
import { prefersReducedMotion } from './projector/MotionPolicy.js';
import { PictureRate } from './projector/PictureRate.js';
import { PlanetAnimator } from './projector/PlanetAnimator.js';
import { PlanetLoader } from './projector/PlanetLoader.js';
import { installPlanetRenderPipeline } from './projector/PlanetRenderPipeline.js';
import { PlanetVisits } from './projector/PlanetVisits.js';
import { installPolarMagnetSweep3D } from './projector/PolarMagnetSweep3D.js';
import { ProjectorBehaviorController } from './projector/ProjectorBehaviorController.js';
import {
  pageBuildOf,
  ProjectorBuildWatcher,
  sessionStorageOrNull,
} from './projector/ProjectorBuildWatcher.js';
import {
  ProjectorLifecycle,
  restoreSceneGpuResources,
} from './projector/ProjectorLifecycle.js';
import { ProjectorSnapshotPublisher } from './projector/ProjectorSnapshotPublisher.js';
import { ScreenWakeLock } from './projector/ScreenWakeLock.js';
import { ShuttlePointer } from './projector/ShuttlePointer.js';
import { installThemedGalaxyEnvironment } from './projector/ThemedGalaxyEnvironment.js';
import { WallWords } from './projector/WallWords.js';

const GALLERY_SIZE = 12;

/** Planet helpers are composed on PlanetEntity; the name remains the contract. */
function declareComposedPlanetStage() {}

// Every planet is rendered from its drawing manifest by ManifestStrokeSurface,
// which replaces the body material and geometry wholesale, so older surface
// stages that ran before it did work nobody saw. Five were removed earlier; the
// nine kid-artwork, sculpted, stroke-projection and soft-toy stages followed
// once measurement showed the finished surface byte-for-byte identical without
// them and planet build time about 45% lower. Every stage below still changes
// something on screen - rings, craters, mountains, companions, themes - and the
// two reference stages now only finish the Saturn ring.
const PLANET_RENDER_STAGES = Object.freeze([
  { name: 'saturn-planet-rings', install: declareComposedPlanetStage },
  { name: 'high-fidelity-planet-features', install: declareComposedPlanetStage },
  { name: 'reference-surface-tuning', install: declareComposedPlanetStage },
  { name: 'reference-finish', install: declareComposedPlanetStage },
  { name: 'ring-color-fidelity', install: declareComposedPlanetStage },
  { name: 'reference-planet-upgrade', install: declareComposedPlanetStage },
  { name: 'themed-galaxy-environment', install: installThemedGalaxyEnvironment },
  { name: 'visual-refinement', install: declareComposedPlanetStage },
]);

const installedPlanetRenderStages = installPlanetRenderPipeline(PLANET_RENDER_STAGES);
// The polar twist, applied after the manifest renderer has produced the final
// embossed sphere: every latitude ring is rotated around the real north/south
// axis, by an amount that grows from pole to pole. Colour, relief and the raised
// bevel geometry are all carried round together, because this deforms the
// finished mesh rather than the flat texture.
//
// It sits outside PLANET_RENDER_STAGES because it is not a surface stage - it
// does not decide what the planet looks like, it deforms whatever the surface
// stages produced, and it must run last - as a surface-ready hook, since the
// surface now arrives asynchronously. Keeping it out also leaves the pipeline
// diagnostics the acceptance scripts read unchanged.
installPolarMagnetSweep3D();

const container = document.getElementById('canvas-container');
const celebration = new CelebrationEffect({
  captionEl: document.getElementById('ui'),
  kickerEl: document.getElementById('kicker'),
  planetNameEl: document.getElementById('planet-name'),
  statusEl: document.getElementById('status'),
  celebrationEl: document.getElementById('celebration'),
  sparklesEl: document.getElementById('sparkles'),
  badgeLabelEl: document.getElementById('badge-label'),
});

// The wall hides the system cursor; a shuttle follows the mouse instead.
const shuttlePointer = new ShuttlePointer({ element: document.getElementById('shuttle-pointer') });
shuttlePointer.start();

const animator = new PlanetAnimator();
const galaxyScene = new GalaxyScene(container, animator);
applyDesktopVisualUpgrade(galaxyScene);
const environment = new GalaxyEnvironment(galaxyScene.scene);
const cameraController = new CameraController(galaxyScene.renderer);
galaxyScene.gallery = cameraController.camera;
const holidayName = document.getElementById('holiday-name');
const wallWords = new WallWords({ large: document.getElementById('wall-words'), small: holidayName });
const behaviorController = new ProjectorBehaviorController({
  scene: galaxyScene,
  celebration,
  environment,
  cameraController,
  holidayName: new HolidayName({
    button: holidayName,
    onPress: () => {
      visits.stayWide();
      galaxyScene.holidayScene.greet();
    },
  }),
  wallWords,
});
const snapshotPublisher = new ProjectorSnapshotPublisher({ galaxyScene });
// Reloads the wall once when the server starts serving a newer projector, so an
// update reaches the screen without anyone touching the kiosk.
const buildWatcher = new ProjectorBuildWatcher({
  pageBuild: pageBuildOf(document),
  reload: () => window.location.reload(),
  storage: sessionStorageOrNull(),
});
const planetLoader = new PlanetLoader({
  scene: galaxyScene,
  animator,
  celebration,
  gallerySize: GALLERY_SIZE,
  behaviorController,
  snapshotPublisher,
  buildWatcher,
});
// The manager tablet chooses how drawings are wrapped onto planets (classic or
// front-view). A change rebuilds the wall's planets from their stored drawings.
behaviorController.onPlanetRenderingChange((rendering) =>
  planetLoader.setPlanetRendering(rendering),
);

// The camera welcomes a new planet and then visits every planet in turn.
const visits = new PlanetVisits({
  view: cameraController,
  planets: planetLoader.kidPlanets,
  celebration,
  behavior: () => behaviorController.current,
  reducedMotion: () => prefersReducedMotion(),
});
planetLoader.welcomeWith((entity) => visits.welcome(entity));

const timer = new THREE.Timer();
// A computer that cannot keep up gets a slightly softer wall, never a jerky one.
const pictureRate = new PictureRate({
  setSharpness: (sharpness) => cameraController.setSharpness(sharpness),
});

function animate(timestamp) {
  pictureRate.tick(timestamp);
  const t = timer.getElapsed();
  galaxyScene.update(t);
  wallWords.follow(galaxyScene.holidayScene.lift);
  environment.update(t);
  planetLoader.update(t);
  cameraController.update();
  galaxyScene.render(visits.update(timer.getDelta()));
}

const lifecycle = new ProjectorLifecycle({
  canvas: galaxyScene.renderer.domElement,
  timer,
  onContextLost: () => celebration.showRecovering(),
  onContextRestored: () => {
    restoreSceneGpuResources(galaxyScene.scene);
    galaxyScene.repaint();
    celebration.restoreStatus();
  },
});

/** Stable diagnostics contract used by projector QA and kiosk operators. */
window.kidsGalaxy = {
  scene: galaxyScene.scene,
  renderer: galaxyScene.renderer,
  kidPlanets: planetLoader.kidPlanets,
  GALLERY_SIZE,
  renderPipeline: installedPlanetRenderStages,
  astronautVariants: ASTRONAUT_VARIANTS,
  engine: {
    galaxyScene,
    environment,
    planetLoader,
    animator,
    cameraController,
    celebration,
    behaviorController,
    snapshotPublisher,
    buildWatcher,
    shuttlePointer,
    lifecycle,
    pictureRate,
    visits,
  },
};

new ScreenWakeLock().start();
lifecycle.start(animate);
planetLoader.bootstrap();

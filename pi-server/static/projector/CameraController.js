import * as THREE from 'three';
import { OrbitControls } from 'three/addons/controls/OrbitControls.js';

import { GALLERY_EYE, GALLERY_TARGET, galleryFov } from './GalleryView.js';
import { wallPrefersCalmMotion } from './MotionPolicy.js';
import { applyDesktopRenderBudget } from './ProjectorQuality.js';

/** A click, or a finger that trembles, does not move the view. */
const MOVED_FROM_PIXELS = 8;

/** Owns projector camera, user controls, and viewport resize handling. */
export class CameraController {
  constructor(renderer) {
    this.renderer = renderer;
    const aspect = window.innerWidth / window.innerHeight;
    this.camera = new THREE.PerspectiveCamera(galleryFov(aspect), aspect, 0.1, 1000);
    this.camera.position.set(...GALLERY_EYE);
    this.camera.lookAt(...GALLERY_TARGET);

    this.controls = new OrbitControls(this.camera, renderer.domElement);
    this.controls.enableDamping = true;
    this.controls.dampingFactor = 0.05;
    this.controls.enablePan = false;
    this.controls.minDistance = 4;
    this.controls.maxDistance = 60;
    this.defaultAutoRotateSpeed = 0.2;
    this.controls.target.set(...GALLERY_TARGET);
    this.controls.autoRotate = true;
    this.controls.autoRotateSpeed = 0.2;

    this.onResize = this.onResize.bind(this);
    window.addEventListener('resize', this.onResize);
  }

  applyMotion(behavior, reducedMotion = false) {
    const calm = wallPrefersCalmMotion(behavior, reducedMotion);
    this.controls.autoRotate = !reducedMotion;
    this.controls.autoRotateSpeed = calm ? 0.05 : this.defaultAutoRotateSpeed;
  }

  update() {
    this.controls.update();
  }

  /**
   * Somebody turns the view or zooms. A mere click is not that: people click on the
   * wall to bring its window to the front.
   *
   * @param {() => void} listener called again and again while the view is moved
   */
  onMovedByHand(listener) {
    const wall = this.renderer.domElement;
    let pressed = null;
    const release = () => { pressed = null; };
    wall.addEventListener('pointerdown', ({ clientX: x, clientY: y }) => { pressed = { x, y }; });
    wall.addEventListener('pointermove', ({ clientX: x, clientY: y }) => {
      if (pressed && Math.hypot(x - pressed.x, y - pressed.y) >= MOVED_FROM_PIXELS) listener();
    });
    wall.addEventListener('pointerup', release);
    wall.addEventListener('pointercancel', release);
    wall.addEventListener('wheel', listener, { passive: true });
  }

  /** Draw a share of the full width and height; the picture still fills the wall. */
  setSharpness(sharpness) {
    this.renderer.userData.kidsGalaxySharpness = sharpness;
    this.onResize();
  }

  onResize() {
    this.camera.aspect = window.innerWidth / window.innerHeight;
    this.camera.fov = galleryFov(this.camera.aspect);
    this.camera.updateProjectionMatrix();
    applyDesktopRenderBudget(
      this.renderer,
      window.innerWidth,
      window.innerHeight,
      window.devicePixelRatio,
    );
  }

  dispose() {
    window.removeEventListener('resize', this.onResize);
    this.controls.dispose();
  }
}

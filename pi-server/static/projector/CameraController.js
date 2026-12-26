import * as THREE from 'three';
import { OrbitControls } from 'three/addons/controls/OrbitControls.js';

import { GALLERY_EYE, GALLERY_TARGET, galleryFov } from './GalleryView.js';
import { wallPrefersCalmMotion } from './MotionPolicy.js';
import { applyDesktopRenderBudget } from './ProjectorQuality.js';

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

import * as THREE from 'three';
import { OrbitControls } from 'three/addons/controls/OrbitControls.js';

import { wallPrefersCalmMotion } from './MotionPolicy.js';
import { applyDesktopRenderBudget } from './ProjectorQuality.js';

/** Owns projector camera, user controls, and viewport resize handling. */
export class CameraController {
  constructor(renderer) {
    this.renderer = renderer;
    this.camera = new THREE.PerspectiveCamera(
      34,
      window.innerWidth / window.innerHeight,
      0.1,
      1000,
    );
    this.camera.position.set(0, 8.4, 31);
    this.camera.lookAt(0, -0.9, 0);

    this.controls = new OrbitControls(this.camera, renderer.domElement);
    this.controls.enableDamping = true;
    this.controls.dampingFactor = 0.05;
    this.controls.enablePan = false;
    this.controls.minDistance = 4;
    this.controls.maxDistance = 60;
    this.defaultAutoRotateSpeed = 0.2;
    // A little low, so the caption has the bottom of the wall to itself.
    this.controls.target.set(0, -0.9, 0);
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

  onResize() {
    this.camera.aspect = window.innerWidth / window.innerHeight;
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

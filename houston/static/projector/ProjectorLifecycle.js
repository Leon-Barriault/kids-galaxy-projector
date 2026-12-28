/**
 * Projector animation lifecycle: WebGL context loss, tab visibility, and a
 * guarded requestAnimationFrame loop so one bad frame cannot freeze the wall.
 */

/**
 * Mark every GPU resource in the scene dirty so Three.js re-uploads it after
 * the browser restores a lost WebGL context.
 *
 * @param {any} scene
 */
export function restoreSceneGpuResources(scene) {
  scene?.traverse((object) => {
    const geometry = object.geometry;
    if (geometry) {
      Object.values(geometry.attributes || {}).forEach((attribute) => {
        if (attribute) attribute.needsUpdate = true;
      });
      if (geometry.index) geometry.index.needsUpdate = true;
      if (geometry.morphAttributes) {
        Object.values(geometry.morphAttributes).forEach((attributes) => {
          (attributes || []).forEach((attribute) => {
            if (attribute) attribute.needsUpdate = true;
          });
        });
      }
    }
    if (object.isInstancedMesh) {
      if (object.instanceMatrix) object.instanceMatrix.needsUpdate = true;
      if (object.instanceColor) object.instanceColor.needsUpdate = true;
    }
    const materials = Array.isArray(object.material)
      ? object.material
      : object.material
        ? [object.material]
        : [];
    materials.forEach((material) => {
      if (!material) return;
      material.needsUpdate = true;
      Object.values(material).forEach((value) => {
        if (value?.isTexture) value.needsUpdate = true;
      });
    });
  });
}

/**
 * @typedef {object} ProjectorLifecycleOptions
 * @property {HTMLCanvasElement} canvas
 * @property {{ update: Function, reset?: Function, connect?: Function }} timer
 * @property {Document} [document]
 * @property {(callback: FrameRequestCallback) => number} [requestFrame]
 * @property {(handle: number) => void} [cancelFrame]
 * @property {() => void} [onContextLost]
 * @property {() => void} [onContextRestored]
 * @property {(error: unknown) => void} [onFrameError]
 */

/**
 * Owns pause/resume of the projector frame loop.
 */
export class ProjectorLifecycle {
  /**
   * @param {ProjectorLifecycleOptions} options
   */
  constructor({
    canvas,
    timer,
    document: documentRef = globalThis.document,
    requestFrame = (callback) => globalThis.requestAnimationFrame(callback),
    cancelFrame = (handle) => globalThis.cancelAnimationFrame(handle),
    onContextLost = () => {},
    onContextRestored = () => {},
    onFrameError = (error) => {
      console.error('Kids Galaxy projector frame failed', error);
    },
  }) {
    if (!canvas) throw new Error('Projector lifecycle requires a canvas');
    this.canvas = canvas;
    this.timer = timer;
    this.document = documentRef;
    this.requestFrame = requestFrame;
    this.cancelFrame = cancelFrame;
    this.onContextLost = onContextLost;
    this.onContextRestored = onContextRestored;
    this.onFrameError = onFrameError;
    this.frameHandle = 0;
    this.running = false;
    this.contextLost = false;
    this.frame = null;
    this.boundLoop = (timestamp) => this.loop(timestamp);
    this.boundContextLost = (event) => this.handleContextLost(event);
    this.boundContextRestored = () => this.handleContextRestored();
    this.boundVisibility = () => this.handleVisibilityChange();
  }

  /**
   * @param {(timestamp: number) => void} frame
   */
  start(frame) {
    this.frame = frame;
    this.timer.connect?.(this.document);
    this.canvas.addEventListener('webglcontextlost', this.boundContextLost, false);
    this.canvas.addEventListener('webglcontextrestored', this.boundContextRestored, false);
    this.document?.addEventListener('visibilitychange', this.boundVisibility, false);
    this.resume();
  }

  stop() {
    this.pause();
    this.canvas.removeEventListener('webglcontextlost', this.boundContextLost, false);
    this.canvas.removeEventListener('webglcontextrestored', this.boundContextRestored, false);
    this.document?.removeEventListener('visibilitychange', this.boundVisibility, false);
  }

  pause() {
    this.running = false;
    if (this.frameHandle) {
      this.cancelFrame(this.frameHandle);
      this.frameHandle = 0;
    }
  }

  resume() {
    if (this.running || this.contextLost || this.document?.hidden) return;
    this.running = true;
    // Drop the hidden/lost interval so the next frame does not jump orbits.
    this.timer.reset?.();
    this.schedule();
  }

  schedule() {
    if (!this.running) return;
    this.frameHandle = this.requestFrame(this.boundLoop);
  }

  /**
   * @param {number} timestamp
   */
  loop(timestamp) {
    this.frameHandle = 0;
    if (!this.running) return;
    try {
      this.timer.update(timestamp);
      this.frame?.(timestamp);
    } catch (error) {
      this.onFrameError(error);
    } finally {
      this.schedule();
    }
  }

  /**
   * @param {Event} event
   */
  handleContextLost(event) {
    event.preventDefault();
    this.contextLost = true;
    this.pause();
    this.onContextLost();
  }

  handleContextRestored() {
    this.contextLost = false;
    this.onContextRestored();
    this.resume();
  }

  handleVisibilityChange() {
    if (this.document?.hidden) {
      this.pause();
      return;
    }
    this.resume();
  }
}

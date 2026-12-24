/**
 * Projector lifecycle: context loss, visibility, and a guarded frame loop.
 *
 * These are the wall-freeze cases. They do not need WebGL or a server: a fake
 * canvas, document and timer are enough to prove pause/resume and that one
 * thrown frame still schedules the next one.
 */
import {
  ProjectorLifecycle,
  restoreSceneGpuResources,
} from '../../pi-server/static/projector/ProjectorLifecycle.js';

let failures = 0;
const check = (name, ok, detail = '') => {
  if (!ok) failures += 1;
  console.log(`  ${ok ? 'ok  ' : 'FAIL'} ${name}${detail ? ` (${detail})` : ''}`);
};

function fakeCanvas() {
  const listeners = new Map();
  return {
    listeners,
    addEventListener(type, handler) {
      listeners.set(type, handler);
    },
    removeEventListener(type) {
      listeners.delete(type);
    },
    dispatch(type, event = { preventDefault() {} }) {
      listeners.get(type)?.(event);
    },
  };
}

function fakeDocument() {
  const listeners = new Map();
  return {
    hidden: false,
    listeners,
    addEventListener(type, handler) {
      listeners.set(type, handler);
    },
    removeEventListener(type) {
      listeners.delete(type);
    },
    dispatch(type) {
      listeners.get(type)?.();
    },
  };
}

function fakeTimer() {
  return {
    updates: 0,
    resets: 0,
    connects: 0,
    update() {
      this.updates += 1;
    },
    reset() {
      this.resets += 1;
    },
    connect() {
      this.connects += 1;
    },
  };
}

function createHarness(frame) {
  const canvas = fakeCanvas();
  const documentRef = fakeDocument();
  const timer = fakeTimer();
  const queued = [];
  let nextHandle = 1;
  const lifecycle = new ProjectorLifecycle({
    canvas,
    timer,
    document: documentRef,
    requestFrame(callback) {
      const handle = nextHandle;
      nextHandle += 1;
      queued.push({ handle, callback });
      return handle;
    },
    cancelFrame(handle) {
      const index = queued.findIndex((entry) => entry.handle === handle);
      if (index >= 0) queued.splice(index, 1);
    },
    onFrameError() {},
  });
  lifecycle.start(frame);
  return {
    canvas,
    documentRef,
    timer,
    lifecycle,
    queued,
    flush() {
      const next = queued.shift();
      next?.callback(16);
    },
  };
}

console.log('\n1. a thrown frame still schedules the next one');
{
  let frames = 0;
  const harness = createHarness(() => {
    frames += 1;
    if (frames === 1) throw new Error('boom');
  });
  check('the loop starts running', harness.lifecycle.running && harness.queued.length === 1);
  harness.flush();
  check('the failed frame still queued a successor', harness.queued.length === 1);
  harness.flush();
  check('the next frame ran after the exception', frames === 2);
}

console.log('\n2. hiding the tab pauses animation and resume resets the timer');
{
  let frames = 0;
  const harness = createHarness(() => {
    frames += 1;
  });
  harness.flush();
  check('a visible tab keeps drawing', frames === 1);
  harness.documentRef.hidden = true;
  harness.documentRef.dispatch('visibilitychange');
  check('hiding the tab pauses the loop', harness.lifecycle.running === false);
  check('a paused loop has no queued frame', harness.queued.length === 0);
  harness.documentRef.hidden = false;
  harness.documentRef.dispatch('visibilitychange');
  check('showing the tab resumes the loop', harness.lifecycle.running === true);
  check('resume resets the timer so elapsed time does not jump', harness.timer.resets >= 1);
  harness.flush();
  check('animation continues after resume', frames === 2);
}

console.log('\n3. context loss preventDefault, pause, then restore');
{
  let frames = 0;
  let lost = 0;
  let restored = 0;
  const canvas = fakeCanvas();
  const documentRef = fakeDocument();
  const timer = fakeTimer();
  const queued = [];
  const lifecycle = new ProjectorLifecycle({
    canvas,
    timer,
    document: documentRef,
    requestFrame(callback) {
      queued.push(callback);
      return queued.length;
    },
    cancelFrame() {
      queued.length = 0;
    },
    onContextLost() {
      lost += 1;
    },
    onContextRestored() {
      restored += 1;
    },
  });
  lifecycle.start(() => {
    frames += 1;
  });
  let prevented = false;
  canvas.dispatch('webglcontextlost', {
    preventDefault() {
      prevented = true;
    },
  });
  check('context loss calls preventDefault so the browser can restore', prevented);
  check('context loss pauses the loop', lifecycle.running === false && lifecycle.contextLost);
  check('the recovering hook ran', lost === 1);
  queued.shift()?.(16);
  check('no frame runs while the context is lost', frames === 0);
  canvas.dispatch('webglcontextrestored');
  check('restore clears the lost flag and resumes', lifecycle.contextLost === false && lifecycle.running);
  check('the restore hook ran', restored === 1);
  queued.shift()?.(16);
  check('animation continues after restore', frames === 1);
}

console.log('\n4. restore marks geometry and textures dirty');
{
  const geometry = {
    attributes: { position: { needsUpdate: false } },
    index: { needsUpdate: false },
  };
  const texture = { isTexture: true, needsUpdate: false };
  const material = { needsUpdate: false, map: texture };
  const mesh = { geometry, material, isInstancedMesh: true, instanceMatrix: { needsUpdate: false } };
  restoreSceneGpuResources({
    traverse(callback) {
      callback(mesh);
    },
  });
  check('position attribute is marked dirty', geometry.attributes.position.needsUpdate);
  check('index buffer is marked dirty', geometry.index.needsUpdate);
  check('material is marked dirty', material.needsUpdate);
  check('map texture is marked dirty', texture.needsUpdate);
  check('instance matrix is marked dirty', mesh.instanceMatrix.needsUpdate);
}

if (failures) {
  console.error(`\n${failures} projector lifecycle check(s) failed.`);
  process.exit(1);
}
console.log('\nAll projector lifecycle checks passed.');

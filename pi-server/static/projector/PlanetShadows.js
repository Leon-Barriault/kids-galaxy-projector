/**
 * Shared shadow flags for planet meshes.
 *
 * High-fidelity features and the Easter companion swap both need the same
 * cast/receive walk; keeping it in one place avoids two copies drifting.
 *
 * @param {any} object
 */
export function enableShadows(object) {
  object?.traverse((child) => {
    if (!child.isMesh) return;
    child.castShadow = true;
    child.receiveShadow = true;
  });
}

/**
 * Cast the shadow of a body without its picture.
 *
 * three.js draws every shadow with one shared material, and that material keeps
 * the last picture it was given. After the planet had left and its picture was
 * freed, the next shadow put it back on the graphics card, where nothing freed it
 * again: 11 MB each time. The outline of a body does not need its picture.
 */
export function castShadowWithoutPicture(mesh) {
  mesh.castShadow = true;
  mesh.onBeforeShadow = (_renderer, _object, _camera, _shadowCamera, _geometry, shadowMaterial) => {
    shadowMaterial.map = null;
  };
}

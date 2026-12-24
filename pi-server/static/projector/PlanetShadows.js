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

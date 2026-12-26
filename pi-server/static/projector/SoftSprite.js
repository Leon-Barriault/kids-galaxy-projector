import * as THREE from 'three';

let sprite = null;

/** A round, soft light. Without a picture, a point is a square. */
export function softSprite() {
  if (sprite) return sprite;
  const size = 64;
  const canvas = document.createElement('canvas');
  canvas.width = size;
  canvas.height = size;
  const context = canvas.getContext('2d');
  const light = context.createRadialGradient(size / 2, size / 2, 0, size / 2, size / 2, size / 2);
  light.addColorStop(0, 'rgba(255,255,255,1)');
  light.addColorStop(0.18, 'rgba(255,255,255,0.82)');
  light.addColorStop(0.42, 'rgba(255,255,255,0.2)');
  light.addColorStop(1, 'rgba(255,255,255,0)');
  context.fillStyle = light;
  context.fillRect(0, 0, size, size);
  sprite = new THREE.CanvasTexture(canvas);
  sprite.colorSpace = THREE.SRGBColorSpace;
  // One picture for every particle on the wall: whoever uses it must not free it.
  sprite.userData.kidsGalaxyShared = true;
  return sprite;
}

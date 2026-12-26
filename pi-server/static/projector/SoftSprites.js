import * as THREE from 'three';

let sprite = null;

/** A soft round light instead of the square a point is without a picture. */
export function softSpriteFor() {
  if (sprite) return sprite;
  const canvas = document.createElement('canvas');
  canvas.width = 64;
  canvas.height = 64;
  const context = canvas.getContext('2d');
  const light = context.createRadialGradient(32, 32, 0, 32, 32, 32);
  light.addColorStop(0, 'rgba(255,255,255,1)');
  light.addColorStop(0.18, 'rgba(255,255,255,0.82)');
  light.addColorStop(0.42, 'rgba(255,255,255,0.2)');
  light.addColorStop(1, 'rgba(255,255,255,0)');
  context.fillStyle = light;
  context.fillRect(0, 0, 64, 64);
  sprite = new THREE.CanvasTexture(canvas);
  sprite.colorSpace = THREE.SRGBColorSpace;
  return sprite;
}

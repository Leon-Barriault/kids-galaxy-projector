import * as THREE from 'three';

const EASTER_EGG_PALETTE = [
  0xf7a8cf,
  0xb8a5ff,
  0x8eddf5,
  0xffd778,
  0xa8e7a0,
  0xf3b58a,
];

export function normalizeTheme(theme) {
  return ['halloween', 'christmas', 'easter'].includes(theme) ? theme : 'default';
}

export function asteroidStyleForTheme(theme) {
  const normalized = normalizeTheme(theme);
  if (normalized === 'halloween') return 'pumpkin';
  if (normalized === 'christmas') return 'snowball';
  if (normalized === 'easter') return 'easter-egg';
  return 'rock';
}

export function easterEggColorFor(index) {
  return new THREE.Color(EASTER_EGG_PALETTE[Math.abs(index) % EASTER_EGG_PALETTE.length]);
}

function deformPumpkin(geometry) {
  const position = geometry.getAttribute('position');
  const vertex = new THREE.Vector3();
  for (let index = 0; index < position.count; index += 1) {
    vertex.fromBufferAttribute(position, index);
    const angle = Math.atan2(vertex.z, vertex.x);
    const lobe = 1 + Math.cos(angle * 8) * 0.085;
    vertex.x *= lobe;
    vertex.z *= lobe;
    vertex.y *= 0.9;
    position.setXYZ(index, vertex.x, vertex.y, vertex.z);
  }
  position.needsUpdate = true;
  geometry.computeVertexNormals();
  return geometry;
}

function deformSnowball(geometry) {
  const position = geometry.getAttribute('position');
  const vertex = new THREE.Vector3();
  for (let index = 0; index < position.count; index += 1) {
    vertex.fromBufferAttribute(position, index);
    const radius = vertex.length();
    if (radius <= 0) continue;
    const normal = vertex.clone().normalize();
    const variation =
      1 +
      Math.sin(normal.x * 13 + normal.z * 7) * 0.018 +
      Math.sin(normal.y * 17 - normal.x * 5) * 0.012;
    vertex.multiplyScalar(variation);
    position.setXYZ(index, vertex.x, vertex.y, vertex.z);
  }
  position.needsUpdate = true;
  geometry.computeVertexNormals();
  return geometry;
}

function deformEasterEgg(geometry, radius) {
  const position = geometry.getAttribute('position');
  const vertex = new THREE.Vector3();
  for (let index = 0; index < position.count; index += 1) {
    vertex.fromBufferAttribute(position, index);
    vertex.y *= 1.28;
    const normalizedY = THREE.MathUtils.clamp(vertex.y / (radius * 1.28), -1, 1);
    const taper = normalizedY > 0
      ? 1 - normalizedY * 0.17
      : 1 + Math.abs(normalizedY) * 0.035;
    vertex.x *= taper;
    vertex.z *= taper;
    position.setXYZ(index, vertex.x, vertex.y, vertex.z);
  }
  position.needsUpdate = true;

  const colors = new Float32Array(position.count * 3);
  for (let index = 0; index < position.count; index += 1) {
    const normalizedY = THREE.MathUtils.clamp(
      (position.getY(index) / (radius * 1.28) + 1) / 2,
      0,
      1,
    );
    const stripe = 0.82 + (0.5 + 0.5 * Math.sin(normalizedY * Math.PI * 9)) * 0.18;
    const dotRipple = 0.96 + Math.sin(normalizedY * Math.PI * 23) * 0.025;
    const tone = THREE.MathUtils.clamp(stripe * dotRipple, 0.78, 1);
    colors[index * 3] = tone;
    colors[index * 3 + 1] = tone;
    colors[index * 3 + 2] = tone;
  }
  geometry.setAttribute('color', new THREE.BufferAttribute(colors, 3));
  geometry.computeVertexNormals();
  geometry.userData.kidsGalaxyEasterEggPattern = true;
  return geometry;
}

export function createAsteroidGeometry(theme, radius = 0.16) {
  const style = asteroidStyleForTheme(theme);
  let geometry;
  if (style === 'pumpkin') {
    geometry = deformPumpkin(new THREE.SphereGeometry(radius, 28, 20));
    geometry.userData.kidsGalaxyPumpkin = true;
  } else if (style === 'snowball') {
    geometry = deformSnowball(new THREE.IcosahedronGeometry(radius, 3));
    geometry.userData.kidsGalaxySnowball = true;
  } else if (style === 'easter-egg') {
    geometry = deformEasterEgg(new THREE.SphereGeometry(radius, 34, 26), radius);
    geometry.userData.kidsGalaxyEasterEgg = true;
  } else {
    geometry = new THREE.IcosahedronGeometry(radius, 1);
    geometry.userData.kidsGalaxyAsteroidRock = true;
  }
  geometry.userData.kidsGalaxyAsteroidStyle = style;
  return geometry;
}

export function createAsteroidMaterial(theme) {
  const style = asteroidStyleForTheme(theme);
  if (style === 'pumpkin') {
    return new THREE.MeshPhysicalMaterial({
      color: 0xf27922,
      roughness: 0.62,
      metalness: 0.005,
      clearcoat: 0.08,
      clearcoatRoughness: 0.68,
    });
  }
  if (style === 'snowball') {
    return new THREE.MeshPhysicalMaterial({
      color: 0xf7fbff,
      roughness: 0.84,
      metalness: 0,
      clearcoat: 0.025,
      clearcoatRoughness: 0.9,
    });
  }
  if (style === 'easter-egg') {
    return new THREE.MeshPhysicalMaterial({
      color: 0xffffff,
      vertexColors: true,
      roughness: 0.43,
      metalness: 0.002,
      clearcoat: 0.14,
      clearcoatRoughness: 0.5,
    });
  }
  return new THREE.MeshStandardMaterial({
    color: 0x81766c,
    roughness: 0.9,
    metalness: 0.025,
  });
}

export function createPumpkinStemGeometry(radius = 0.16) {
  const geometry = new THREE.CylinderGeometry(radius * 0.16, radius * 0.21, radius * 0.55, 8);
  geometry.translate(0, radius * 1.08, 0);
  geometry.userData.kidsGalaxyPumpkinStem = true;
  return geometry;
}

export function createPumpkinStemMaterial() {
  return new THREE.MeshStandardMaterial({
    color: 0x4d6d32,
    roughness: 0.86,
    metalness: 0,
  });
}

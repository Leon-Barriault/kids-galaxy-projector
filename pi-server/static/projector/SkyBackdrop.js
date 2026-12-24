import * as THREE from 'three';

import { wallPrefersCalmMotion } from './MotionPolicy.js';
import { normalizeTheme, themeDefinition } from './ThemeRegistry.js';

const STAR_VERTEX = `
  attribute float starSize;
  attribute float starPhase;
  varying vec3 vColor;
  uniform float uTime;
  uniform float uTwinkle;
  void main() {
    vColor = color;
    vec4 mvPosition = modelViewMatrix * vec4(position, 1.0);
    float pulse = 1.0 + uTwinkle * 0.28 * sin(uTime * (0.55 + starPhase) + starPhase * 6.2832);
    gl_PointSize = starSize * pulse * (280.0 / max(1.0, -mvPosition.z));
    gl_Position = projectionMatrix * mvPosition;
  }
`;

const STAR_FRAGMENT = `
  varying vec3 vColor;
  uniform float uOpacity;
  void main() {
    vec2 centred = gl_PointCoord - vec2(0.5);
    float radius = length(centred);
    if (radius > 0.5) discard;
    float glow = smoothstep(0.5, 0.08, radius);
    gl_FragColor = vec4(vColor, glow * uOpacity);
  }
`;

function starColour(roll) {
  if (roll < 0.15) return [1.0, 0.86, 0.58];
  if (roll < 0.35) return [0.72, 0.86, 1.0];
  const grey = 0.78 + Math.random() * 0.22;
  return [grey, grey, grey];
}

function createStarLayer({ count, radiusMin, radiusMax, sizeMin, sizeMax, opacity }) {
  const geometry = new THREE.BufferGeometry();
  const positions = new Float32Array(count * 3);
  const colors = new Float32Array(count * 3);
  const sizes = new Float32Array(count);
  const phases = new Float32Array(count);

  for (let index = 0; index < count; index += 1) {
    const radius = radiusMin + Math.random() * (radiusMax - radiusMin);
    const theta = Math.random() * Math.PI * 2;
    const phi = Math.acos(2 * Math.random() - 1);
    positions[index * 3] = radius * Math.sin(phi) * Math.cos(theta);
    positions[index * 3 + 1] = radius * Math.sin(phi) * Math.sin(theta);
    positions[index * 3 + 2] = radius * Math.cos(phi);
    const colour = starColour(Math.random());
    colors[index * 3] = colour[0];
    colors[index * 3 + 1] = colour[1];
    colors[index * 3 + 2] = colour[2];
    sizes[index] = sizeMin + Math.random() * (sizeMax - sizeMin);
    phases[index] = Math.random();
  }

  geometry.setAttribute('position', new THREE.BufferAttribute(positions, 3));
  geometry.setAttribute('color', new THREE.BufferAttribute(colors, 3));
  geometry.setAttribute('starSize', new THREE.BufferAttribute(sizes, 1));
  geometry.setAttribute('starPhase', new THREE.BufferAttribute(phases, 1));

  const material = new THREE.ShaderMaterial({
    uniforms: {
      uTime: { value: 0 },
      uTwinkle: { value: 1 },
      uOpacity: { value: opacity },
    },
    vertexShader: STAR_VERTEX,
    fragmentShader: STAR_FRAGMENT,
    vertexColors: true,
    transparent: true,
    depthWrite: false,
    blending: THREE.AdditiveBlending,
  });
  const points = new THREE.Points(geometry, material);
  points.userData.kidsGalaxyStarLayer = true;
  points.frustumCulled = false;
  return points;
}

function paintNebulaCanvas(colours) {
  const canvas = document.createElement('canvas');
  canvas.width = 512;
  canvas.height = 512;
  const context = canvas.getContext('2d');
  context.clearRect(0, 0, 512, 512);
  colours.forEach((colour, index) => {
    const cx = 140 + ((index * 97) % 240);
    const cy = 120 + ((index * 67) % 260);
    const radius = 150 + (index % 3) * 40;
    const gradient = context.createRadialGradient(cx, cy, 8, cx, cy, radius);
    gradient.addColorStop(0, colour);
    gradient.addColorStop(1, 'rgba(0,0,0,0)');
    context.fillStyle = gradient;
    context.fillRect(0, 0, 512, 512);
  });
  return canvas;
}

function nebulaPalette(theme) {
  const definition = themeDefinition(theme);
  if (definition.nebula?.length) return definition.nebula;
  return ['rgba(70, 110, 190, 0.28)', 'rgba(120, 70, 170, 0.18)', 'rgba(40, 80, 140, 0.22)'];
}

/**
 * Layered starfield and a soft nebula wash behind the gallery.
 * Motion stays gentle, and calm / night / reduced-motion skies do not twinkle.
 */
export class SkyBackdrop {
  constructor(scene) {
    this.scene = scene;
    this.group = new THREE.Group();
    this.group.userData.kidsGalaxySkyBackdrop = true;
    this.theme = 'default';
    this.calm = false;
    this.starRotationSpeed = 0.00035;
    this.rebuild('default', 7200);
    scene.add(this.group);
  }

  rebuild(theme, starCount = 7200) {
    this.disposeContents();
    this.theme = normalizeTheme(theme);
    const night = this.theme === 'night-sky' || this.theme === 'remembrance-day';
    const distant = createStarLayer({
      count: Math.round(starCount * 0.62),
      radiusMin: 140,
      radiusMax: 240,
      sizeMin: night ? 0.8 : 1.05,
      sizeMax: night ? 1.6 : 2.2,
      opacity: night ? 0.55 : 0.78,
    });
    const near = createStarLayer({
      count: Math.round(starCount * 0.38),
      radiusMin: 90,
      radiusMax: 150,
      sizeMin: night ? 1.2 : 1.7,
      sizeMax: night ? 2.6 : 3.8,
      opacity: night ? 0.7 : 0.95,
    });
    this.stars = new THREE.Group();
    this.stars.add(distant, near);
    this.stars.userData.kidsGalaxyStarField = true;
    this.group.add(this.stars);

    const nebulaTexture = new THREE.CanvasTexture(paintNebulaCanvas(nebulaPalette(this.theme)));
    nebulaTexture.colorSpace = THREE.SRGBColorSpace;
    this.nebulaTexture = nebulaTexture;
    this.nebula = new THREE.Group();
    const opacity = night ? 0.18 : 0.5;
    [
      { scale: 210, position: [-40, 18, -90], rotation: 0.4 },
      { scale: 180, position: [55, -22, -70], rotation: -0.7 },
      { scale: 160, position: [10, 30, 80], rotation: 1.1 },
    ].forEach((spec) => {
      const sprite = new THREE.Sprite(
        new THREE.SpriteMaterial({
          map: nebulaTexture,
          transparent: true,
          opacity,
          depthWrite: false,
          blending: THREE.AdditiveBlending,
        }),
      );
      sprite.scale.setScalar(spec.scale);
      sprite.position.set(...spec.position);
      sprite.material.rotation = spec.rotation;
      sprite.userData.kidsGalaxyNebula = true;
      this.nebula.add(sprite);
    });
    this.group.add(this.nebula);
    this.applyMotion();
  }

  applyBehavior(behavior) {
    const theme = normalizeTheme(behavior?.theme);
    const definition = themeDefinition(theme);
    const ambientEnabled = behavior?.ambient_effects !== false;
    this.starRotationSpeed = ambientEnabled
      ? definition.starRotationSpeed
      : theme === 'remembrance-day'
        ? 0.00005
        : 0.0002;
    this.calm = wallPrefersCalmMotion(behavior);
    if (theme !== this.theme) this.rebuild(theme);
    else this.applyMotion();
  }

  applyMotion() {
    const twinkle = this.calm || this.theme === 'night-sky' || this.theme === 'remembrance-day' ? 0 : 1;
    this.stars?.traverse((child) => {
      if (child.material?.uniforms?.uTwinkle) child.material.uniforms.uTwinkle.value = twinkle;
    });
  }

  update(t) {
    this.group.rotation.y += this.starRotationSpeed;
    this.stars?.traverse((child) => {
      if (child.material?.uniforms?.uTime) child.material.uniforms.uTime.value = t;
    });
    if (this.nebula && !this.calm) {
      this.nebula.rotation.y -= this.starRotationSpeed * 0.35;
    }
  }

  disposeContents() {
    this.group.traverse((child) => {
      child.geometry?.dispose();
      if (!child.material) return;
      const materials = Array.isArray(child.material) ? child.material : [child.material];
      materials.forEach((material) => material.dispose());
    });
    this.nebulaTexture?.dispose();
    this.nebulaTexture = null;
    this.group.clear();
  }

  dispose() {
    this.disposeContents();
    this.scene.remove(this.group);
  }
}

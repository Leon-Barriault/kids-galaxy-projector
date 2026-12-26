import * as THREE from 'three';

function seeded(seed) {
  let s = seed >>> 0;
  return () => {
    s = (Math.imul(s, 1664525) + 1013904223) >>> 0;
    return s / 4294967296;
  };
}

function canvasOf(width, height) {
  const canvas = document.createElement('canvas');
  canvas.width = width;
  canvas.height = height;
  return [canvas, canvas.getContext('2d')];
}

let moonMaps = null;
/** Dark seas and many craters, painted once and shared by every moon. */
function moonTextures() {
  if (moonMaps) return moonMaps;
  const [colour, paint] = canvasOf(512, 256);
  const [height, relief] = canvasOf(512, 256);
  const random = seeded(7);
  paint.fillStyle = '#b9b6b0';
  paint.fillRect(0, 0, 512, 256);
  relief.fillStyle = '#808080';
  relief.fillRect(0, 0, 512, 256);
  const spot = (context, x, y, rx, ry, stops) => {
    for (const shift of [-512, 0, 512]) {
      context.save();
      context.translate(x + shift, y);
      context.scale(rx, ry);
      const light = context.createRadialGradient(0, 0, 0, 0, 0, 1);
      stops.forEach(([at, value]) => light.addColorStop(at, value));
      context.fillStyle = light;
      context.fillRect(-1, -1, 2, 2);
      context.restore();
    }
  };
  for (let i = 0; i < 22; i += 1) {
    const [x, y, r] = [random() * 512, 60 + random() * 136, 18 + random() * 46];
    spot(paint, x, y, r * 1.3, r, [[0, 'rgba(92,92,98,0.55)'], [0.7, 'rgba(98,98,104,0.34)'], [1, 'rgba(98,98,104,0)']]);
    spot(relief, x, y, r * 1.3, r, [[0, 'rgba(92,92,92,0.6)'], [1, 'rgba(92,92,92,0)']]);
  }
  for (let i = 0; i < 260; i += 1) {
    const latitude = Math.asin(random() * 2 - 1);
    const [x, y] = [random() * 512, 128 + (latitude / Math.PI) * 256];
    const r = 1.6 + random() ** 4 * 16;
    const rx = Math.min(60, r / Math.max(0.18, Math.cos(latitude)));
    spot(relief, x, y, rx, r, [[0, 'rgba(40,40,40,0.9)'], [0.62, 'rgba(70,70,70,0.75)'], [0.8, 'rgba(230,230,230,0.85)'], [1, 'rgba(128,128,128,0)']]);
    spot(paint, x, y, rx, r, [[0, 'rgba(120,118,116,0.4)'], [0.65, 'rgba(120,118,116,0.25)'], [0.82, 'rgba(226,224,218,0.5)'], [1, 'rgba(226,224,218,0)']]);
  }
  const map = new THREE.CanvasTexture(colour);
  map.colorSpace = THREE.SRGBColorSpace;
  const bumpMap = new THREE.CanvasTexture(height);
  [map, bumpMap].forEach((texture) => { texture.wrapS = THREE.RepeatWrapping; texture.anisotropy = 4; texture.userData.kidsGalaxyShared = true; });
  moonMaps = { map, bumpMap };
  return moonMaps;
}

export function createMoonModel(radius = 0.24) {
  const moon = new THREE.Mesh(
    new THREE.SphereGeometry(radius, 48, 32),
    new THREE.MeshStandardMaterial({ ...moonTextures(), bumpScale: 2.2, roughness: 0.96, metalness: 0 }),
  );
  return moon;
}

let panelMap = null;
function solarCells() {
  if (panelMap) return panelMap;
  const [canvas, context] = canvasOf(192, 96);
  context.fillStyle = '#c9d6ea';
  context.fillRect(0, 0, 192, 96);
  for (let column = 0; column < 8; column += 1) {
    for (let row = 0; row < 4; row += 1) {
      const cell = context.createLinearGradient(column * 24, row * 24, column * 24 + 24, row * 24 + 24);
      cell.addColorStop(0, '#24479c');
      cell.addColorStop(1, '#0e1f57');
      context.fillStyle = cell;
      context.fillRect(column * 24 + 1.2, row * 24 + 1.2, 21.6, 21.6);
    }
  }
  panelMap = new THREE.CanvasTexture(canvas);
  panelMap.colorSpace = THREE.SRGBColorSpace;
  panelMap.anisotropy = 4;
  panelMap.userData.kidsGalaxyShared = true;
  return panelMap;
}

/** Gold foil, two wings of solar cells and a dish: a satellite a child knows. */
export function createSatelliteModel() {
  const group = new THREE.Group();
  const foil = new THREE.MeshStandardMaterial({ color: 0xd9a03a, roughness: 0.34, metalness: 0.75, flatShading: true });
  const white = new THREE.MeshStandardMaterial({ color: 0xf2f4f8, roughness: 0.5, metalness: 0.1, side: THREE.DoubleSide });
  const metal = new THREE.MeshStandardMaterial({ color: 0xb8c0cc, roughness: 0.4, metalness: 0.8 });
  const cells = new THREE.MeshStandardMaterial({ map: solarCells(), roughness: 0.28, metalness: 0.35 });
  const add = (geometry, material, x = 0, y = 0, z = 0) => {
    const part = new THREE.Mesh(geometry, material);
    part.position.set(x, y, z);
    group.add(part);
    return part;
  };
  add(new THREE.CylinderGeometry(0.085, 0.095, 0.24, 8, 1), foil);
  add(new THREE.CylinderGeometry(0.1, 0.1, 0.018, 8, 1), white, 0, 0.125, 0);
  for (const side of [-1, 1]) {
    add(new THREE.CylinderGeometry(0.008, 0.008, 0.12, 6), metal, side * 0.13, 0, 0).rotation.z = Math.PI / 2;
    add(new THREE.BoxGeometry(0.34, 0.17, 0.008), cells, side * 0.35, 0, 0);
  }
  const dish = add(new THREE.SphereGeometry(0.085, 20, 10, 0, Math.PI * 2, 0, Math.PI / 2.6), white, 0, 0.2, 0);
  dish.rotation.x = Math.PI;
  add(new THREE.CylinderGeometry(0.005, 0.005, 0.09, 5), metal, 0, 0.19, 0);
  group.rotation.x = 0.5;
  const holder = new THREE.Group();
  holder.add(group);
  return holder;
}

let starGeometry = null;
function fivePointedStar() {
  if (starGeometry) return starGeometry;
  const shape = new THREE.Shape();
  for (let i = 0; i < 10; i += 1) {
    const angle = (i * Math.PI) / 5 + Math.PI / 2;
    const reach = i % 2 ? 0.5 : 1;
    const [x, y] = [Math.cos(angle) * reach, Math.sin(angle) * reach];
    if (i) shape.lineTo(x, y);
    else shape.moveTo(x, y);
  }
  shape.closePath();
  starGeometry = new THREE.ExtrudeGeometry(shape, { depth: 0.16, bevelThickness: 0.2, bevelSize: 0.16, bevelSegments: 5, steps: 1 });
  starGeometry.center();
  return starGeometry;
}

/** Four soft golden stars that keep together. */
export function createStarsModel() {
  const group = new THREE.Group();
  [[-0.2, 0.05, 0, 0.13, 0xffd451, 0.2], [0.17, 0.17, 0.05, 0.095, 0xffc23d, -0.35], [0.09, -0.17, -0.03, 0.085, 0xffdf7a, 0.5], [-0.04, 0.29, 0.02, 0.07, 0xffb83a, -0.1]]
    .forEach(([x, y, z, size, color, roll]) => {
      const star = new THREE.Mesh(fivePointedStar(), new THREE.MeshStandardMaterial({ color, emissive: color, emissiveIntensity: 0.28, roughness: 0.42, metalness: 0.05 }));
      star.position.set(x, y, z);
      star.scale.setScalar(size);
      star.rotation.set(0.12, 0.35, roll);
      group.add(star);
    });
  return group;
}

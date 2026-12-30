/**
 * The golden mirror before the face of an astronaut.
 *
 * What it reflects is painted once. The graphics card looks it up by the way the glass
 * faces the viewer, so the light glides over the gold while the astronaut turns.
 */
import * as THREE from 'three';

const TURN = Math.PI * 2;
/** The middle of the head in a suit, and the size of its helmet. */
export const HEAD = Object.freeze([0, 0.7, 0.012]);
export const HELMET = 0.205;
/** How far the mirror goes round the head: to each side, and up and down. */
const [WIDE, HIGH] = [1.2, 0.74];
const [RINGS, SPOKES] = [6, 40];

/** A place before the face: `x` and `y` go from -1 to 1 over the mirror. */
export function onTheVisor(x, y, radius, target = new THREE.Vector3()) {
  const [side, up] = [x * WIDE, y * HIGH - 0.04];
  return target.set(Math.sin(side) * Math.cos(up), Math.sin(up), Math.cos(side) * Math.cos(up)).multiplyScalar(radius);
}

/** The outline of the mirror: a rectangle with very round corners. */
export function edgeOfTheVisor(angle, share = 1) {
  const round = (value) => Math.sign(value) * Math.abs(value) ** 0.72 * share;
  return [round(Math.cos(angle)), round(Math.sin(angle))];
}

function visorShape() {
  const [places, facings, faces] = [[], [], []];
  const at = new THREE.Vector3();
  for (let ring = 0; ring <= RINGS; ring += 1) {
    for (let spoke = 0; spoke <= SPOKES; spoke += 1) {
      onTheVisor(...edgeOfTheVisor((spoke / SPOKES) * TURN, ring / RINGS), HELMET * 1.05, at);
      places.push(at.x + HEAD[0], at.y * 1.02 + HEAD[1], at.z + HEAD[2]);
      facings.push(...at.normalize().toArray());
    }
  }
  const row = SPOKES + 1;
  for (let ring = 0; ring < RINGS; ring += 1) {
    for (let spoke = 0; spoke < SPOKES; spoke += 1) {
      const corner = ring * row + spoke;
      faces.push(corner, corner + row, corner + 1, corner + 1, corner + row, corner + row + 1);
    }
  }
  const shape = new THREE.BufferGeometry();
  shape.setAttribute('position', new THREE.Float32BufferAttribute(places, 3));
  shape.setAttribute('normal', new THREE.Float32BufferAttribute(facings, 3));
  shape.setIndex(faces);
  return shape;
}

const GOLD = [
  [0, '#241003'], [0.2, '#4f2906'], [0.42, '#a8640e'], [0.56, '#eda028'], [0.62, '#ffd985'], [0.66, '#c98422'], [1, '#422004'],
];
/** A planet far below, with its thin blue air. */
const PLANET = [[0, '#6f4310'], [0.55, '#c08330'], [0.84, '#ffe2a0'], [0.92, '#d9ecff'], [1, 'rgba(120,170,255,0)']];
const SIZE = 256;

function fill(paint, light, stops) {
  stops.forEach(([stop, tint]) => light.addColorStop(stop, tint));
  paint.fillStyle = light;
  paint.fillRect(0, 0, SIZE, SIZE);
}

/** Black space above, the sun, and the bright curve of a planet. */
function paintReflection() {
  const canvas = document.createElement('canvas');
  canvas.width = SIZE;
  canvas.height = SIZE;
  const paint = canvas.getContext('2d');
  const middle = SIZE / 2;
  fill(paint, paint.createLinearGradient(0, 0, 0, SIZE), GOLD);
  paint.save();
  paint.beginPath();
  paint.arc(middle, 390, 250, 0, TURN);
  paint.clip();
  fill(paint, paint.createRadialGradient(middle, 390, 205, middle, 390, 250), PLANET);
  paint.restore();
  const shine = (x, y, reach, strength) => fill(paint, paint.createRadialGradient(x, y, 0, x, y, reach), [
    [0, `rgba(255,253,246,${strength})`], [0.25, `rgba(255,240,205,${strength * 0.55})`], [1, 'rgba(255,200,110,0)'],
  ]);
  shine(86, 84, 58, 1);
  shine(86, 84, 18, 1);
  shine(168, 128, 22, 0.8);
  // The edge of a mirror is always darker.
  fill(paint, paint.createRadialGradient(middle, middle, 92, middle, middle, middle), [[0, 'rgba(40,16,0,0)'], [1, 'rgba(40,16,0,0.75)']]);
  const picture = new THREE.CanvasTexture(canvas);
  picture.colorSpace = THREE.SRGBColorSpace;
  return picture;
}

let shared = null;

/** One shape and one picture for every astronaut, so none of them may free it: see PlanetEntity.js. */
export function goldenVisor() {
  if (!shared) {
    shared = { shape: visorShape(), picture: paintReflection() };
    shared.shape.userData.kidsGalaxyShared = true;
    shared.picture.userData.kidsGalaxyShared = true;
  }
  return new THREE.Mesh(shared.shape, new THREE.MeshMatcapMaterial({ matcap: shared.picture }));
}

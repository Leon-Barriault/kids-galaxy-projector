/**
 * The friends that fly round a planet: a moon, a satellite and a few stars.
 * The astronauts have their own file, Astronauts.js, and whoever comes for a holiday is
 * in HolidayFriends.js.
 *
 * Pictures and shapes are made once and shared by every planet on the wall.
 */
import * as THREE from 'three';

const MAP_WIDTH = 512;
const MAP_HEIGHT = 256;
const SEAS = 22;
const CRATERS = 260;

let moonPictures = null;
let solarCells = null;
let starShape = null;

/** Whoever uses a shared thing must not free it, see PlanetEntity.js. */
function shared(resource) {
  resource.userData.kidsGalaxyShared = true;
  return resource;
}

function seeded(seed) {
  let state = seed >>> 0;
  return () => {
    state = (Math.imul(state, 1664525) + 1013904223) >>> 0;
    return state / 4294967296;
  };
}

function canvasOf(width, height) {
  const canvas = document.createElement('canvas');
  canvas.width = width;
  canvas.height = height;
  return canvas.getContext('2d');
}

function pictureOf(context, colorSpace) {
  const picture = new THREE.CanvasTexture(context.canvas);
  picture.colorSpace = colorSpace;
  picture.wrapS = THREE.RepeatWrapping;
  picture.anisotropy = 4;
  return shared(picture);
}

/** A soft round spot on a map of a sphere, whole across the seam of the map. */
function spot(context, { x, y, wide, high }, stops) {
  for (const shift of [-MAP_WIDTH, 0, MAP_WIDTH]) {
    context.save();
    context.translate(x + shift, y);
    context.scale(wide, high);
    const light = context.createRadialGradient(0, 0, 0, 0, 0, 1);
    stops.forEach(([at, colour]) => light.addColorStop(at, colour));
    context.fillStyle = light;
    context.fillRect(-1, -1, 2, 2);
    context.restore();
  }
}

/** Dark seas and many craters. */
function paintMoon() {
  if (moonPictures) return moonPictures;
  const colour = canvasOf(MAP_WIDTH, MAP_HEIGHT);
  const relief = canvasOf(MAP_WIDTH, MAP_HEIGHT);
  const random = seeded(7);
  colour.fillStyle = '#b9b6b0';
  colour.fillRect(0, 0, MAP_WIDTH, MAP_HEIGHT);
  relief.fillStyle = '#808080';
  relief.fillRect(0, 0, MAP_WIDTH, MAP_HEIGHT);

  for (let index = 0; index < SEAS; index += 1) {
    const x = random() * MAP_WIDTH;
    const y = 60 + random() * 136;
    const high = 18 + random() * 46;
    const place = { x, y, wide: high * 1.3, high };
    spot(colour, place, [
      [0, 'rgba(92,92,98,0.55)'],
      [0.7, 'rgba(98,98,104,0.34)'],
      [1, 'rgba(98,98,104,0)'],
    ]);
    spot(relief, place, [
      [0, 'rgba(92,92,92,0.6)'],
      [1, 'rgba(92,92,92,0)'],
    ]);
  }

  for (let index = 0; index < CRATERS; index += 1) {
    const latitude = Math.asin(random() * 2 - 1);
    const x = random() * MAP_WIDTH;
    const y = MAP_HEIGHT / 2 + (latitude / Math.PI) * MAP_HEIGHT;
    const high = 1.6 + random() ** 4 * 16;
    // Near the poles the map is stretched, so a round crater is drawn wide there.
    const wide = Math.min(60, high / Math.max(0.18, Math.cos(latitude)));
    const place = { x, y, wide, high };
    spot(relief, place, [
      [0, 'rgba(40,40,40,0.9)'],
      [0.62, 'rgba(70,70,70,0.75)'],
      [0.8, 'rgba(230,230,230,0.85)'],
      [1, 'rgba(128,128,128,0)'],
    ]);
    spot(colour, place, [
      [0, 'rgba(120,118,116,0.4)'],
      [0.65, 'rgba(120,118,116,0.25)'],
      [0.82, 'rgba(226,224,218,0.5)'],
      [1, 'rgba(226,224,218,0)'],
    ]);
  }

  moonPictures = {
    map: pictureOf(colour, THREE.SRGBColorSpace),
    bumpMap: pictureOf(relief, THREE.NoColorSpace),
  };
  return moonPictures;
}

export function createMoon() {
  return new THREE.Mesh(
    new THREE.SphereGeometry(0.24, 48, 32),
    new THREE.MeshStandardMaterial({
      ...paintMoon(),
      bumpScale: 2.2,
      roughness: 0.96,
      metalness: 0,
    }),
  );
}

function paintSolarCells() {
  if (solarCells) return solarCells;
  const side = 24;
  const context = canvasOf(8 * side, 4 * side);
  context.fillStyle = '#c9d6ea';
  context.fillRect(0, 0, 8 * side, 4 * side);
  for (let column = 0; column < 8; column += 1) {
    for (let row = 0; row < 4; row += 1) {
      const [x, y] = [column * side, row * side];
      const cell = context.createLinearGradient(x, y, x + side, y + side);
      cell.addColorStop(0, '#24479c');
      cell.addColorStop(1, '#0e1f57');
      context.fillStyle = cell;
      context.fillRect(x + 1.2, y + 1.2, side - 2.4, side - 2.4);
    }
  }
  solarCells = pictureOf(context, THREE.SRGBColorSpace);
  return solarCells;
}

/** Gold foil, two wings of solar cells and a dish: a satellite a child knows. */
export function createSatellite() {
  const foil = new THREE.MeshStandardMaterial({
    color: 0xd9a03a,
    roughness: 0.34,
    metalness: 0.75,
    flatShading: true,
  });
  const white = new THREE.MeshStandardMaterial({
    color: 0xf2f4f8,
    roughness: 0.5,
    metalness: 0.1,
    side: THREE.DoubleSide,
  });
  const metal = new THREE.MeshStandardMaterial({ color: 0xb8c0cc, roughness: 0.4, metalness: 0.8 });
  const cells = new THREE.MeshStandardMaterial({
    map: paintSolarCells(),
    roughness: 0.28,
    metalness: 0.35,
  });

  const body = new THREE.Group();
  const add = (geometry, material, [x, y, z] = [0, 0, 0]) => {
    const part = new THREE.Mesh(geometry, material);
    part.position.set(x, y, z);
    body.add(part);
    return part;
  };
  add(new THREE.CylinderGeometry(0.085, 0.095, 0.24, 8), foil);
  add(new THREE.CylinderGeometry(0.1, 0.1, 0.018, 8), white, [0, 0.125, 0]);
  for (const side of [-1, 1]) {
    const arm = add(new THREE.CylinderGeometry(0.008, 0.008, 0.12, 6), metal, [side * 0.13, 0, 0]);
    arm.rotation.z = Math.PI / 2;
    add(new THREE.BoxGeometry(0.34, 0.17, 0.008), cells, [side * 0.35, 0, 0]);
  }
  const dish = new THREE.SphereGeometry(0.085, 20, 10, 0, Math.PI * 2, 0, Math.PI / 2.6);
  add(dish, white, [0, 0.2, 0]).rotation.x = Math.PI;
  add(new THREE.CylinderGeometry(0.005, 0.005, 0.09, 5), metal, [0, 0.19, 0]);
  // The outer group always turns the same side to its planet. A quarter of the way
  // round, the wings can be seen from everywhere.
  body.rotation.set(0.5, Math.PI / 4, 0);

  const satellite = new THREE.Group();
  satellite.add(body);
  return satellite;
}

function fivePointedStar() {
  if (starShape) return starShape;
  const outline = new THREE.Shape();
  for (let point = 0; point < 10; point += 1) {
    const angle = (point * Math.PI) / 5 + Math.PI / 2;
    const reach = point % 2 ? 0.5 : 1;
    const [x, y] = [Math.cos(angle) * reach, Math.sin(angle) * reach];
    if (point === 0) outline.moveTo(x, y);
    else outline.lineTo(x, y);
  }
  outline.closePath();
  starShape = new THREE.ExtrudeGeometry(outline, {
    depth: 0.16,
    bevelThickness: 0.2,
    bevelSize: 0.16,
    bevelSegments: 5,
    steps: 1,
  });
  starShape.center();
  return shared(starShape);
}

const STARS = Object.freeze([
  { at: [-0.2, 0.05, 0], size: 0.13, color: 0xffd451, roll: 0.2 },
  { at: [0.17, 0.17, 0.05], size: 0.095, color: 0xffc23d, roll: -0.35 },
  { at: [0.09, -0.17, -0.03], size: 0.085, color: 0xffdf7a, roll: 0.5 },
  { at: [-0.04, 0.29, 0.02], size: 0.07, color: 0xffb83a, roll: -0.1 },
]);

/** Four soft golden stars that keep together. */
export function createStars() {
  const group = new THREE.Group();
  STARS.forEach(({ at, size, color, roll }) => {
    const star = new THREE.Mesh(
      fivePointedStar(),
      new THREE.MeshStandardMaterial({
        color,
        emissive: color,
        emissiveIntensity: 0.28,
        roughness: 0.42,
        metalness: 0.05,
      }),
    );
    star.position.set(...at);
    star.scale.setScalar(size);
    star.rotation.set(0.12, 0.35, roll);
    group.add(star);
  });
  return group;
}

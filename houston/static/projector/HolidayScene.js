/**
 * Floating holiday decorations around the gallery.
 *
 * The kids' planets stay the hero: every piece sits outside the outer orbit,
 * never on a drawing, and never over the caption. Calm sky keeps every piece
 * visible and only slows the motion.
 */
import * as THREE from 'three';

import {
  createHolidayFigure,
  holidayGeometry,
  holidayInstanceColor,
  holidayMaterial,
} from './HolidayModels.js';
import { holidaySceneFor } from './HolidayRegistry.js';
import { wallPrefersCalmMotion } from './MotionPolicy.js';
import { normalizeTheme } from './ThemeRegistry.js';

const BANDS = Object.freeze({
  near: { radius: [16.6, 18.6], height: 2.8 },
  halo: { radius: [18.4, 21.4], height: 4.0 },
  sky: { radius: [17.2, 22.2], height: 6.4 },
});

const FIGURE_KINDS = new Set(['bunny', 'bat']);
const FLAT_KINDS = new Set([
  'maple-leaf',
  'fleur-de-lis',
  'heart',
  'poppy',
  'petal',
  'snowflake',
  'ribbon',
]);
const VIEWER = new THREE.Vector3(0, 9, 33);

function seeded(index, salt) {
  const value = Math.sin(index * 12.9898 + salt * 78.233) * 43758.5453;
  return value - Math.floor(value);
}

function place(index, count, bandName) {
  const band = BANDS[bandName] || BANDS.halo;
  const angle = (index / Math.max(1, count)) * Math.PI * 2 + seeded(index, 1) * 0.35;
  const radius = band.radius[0] + seeded(index, 2) * (band.radius[1] - band.radius[0]);
  const y = (seeded(index, 3) - 0.5) * band.height * 2;
  // Keep pieces in the far sky so they never sit between the camera and a drawing.
  let z = Math.sin(angle) * radius;
  if (z > 1.5) z = -Math.abs(z) - 2.5;
  return {
    x: Math.cos(angle) * radius,
    y,
    z,
    phase: seeded(index, 4) * Math.PI * 2,
    spin: 0.15 + seeded(index, 5) * 0.35,
  };
}

function disposeGroup(group) {
  if (!group) return;
  group.parent?.remove(group);
  group.traverse((child) => {
    if (child.isInstancedMesh) {
      child.geometry = null;
      child.material = null;
    }
  });
}

export class HolidayScene {
  constructor(scene) {
    this.scene = scene;
    this.group = null;
    this.theme = 'default';
    this.calm = true;
    this.ambient = true;
    this.records = [];
    this.matrix = new THREE.Matrix4();
    this.position = new THREE.Vector3();
    this.quaternion = new THREE.Quaternion();
    this.scale = new THREE.Vector3();
    this.euler = new THREE.Euler();
    this.dummy = new THREE.Object3D();
  }

  applyBehavior(behavior) {
    const theme = normalizeTheme(behavior?.theme);
    const ambient = behavior?.ambient_effects !== false;
    const calm = wallPrefersCalmMotion(behavior);
    if (theme === this.theme && ambient === this.ambient && this.group) {
      this.calm = calm;
      return;
    }
    this.theme = theme;
    this.ambient = ambient;
    this.calm = calm;
    this.rebuild();
  }

  rebuild() {
    disposeGroup(this.group);
    this.group = null;
    this.records = [];
    const recipe = holidaySceneFor(this.theme);
    if (!this.ambient || !recipe.decorations.length) return;

    this.group = new THREE.Group();
    this.group.userData.kidsGalaxyHolidayScene = true;
    this.group.userData.kidsGalaxyHolidayTheme = this.theme;
    this.group.userData.kidsGalaxyHolidaySignature = recipe.signature;
    this.group.userData.kidsGalaxyHolidayKinds = [...recipe.kinds];

    recipe.decorations.forEach((entry) => {
      if (FIGURE_KINDS.has(entry.kind)) this.addFigures(entry);
      else this.addInstances(entry);
    });
    this.scene.add(this.group);
  }

  addInstances(entry) {
    const mesh = new THREE.InstancedMesh(
      holidayGeometry(entry.kind),
      holidayMaterial(entry.kind),
      entry.count,
    );
    mesh.castShadow = false;
    mesh.receiveShadow = false;
    mesh.frustumCulled = false;
    mesh.userData.kidsGalaxyHolidayKind = entry.kind;
    mesh.userData.kidsGalaxyHolidayCount = entry.count;
    mesh.userData.kidsGalaxyHolidayFlat = FLAT_KINDS.has(entry.kind);
    const places = [];
    for (let index = 0; index < entry.count; index += 1) {
      const spot = place(index, entry.count, entry.band);
      places.push(spot);
      this.writeMatrix(spot, entry.scale, 0, 0, FLAT_KINDS.has(entry.kind));
      mesh.setMatrixAt(index, this.matrix);
      const color = holidayInstanceColor(entry.kind, index);
      if (color) mesh.setColorAt(index, color);
    }
    mesh.instanceMatrix.needsUpdate = true;
    if (mesh.instanceColor) mesh.instanceColor.needsUpdate = true;
    this.group.add(mesh);
    this.records.push({ mesh, places, motion: entry.motion, scale: entry.scale, figure: false });
    if (entry.kind === 'poppy') this.addPoppyHearts(entry, places);
  }

  addPoppyHearts(entry, places) {
    const mesh = new THREE.InstancedMesh(
      holidayGeometry('poppy-heart'),
      holidayMaterial('poppy-heart'),
      entry.count,
    );
    mesh.castShadow = false;
    mesh.receiveShadow = false;
    mesh.frustumCulled = false;
    mesh.userData.kidsGalaxyHolidayKind = 'poppy';
    mesh.userData.kidsGalaxyHolidayFlat = true;
    places.forEach((spot, index) => {
      this.writeMatrix({ ...spot, z: spot.z + 0.06 }, entry.scale * 0.92, 0, 0, true);
      mesh.setMatrixAt(index, this.matrix);
    });
    mesh.instanceMatrix.needsUpdate = true;
    this.group.add(mesh);
    this.records.push({
      mesh,
      places: places.map((spot) => ({ ...spot, z: spot.z + 0.06 })),
      motion: entry.motion,
      scale: entry.scale * 0.92,
      figure: false,
    });
  }

  addFigures(entry) {
    const places = [];
    for (let index = 0; index < entry.count; index += 1) {
      const figure = createHolidayFigure(entry.kind);
      const spot = place(index + 17, entry.count, entry.band);
      figure.scale.setScalar(entry.scale);
      figure.position.set(spot.x, spot.y, spot.z);
      figure.userData.kidsGalaxyHolidayKind = entry.kind;
      this.group.add(figure);
      places.push({ figure, spot });
    }
    this.records.push({
      mesh: null,
      places,
      motion: entry.motion,
      scale: entry.scale,
      figure: true,
      kind: entry.kind,
    });
  }

  writeMatrix(spot, scale, t, extraY, flat = false) {
    this.position.set(spot.x, spot.y + extraY, spot.z);
    if (flat) {
      this.dummy.position.copy(this.position);
      this.dummy.lookAt(VIEWER);
      this.dummy.rotateZ(Math.sin(t * 0.4 + spot.phase) * 0.18);
      this.quaternion.copy(this.dummy.quaternion);
    } else {
      this.euler.set(0.15, t * spot.spin, 0.08);
      this.quaternion.setFromEuler(this.euler);
    }
    this.scale.setScalar(scale);
    this.matrix.compose(this.position, this.quaternion, this.scale);
  }

  motionOffset(motion, t, phase) {
    const pace = this.calm ? 0.28 : 1;
    const time = t * pace;
    if (motion === 'hop') return Math.abs(Math.sin(time * 1.4 + phase)) * 0.55;
    if (motion === 'bob') return Math.sin(time * 1.1 + phase) * 0.28;
    if (motion === 'sway') return Math.sin(time * 0.7 + phase) * 0.22;
    if (motion === 'fall') return ((time * 0.35 + phase) % 4) * -0.35;
    if (motion === 'rise') return ((time * 0.28 + phase) % 4) * 0.32;
    if (motion === 'swoop') return Math.sin(time * 0.9 + phase) * 0.4;
    if (motion === 'still') return Math.sin(time * 0.18 + phase) * 0.06;
    return Math.sin(time * 0.55 + phase) * 0.24;
  }

  update(t) {
    if (!this.group) return;
    this.records.forEach((record) => {
      if (record.figure) {
        record.places.forEach(({ figure, spot }) => {
          const extraY = this.motionOffset(record.motion, t, spot.phase);
          figure.position.set(spot.x, spot.y + extraY, spot.z);
          figure.rotation.y = t * (this.calm ? 0.08 : 0.22) * spot.spin;
        });
        return;
      }
      record.places.forEach((spot, index) => {
        const extraY = this.motionOffset(record.motion, t, spot.phase);
        this.writeMatrix(
          spot,
          record.scale,
          t * (this.calm ? 0.25 : 1),
          extraY,
          Boolean(record.mesh.userData.kidsGalaxyHolidayFlat),
        );
        record.mesh.setMatrixAt(index, this.matrix);
      });
      record.mesh.instanceMatrix.needsUpdate = true;
    });
  }

  dispose() {
    disposeGroup(this.group);
    this.group = null;
    this.records = [];
  }
}

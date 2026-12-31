import * as THREE from 'three';

import { createMoon, createSatellite, createStars } from './CompanionModels.js';
import {
  applySculptedArtwork,
  createMoldedAccentEdgeMaterial,
  createMoldedAccentMaterial,
  createPolishedFeatureMaterial,
  createPolishedPlanetMaterial,
  POLISHED_SURFACE_PROFILE,
} from './PlanetSurface.js';
import {
  composeApplyTexture,
  composeAstronaut,
  composeCraterDefinitions,
  composeCraterDetails,
  composeCraterShape,
  composeMountainRanges,
  composePlanetGeometry,
  composePlanetRing,
  composePlanetUpdate,
} from './PlanetComposition.js';
import { letGoOfFriend, showFriend } from './FriendShapes.js';
import { faceRingToViewer, RING_OUTER_RADIUS } from './SaturnPlanetRings.js';
import { forgetStrokeReveal } from './StrokeReplay.js';

const VALID_STYLES = new Set(['classic', 'ringed', 'cratered', 'spiky']);
const VALID_COMPANIONS = new Set(['moon', 'stars', 'satellite', 'astronaut']);
const DEFAULT_RING_COLOR = '#d8a6ff';
const DEFAULT_CRATER_COLOR = '#858c98';
const DEFAULT_MOUNTAIN_COLOR = '#8d6e63';
const DEFAULT_LINE_COLOR = '#8fb8ff';

const MOUNTAIN_RANGE_SPECS = [
  [0.8, 0.2, 0.55, 0.68, 0.34, 0.31],
  [-0.7, 0.45, 0.5, 0.52, 0.31, 0.23],
  [0.2, 0.9, -0.35, 0.72, 0.38, 0.34],
  [-0.2, -0.85, 0.48, 0.58, 0.32, 0.27],
  [0.65, -0.48, -0.58, 0.48, 0.28, 0.21],
  [-0.75, -0.2, -0.62, 0.64, 0.36, 0.3],
];

function shiftedColor(color, lightnessDelta, saturationDelta = 0) {
  const result = color?.isColor ? color.clone() : new THREE.Color(color);
  return result.offsetHSL(0, saturationDelta, lightnessDelta);
}

/**
 * Free a material and every texture it holds. Listing slots by name missed the
 * roughnessMap and aoMap the manifest surface uses, leaking two textures on the
 * GPU for every planet that ever left the wall.
 */
function disposeMaterial(material) {
  if (!material) return;
  Object.entries(material).forEach(([key, value]) => {
    // The environment map is one studio texture shared by every planet, and so
    // are the pictures of the moon and of the satellite's wings.
    if (key === 'envMap' || !value?.isTexture || value.userData.kidsGalaxyShared) return;
    value.dispose();
  });
  material.dispose();
}

/** A single kid-created planet and the Three.js resources it owns. */
export class PlanetEntity {
  constructor({ payload, order, gallerySize, scene, animator, celebrate }) {
    this.id = payload.id;
    this.order = order;
    this.timestamp = Number(payload.timestamp) || 0;
    this.scene = scene;
    this.animator = animator;
    this.disposed = false;
    this.reliefMap = null;
    this.accentMask = null;
    this.style = VALID_STYLES.has(payload.style) ? payload.style : 'classic';
    this.ringColor = this.normalizeFeatureColor(payload.ring_color, DEFAULT_RING_COLOR);
    this.craterColor = this.normalizeFeatureColor(payload.crater_color, DEFAULT_CRATER_COLOR);
    this.mountainColor = this.normalizeFeatureColor(
      payload.mountain_color,
      DEFAULT_MOUNTAIN_COLOR,
    );
    this.companionTypes = Array.isArray(payload.companions)
      ? payload.companions.filter((value) => VALID_COMPANIONS.has(value))
      : [];
    this.decorations = [];
    this.companions = [];
    this.surfaceReady = Promise.resolve(false);
    this.drawingManifest = null;
    this.planetRendering = 'classic';
    this.bodyColor = null;
    this.sourcePayload = null;
    this.celebrate = Boolean(celebrate);
    this.strokeReplayComplete = !celebrate;
    // A new planet waits for its moment before its strokes appear.
    this.turnToPaint = new Promise((resolve) => { this.startPainting = resolve; });
    this.atmosphereRim = null;
    this.strokeReveal = null;
    /** The full shape, for a close look and for the printed card. */
    this.fullBody = null;
    /** A light shape for the wide view, where all twenty planets are drawn. */
    this.wideBody = null;
    /** The light shape once more, for the shadow on the ring during a close look. */
    this.shadowBody = null;
    this.sculptedArtworkGroup = null;
    this._themeTerrainFeatures = [];
    this._themeHolidayDecorations = [];
    this._kidsGalaxyVisualTheme = 'default';
    this.a = 0;
    this.e = 0;
    this.i = 0;
    this.n = 0;
    this.spin = 0;
    this.M0 = 0;

    const orbitSlot = Number.isInteger(payload.orbit_slot) ? payload.orbit_slot : null;
    Object.assign(this, animator.orbitParamsFor(payload.id, gallerySize, orbitSlot));

    this.mesh = new THREE.Mesh(this.createPlanetGeometry(), createPolishedPlanetMaterial());
    this.accentEdgeMesh = new THREE.Mesh(
      this.createPlanetGeometry(POLISHED_SURFACE_PROFILE.accentEdgeRadius),
      createMoldedAccentEdgeMaterial(),
    );
    this.accentEdgeMesh.visible = false;
    this.accentEdgeMesh.renderOrder = 1;
    this.accentMesh = new THREE.Mesh(
      this.createPlanetGeometry(POLISHED_SURFACE_PROFILE.accentRadius),
      createMoldedAccentMaterial(),
    );
    this.accentMesh.visible = false;
    this.accentMesh.renderOrder = 2;
    this.mesh.add(this.accentEdgeMesh, this.accentMesh);
    this.mesh.scale.setScalar(celebrate ? 0.01 : 1);
    scene.add(this.mesh);

    if (this.style === 'ringed') this.addPlanetRing();
    if (this.style === 'cratered') this.addCraterDetails();
    if (this.style === 'spiky') this.addMountainRanges();
    this.addSelectedCompanions();

    this.lineColor = this.normalizeFeatureColor(payload.body_color, DEFAULT_LINE_COLOR);
    this.orbitLine = null;
    this.joinOrbitLine();
    // Scale-in waits until the manifest surface is on screen, so a celebrating
    // planet does not finish growing while it is still hidden.
  }

  /** Move to another orbit, for a planet that has to make room for one that was there first. */
  takeOrbit(orbit) {
    Object.assign(this, orbit);
    this.joinOrbitLine();
  }

  joinOrbitLine() {
    const { orbitLines } = this.scene;
    orbitLines.leave(this.orbitLine);
    this.orbitLine = orbitLines.join(this, {
      colour: this.lineColor,
      position: this.mesh.position,
      clear: this.style === 'ringed' ? RING_OUTER_RADIUS : undefined,
    });
  }

  normalizeFeatureColor(value, fallback) {
    return typeof value === 'string' && /^#[0-9a-fA-F]{6}$/.test(value) ? value : fallback;
  }

  createPlanetGeometry(radius = 1.05) {
    return composePlanetGeometry(this, radius);
  }

  craterDefinitions() {
    return composeCraterDefinitions(this);
  }

  applyCraterShape(geometry) {
    composeCraterShape(this, geometry);
  }

  addCraterDetails() {
    composeCraterDetails(this);
  }

  mountainDefinitions() {
    const phase = (this.animator.hashId(this.id) % 628) / 100;
    const rotation = new THREE.Matrix4().makeRotationY(phase);
    return MOUNTAIN_RANGE_SPECS.map(([x, y, z, width, depth, height], index) => ({
      direction: new THREE.Vector3(x, y, z).normalize().applyMatrix4(rotation).normalize(),
      width,
      depth,
      height,
      seed: this.animator.hashId(`${this.id}-mountain-range-${index}`),
    }));
  }

  seededUnit(seed, shift) {
    return ((seed >>> shift) & 0xff) / 255;
  }

  createMountainRangeGeometry(width, depth, height, seed) {
    const xSegments = 8;
    const zSegments = 6;
    const positions = [];
    const colors = [];
    const indices = [];
    const baseColor = new THREE.Color(this.mountainColor);
    const phase = this.seededUnit(seed, 1) * Math.PI * 2;
    const peaks = [
      {
        u: -0.43 + this.seededUnit(seed, 4) * 0.18,
        v: -0.18 + this.seededUnit(seed, 7) * 0.28,
        su: 0.28,
        sv: 0.38,
        strength: 0.78 + this.seededUnit(seed, 10) * 0.22,
      },
      {
        u: 0.24 + this.seededUnit(seed, 12) * 0.2,
        v: -0.08 + this.seededUnit(seed, 15) * 0.3,
        su: 0.34,
        sv: 0.34,
        strength: 0.62 + this.seededUnit(seed, 18) * 0.28,
      },
      {
        u: -0.04 + this.seededUnit(seed, 20) * 0.18,
        v: 0.28 + this.seededUnit(seed, 22) * 0.16,
        su: 0.42,
        sv: 0.3,
        strength: 0.36 + this.seededUnit(seed, 24) * 0.2,
      },
    ];

    const gaussian = (u, v, peak) => {
      const du = (u - peak.u) / peak.su;
      const dv = (v - peak.v) / peak.sv;
      return Math.exp(-(du * du + dv * dv) * 1.65) * peak.strength;
    };

    for (let zIndex = 0; zIndex <= zSegments; zIndex += 1) {
      const v = (zIndex / zSegments) * 2 - 1;
      for (let xIndex = 0; xIndex <= xSegments; xIndex += 1) {
        const u = (xIndex / xSegments) * 2 - 1;
        const x = u * width * 0.5;
        const z = v * depth * 0.5;
        const radialEnvelope = Math.max(0, 1 - u * u) * Math.max(0, 1 - v * v);
        const ridgeCentre = Math.sin(u * Math.PI * 1.15 + phase) * 0.16;
        const ridge = Math.exp(-Math.pow((v - ridgeCentre) / 0.28, 2)) * 0.22;
        const peakHeight = peaks.reduce((sum, peak) => sum + gaussian(u, v, peak), ridge);
        const elevation = height * radialEnvelope * Math.min(1.15, 0.1 + peakHeight);
        const y = elevation - 0.05;
        positions.push(x, y, z);

        const tone = -0.055 + (elevation / Math.max(height, 0.001)) * 0.15;
        const color = shiftedColor(baseColor, tone, -0.025);
        colors.push(color.r, color.g, color.b);
      }
    }

    const row = xSegments + 1;
    for (let zIndex = 0; zIndex < zSegments; zIndex += 1) {
      for (let xIndex = 0; xIndex < xSegments; xIndex += 1) {
        const a = zIndex * row + xIndex;
        const b = a + 1;
        const c = a + row;
        const d = c + 1;
        indices.push(a, c, b, b, c, d);
      }
    }

    const geometry = new THREE.BufferGeometry();
    geometry.setAttribute('position', new THREE.Float32BufferAttribute(positions, 3));
    geometry.setAttribute('color', new THREE.Float32BufferAttribute(colors, 3));
    geometry.setIndex(indices);
    geometry.computeVertexNormals();
    geometry.userData.kidsGalaxyMountainRange = true;
    geometry.userData.width = width;
    geometry.userData.depth = depth;
    geometry.userData.height = height;
    return geometry;
  }

  addMountainRanges() {
    composeMountainRanges(this, () => this.addBaseMountainRanges());
  }

  addBaseMountainRanges() {
    const up = new THREE.Vector3(0, 1, 0);
    this.mountainDefinitions().forEach(({ direction, width, depth, height, seed }) => {
      const material = createPolishedFeatureMaterial(0xffffff, {
        roughness: 0.6,
        clearcoat: 0.11,
      });
      material.vertexColors = true;
      material.needsUpdate = true;

      const range = new THREE.Mesh(
        this.createMountainRangeGeometry(width, depth, height, seed),
        material,
      );
      range.position.copy(direction).multiplyScalar(1.015);
      range.quaternion.setFromUnitVectors(up, direction);
      range.rotateY(this.seededUnit(seed, 3) * Math.PI * 2);
      this.mesh.add(range);
    });
  }

  addPlanetRing() {
    composePlanetRing(this);
  }

  addSelectedCompanions() {
    this.companionTypes.forEach((type, index) => {
      const object = this.createCompanion(type);
      if (!object) return;
      const seed = this.animator.hashId(`${this.id}-${type}`);
      const record = {
        type,
        object,
        orbitRadius: 1.65 + index * 0.32 + (seed % 20) / 100,
        speed: 0.32 + ((seed >> 3) % 25) / 100,
        phase: (seed % 628) / 100 + index * 0.7,
        vertical: 0.18 + ((seed >> 5) % 14) / 100,
      };
      this.scene.add(object);
      this.companions.push(record);
    });
  }

  createCompanion(type) {
    switch (type) {
      case 'moon':
        return createMoon();
      case 'stars':
        return createStars();
      case 'satellite':
        return createSatellite();
      case 'astronaut':
        return this.createAstronaut();
      default:
        return null;
    }
  }

  createAstronaut() {
    return composeAstronaut(this);
  }

  update(t, behavior = {}) {
    composePlanetUpdate(this, t, behavior, (time, nextBehavior) =>
      this.updateBase(time, nextBehavior),
    );
  }

  updateBase(t, behavior = {}) {
    const speed = Number(behavior.effective_planet_speed ?? behavior.planet_speed) || 1;
    const animatedTime = t * speed;
    this.mesh.position.copy(this.animator.positionOnOrbit(this, animatedTime));
    this.mesh.rotation.y += this.spin * 0.01 * speed;
    this.orbitLine.angle = this.M0 + this.n * animatedTime;

    this.decorations.forEach((ring) => {
      ring.position.copy(this.mesh.position);
      if (this.scene.viewer) faceRingToViewer(ring, this.scene.viewer);
    });
    this.updateCompanions(t * (Number(behavior.effective_friend_speed) || speed));

    if (behavior.ambient_effects === false) return;
    switch (behavior.theme) {
      case 'halloween':
        this.mesh.position.y += Math.sin(animatedTime * 1.3 + this.M0) * 0.18;
        this.mesh.rotation.z = Math.sin(animatedTime * 0.5 + this.M0) * 0.06;
        break;
      case 'easter':
        this.mesh.position.y += Math.abs(Math.sin(animatedTime * 1.1 + this.M0)) * 0.24;
        this.mesh.rotation.z = 0;
        break;
      case 'christmas':
        this.mesh.position.y += Math.sin(animatedTime * 0.8 + this.M0) * 0.1;
        this.mesh.rotation.z = Math.sin(animatedTime * 0.7 + this.M0) * 0.03;
        break;
      default:
        this.mesh.rotation.z = 0;
    }
  }

  updateCompanions(t) {
    this.companions.forEach((record, index) => {
      const angle = t * record.speed + record.phase;
      const x = this.mesh.position.x + Math.cos(angle) * record.orbitRadius;
      const y = this.mesh.position.y + Math.sin(angle * 1.7) * record.vertical;
      const z = this.mesh.position.z + Math.sin(angle) * record.orbitRadius;
      record.object.position.set(x, y, z);

      if (record.object.userData.kidsGalaxyHolidayFriend) {
        this.lookIntoTheRoom(record, t);
      } else if (record.type === 'moon') {
        record.object.rotation.y += 0.006;
      } else if (record.type === 'stars') {
        const twinkle = 0.8 + Math.sin(t * 4 + index) * 0.2;
        record.object.scale.setScalar(twinkle);
        record.object.rotation.z += 0.004;
      } else if (record.type === 'satellite') {
        record.object.lookAt(this.mesh.position);
        record.object.rotation.z += 0.015;
      } else if (record.type === 'astronaut') {
        record.object.rotation.z = Math.sin(t * 0.8 + record.phase) * 0.32;
        record.object.rotation.y += 0.003;
      }
    });
  }

  /** Whoever came for a holiday always shows the children a face, and swings a little. */
  lookIntoTheRoom({ object, phase }, t) {
    const { viewer } = this.scene;
    const ahead = viewer
      ? Math.atan2(viewer.x - object.position.x, viewer.z - object.position.z)
      : 0;
    object.rotation.set(0, ahead + Math.sin(t * 0.4 + phase) * 0.7, Math.sin(t * 0.8 + phase) * 0.14);
  }

  /** Whether the drawing is on the planet, so that it can be shown. */
  get isFinished() {
    return Boolean(this.mesh.visible && this.mesh.material.userData.kidsGalaxyManifestStrokeSurface);
  }

  /**
   * The body with every stroke in its shape for a close look, the light one from
   * afar. The shadow on the ring always comes from the light one.
   */
  showFullBody(close) {
    if (this.disposed || !this.wideBody) return;
    this.companions.forEach(({ object }) => showFriend(object, close));
    this.mesh.geometry = close ? this.fullBody : this.wideBody;
    if (!this.shadowBody) return;
    this.shadowBody.visible = close;
    this.mesh.castShadow = !close;
  }

  applyTexture(texture) {
    composeApplyTexture(this, texture, (nextTexture) => this.applyBaseTexture(nextTexture));
  }

  applyBaseTexture(texture) {
    if (this.disposed) {
      texture.dispose();
      return;
    }

    const artwork = applySculptedArtwork(
      this.mesh.material,
      this.accentEdgeMesh.material,
      this.accentMesh.material,
      texture,
      this.scene.renderer,
    );
    this.reliefMap = artwork?.mask || null;
    this.accentMask = artwork?.mask || null;
    const hasAccents = Boolean(artwork && artwork.componentCells > 0);
    this.accentEdgeMesh.visible = hasAccents;
    this.accentMesh.visible = hasAccents;
  }

  disposeObject(object) {
    this.scene.remove(object);
    object.traverse((child) => {
      letGoOfFriend(child);
      if (child.geometry && !child.geometry.userData.kidsGalaxyShared) child.geometry.dispose();
      if (!child.material) return;
      const materials = Array.isArray(child.material) ? child.material : [child.material];
      materials.forEach((material) => {
        disposeMaterial(material);
      });
    });
  }

  dispose() {
    if (this.disposed) return;
    this.disposed = true;
    this.disposeObject(this.mesh);
    // Materials and geometry that later stages replaced while building this
    // planet. See retire() in ManifestStrokeSurface.js.
    (this.retiredResources || []).forEach((resource) => {
      if (resource?.isMaterial) disposeMaterial(resource);
      else resource?.dispose?.();
    });
    this.retiredResources = [];
    this.atmosphereRim = null;
    forgetStrokeReveal(this);
    // The mesh frees the one it shows; the other is freed here.
    this.fullBody?.dispose();
    this.wideBody?.dispose();
    this.fullBody = null;
    this.wideBody = null;
    this.reliefMap = null;
    this.accentMask = null;
    this.decorations.forEach((object) => this.disposeObject(object));
    this.companions.forEach(({ object }) => this.disposeObject(object));
    this.scene.orbitLines.leave(this.orbitLine);
  }
}

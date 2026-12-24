import * as THREE from 'three';

const DEFAULT_MU = 40;
export const INNER_ORBIT = 8.0;
export const LANE_SPACING = 4.6;
export const RING_CLEARANCE = 4.5;

/** Orbit math and entry animation, independent from loading and scene ownership. */
export class PlanetAnimator {
  constructor(mu = DEFAULT_MU) {
    this.mu = mu;
    this.scratch = new THREE.Vector3();
  }

  meanMotion(a) {
    return Math.sqrt(this.mu / (a * a * a));
  }

  solveKepler(M, e) {
    let E = M;
    for (let k = 0; k < 8; k++) {
      E -= (E - e * Math.sin(E) - M) / (1 - e * Math.cos(E));
    }
    return E;
  }

  positionOnOrbit(params, t) {
    // The gallery is decorative rather than an astronomy simulation. Keep the
    // visible paths around the sun geometrically clean and reserve organic
    // wobble for the physical ring attached to a ringed kid planet.
    const angle = params.M0 + params.n * t;
    const xOrb = params.a * Math.cos(angle);
    const yOrb = params.a * Math.sin(angle);
    return this.scratch.set(
      xOrb,
      yOrb * Math.sin(params.i),
      yOrb * Math.cos(params.i),
    );
  }

  /** FNV-1a. Small, dependency-free, and stable across reloads. */
  hashId(id) {
    let h = 2166136261;
    for (let i = 0; i < id.length; i++) {
      h ^= id.charCodeAt(i);
      h = Math.imul(h, 16777619);
    }
    return h >>> 0;
  }

  preferredSlot(id, gallerySize) {
    return this.hashId(id) % gallerySize;
  }

  /**
   * Pick a free lane for a planet. Prefer the hashed slot so a reload of the
   * same gallery keeps the same sky; probe forward only when that lane is taken.
   */
  assignSlot(id, occupiedSlots, gallerySize) {
    let slot = this.preferredSlot(id, gallerySize);
    for (let step = 0; step < gallerySize; step += 1) {
      if (!occupiedSlots.has(slot)) return slot;
      slot = (slot + 1) % gallerySize;
    }
    return this.preferredSlot(id, gallerySize);
  }

  /** Derive an orbit from a stable lane, never from arrival order. */
  orbitParamsFor(id, gallerySize, orbitSlot = null) {
    const h = this.hashId(id);
    const slot = Number.isInteger(orbitSlot) ? orbitSlot : h % gallerySize;
    const a = INNER_ORBIT + slot * LANE_SPACING;
    const i = (((h >>> 8) % 5) - 2) * 0.08;
    return {
      a,
      e: 0,
      i,
      slot,
      n: this.meanMotion(a),
      M0: ((h >>> 12) % 628) / 100,
      spin: 0.4 + ((h >>> 20) % 30) / 100,
    };
  }

  scaleIn(mesh) {
    const start = performance.now();
    const duration = 1000;

    const tick = (now) => {
      const t = Math.min(1, (now - start) / duration);
      const c1 = 1.70158;
      const c3 = c1 + 1;
      const eased = 1 + c3 * Math.pow(t - 1, 3) + c1 * Math.pow(t - 1, 2);
      mesh.scale.setScalar(Math.max(0.01, eased));
      if (t < 1) requestAnimationFrame(tick);
      else mesh.scale.setScalar(1);
    };

    requestAnimationFrame(tick);
  }
}

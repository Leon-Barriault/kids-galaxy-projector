import * as THREE from 'three';

const DEFAULT_MU = 14;
const TURN = Math.PI * 2;

/**
 * Three shared orbits. A planet keeps the place its slot gives it, and planets on
 * one orbit turn together, so they keep their distance for as long as they stay.
 *
 * With one orbit per planet the outer ones were off the wall for half of each
 * turn, and every planet was tiny. check_orbit_lanes.mjs holds the promises:
 * nothing touches, nothing leaves the wall, nothing gets too small.
 */
export const ORBITS = Object.freeze([
  Object.freeze({ radius: 4.9, places: 3, inclination: 0.1, turn: 0.55 }),
  Object.freeze({ radius: 9.4, places: 4, inclination: -0.07, turn: 1.25 }),
  Object.freeze({ radius: 13.9, places: 5, inclination: 0.05, turn: 0.2 }),
]);

/** Every slot of the gallery, one after the other: which orbit, and where on it. */
const PLACES = Object.freeze(
  ORBITS.flatMap((orbit) =>
    Array.from({ length: orbit.places }, (_, place) =>
      Object.freeze({ orbit, angle: orbit.turn + (place / orbit.places) * TURN }),
    ),
  ),
);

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
   * Pick a free place for a planet. Prefer the hashed slot so a reload of the
   * same gallery keeps the same sky; probe forward only when it is taken.
   */
  assignSlot(id, occupiedSlots, gallerySize) {
    let slot = this.preferredSlot(id, gallerySize);
    for (let step = 0; step < gallerySize; step += 1) {
      if (!occupiedSlots.has(slot)) return slot;
      slot = (slot + 1) % gallerySize;
    }
    return this.preferredSlot(id, gallerySize);
  }

  /** Derive an orbit from a stable slot, never from arrival order. */
  orbitParamsFor(id, gallerySize, orbitSlot = null) {
    const h = this.hashId(id);
    const slot = Number.isInteger(orbitSlot) ? orbitSlot : h % gallerySize;
    const { orbit, angle } = PLACES[slot % PLACES.length];
    return {
      a: orbit.radius,
      e: 0,
      i: orbit.inclination,
      slot,
      n: this.meanMotion(orbit.radius),
      M0: angle,
      spin: 0.4 + ((h >>> 20) % 30) / 100,
    };
  }

  scaleIn(mesh) {
    const start = performance.now();
    const duration = 1400;

    const tick = (now) => {
      const t = Math.min(1, (now - start) / duration);
      const eased = 1 - Math.pow(1 - t, 3);
      mesh.scale.setScalar(Math.max(0.01, eased));
      if (t < 1) requestAnimationFrame(tick);
      else mesh.scale.setScalar(1);
    };

    requestAnimationFrame(tick);
  }
}

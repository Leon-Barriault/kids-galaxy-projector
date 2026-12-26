import * as THREE from 'three';

const TRAVEL_SECONDS = 3.4;
const STAY_SECONDS = { arrival: 6.5, tour: 7 };
const TOUR_EVERY_SECONDS = 32;
const DISTANCE = 5.4;
const UP = new THREE.Vector3(0, 1, 0);

const ease = (x) => x * x * x * (x * (x * 6 - 15) + 10);

/**
 * The camera leaves the wide view, glides to one planet, stays, and glides back.
 * A new planet is visited as it arrives; after that each planet has its turn, so
 * every child sees the drawing as big as the wall allows.
 */
export class PlanetVisit {
  constructor({ camera, planets, celebration, reducedMotion = () => false }) {
    this.wide = camera;
    this.shot = camera.clone();
    this.planets = planets;
    this.celebration = celebration;
    this.reducedMotion = reducedMotion;
    this.queue = [];
    this.current = null;
    this.visited = new Set();
    this.restUntil = null;
    this.look = new THREE.Vector3();
    this.eye = new THREE.Vector3();
    this.target = new THREE.Vector3();
  }

  welcome(entity) {
    if (this.reducedMotion()) return;
    this.visited.add(entity.id);
    this.queue = this.queue.concat({ entity, kind: 'arrival' }).slice(-3);
  }

  nextOnTour() {
    const all = [...this.planets.values()].filter((entity) => entity.mesh.visible && !entity.disposed);
    if (all.length < 2 || this.reducedMotion()) return null;
    let waiting = all.filter((entity) => !this.visited.has(entity.id));
    if (!waiting.length) {
      this.visited.clear();
      waiting = all;
    }
    const entity = waiting[0];
    this.visited.add(entity.id);
    return { entity, kind: 'tour' };
  }

  /** How far along the way to the planet the camera is, 0 to 1. */
  progress(t) {
    const { startedAt, kind, leftAt } = this.current;
    const arrive = Math.min(1, (t - startedAt) / TRAVEL_SECONDS);
    if (leftAt === null && t - startedAt >= TRAVEL_SECONDS + STAY_SECONDS[kind]) this.current.leftAt = t;
    if (this.current.leftAt === null) return ease(arrive);
    return ease(Math.max(0, 1 - (t - this.current.leftAt) / TRAVEL_SECONDS));
  }

  /** The full mesh for a close look, the lighter one for the wide view. */
  showDetail(entity, close) {
    if (entity.disposed || !entity.wideGeometry) return;
    entity.mesh.geometry = close ? entity.closeGeometry : entity.wideGeometry;
  }

  /**
   * Turn the drawn side towards the camera, then sway gently: a planet that
   * keeps spinning would show its back for half of the visit.
   */
  turnToVisitor(entity, planet, t, k) {
    const facing = Math.atan2(this.eye.x - planet.x, this.eye.z - planet.z);
    const wanted = facing + Math.sin((t - this.current.startedAt) * 0.42 - 1.6) * 0.42;
    if (this.current.kind === 'arrival' && this.current.turnedFrom === undefined) entity.mesh.rotation.y = wanted;
    this.current.turnedFrom ??= entity.mesh.rotation.y;
    if (this.current.leftAt !== null) return;
    const from = this.current.turnedFrom;
    const way = Math.atan2(Math.sin(wanted - from), Math.cos(wanted - from));
    entity.mesh.rotation.y = from + way * Math.min(1, k * 1.15);
  }

  update(t) {
    this.restUntil ??= t + TOUR_EVERY_SECONDS;
    if (!this.current) {
      const next = this.queue.shift() ?? (t >= this.restUntil ? this.nextOnTour() : null);
      if (next) {
        this.current = { ...next, startedAt: t, leftAt: null };
        this.showDetail(next.entity, true);
        if (next.kind === 'tour') this.celebration?.showVisit(next.entity.sourcePayload?.name);
      }
    }
    this.shot.copy(this.wide);
    if (!this.current) return this.shot;

    if (this.current.entity.disposed && this.current.leftAt === null) this.current.leftAt = t;
    const k = this.progress(t);
    // The paths on its own orbit would cross the drawing in a close view.
    for (const other of this.planets.values()) {
      const path = other.a === this.current.entity.a ? other.ring?.material.uniforms : null;
      if (path?.uShown) path.uShown.value = 1 - Math.min(1, k * 1.6);
    }
    if (k <= 0 && this.current.leftAt !== null) {
      if (this.current.kind === 'tour') this.celebration?.showVisit(null);
      this.showDetail(this.current.entity, false);
      this.current = null;
      this.restUntil = t + TOUR_EVERY_SECONDS;
      return this.shot;
    }
    const planet = this.current.entity.mesh.position;
    // From the sunlit side, a little above, with the planet right of the words.
    const sunward = planet.clone().setY(0).normalize().negate();
    const side = new THREE.Vector3().crossVectors(UP, sunward);
    this.eye.copy(planet).addScaledVector(side, DISTANCE * 0.9).addScaledVector(sunward, DISTANCE * 0.3).addScaledVector(UP, DISTANCE * 0.24);
    this.turnToVisitor(this.current.entity, planet, t, k);
    // A planet that has just arrived gets its surface while the camera travels.
    this.showDetail(this.current.entity, true);
    const right = new THREE.Vector3().subVectors(planet, this.eye).cross(UP).normalize();
    this.target.copy(planet).addScaledVector(right, -DISTANCE * 0.2);
    this.look.set(0, -0.9, 0).lerp(this.target, k);
    this.shot.position.lerpVectors(this.wide.position, this.eye, k);
    this.shot.position.y += Math.sin(Math.PI * k) * 2.2;
    this.shot.lookAt(this.look);
    this.shot.updateMatrixWorld();
    return this.shot;
  }
}

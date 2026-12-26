/**
 * Whose turn it is to be visited by the camera, and how near the camera is.
 *
 * A new planet is welcomed as soon as the camera is free. When nobody arrives,
 * every planet has its turn, so each child sees the drawing as large as the wall.
 * This file knows names and seconds, nothing else; PlanetVisits.js moves the
 * camera.
 */

/** The way to a planet takes this long, and so does the way back. */
export const TRAVEL_SECONDS = 4;
/** A new planet is painted in the first half of its stay. */
export const STAY_SECONDS = Object.freeze({ arrival: 6, tour: 7 });
/** The whole galaxy, between two turns of the tour. */
export const REST_SECONDS = 32;
/** With the planet that is being visited, the last one waits less than a minute. */
export const MOST_WAITING = 3;
/** How long the camera waits near a planet whose surface is not finished. */
const PATIENCE_SECONDS = 10;

/** Starts and stops without a jolt. */
const ease = (x) => x * x * x * (x * (x * 6 - 15) + 10);

/**
 * @typedef {{ id: string, kind: 'arrival' | 'tour' }} Visit
 * @typedef {object} VisitHooks
 * @property {(visit: Visit) => void} onStart the camera leaves the wide view
 * @property {(visit: Visit) => void} onNear it is there, and the planet is finished
 * @property {(visit: Visit) => void} onLeave the camera turns back
 * @property {(visit: Visit) => void} onEnd it is back in the wide view
 * @property {(id: string) => void} onMissed a new planet will not get its visit
 */

export class VisitPlan {
  /** @param {VisitHooks} hooks */
  constructor(hooks) {
    this.hooks = hooks;
    /** New planets the camera still has to welcome, first come first served. */
    this.waiting = [];
    /** Who had a turn since everybody had one. */
    this.visited = new Set();
    this.current = null;
    /** How far along the way the camera is: 0 in the wide view, 1 near. */
    this.way = 0;
    this.rested = 0;
  }

  /** The same way, for the eye: it starts and stops softly. */
  get closeness() {
    return ease(this.way);
  }

  /**
   * A planet has just arrived.
   *
   * @param {string} id
   * @returns {boolean} whether the camera will come; otherwise its turn is next
   */
  welcome(id) {
    if (this.waiting.length >= MOST_WAITING) return false;
    this.waiting.push(id);
    this.visited.add(id);
    return true;
  }

  /**
   * @param {number} seconds since the last call
   * @param {{ allowed: boolean, present: { has: (id: string) => boolean, keys: () => Iterable<string> },
   *   isReady: (id: string) => boolean }} wall
   */
  advance(seconds, { allowed, present, isReady }) {
    if (!allowed) this.waiting.splice(0).forEach((id) => this.hooks.onMissed(id));
    this.waiting = this.waiting.filter((id) => present.has(id));

    if (!this.current) {
      this.rested += seconds;
      const next = allowed ? this.next(present, isReady) : null;
      if (!next) return;
      this.current = { ...next, near: false, stayed: 0, patience: PATIENCE_SECONDS, leaving: false };
      this.hooks.onStart(this.current);
    }

    const visit = this.current;
    if (!visit.leaving && this.isOver(visit, { allowed, present })) this.leave(visit, present);
    const step = seconds / TRAVEL_SECONDS;
    this.way = Math.min(1, Math.max(0, this.way + (visit.leaving ? -step : step)));

    if (visit.leaving) {
      if (this.way > 0) return;
      this.current = null;
      this.rested = 0;
      this.hooks.onEnd(visit);
    } else if (this.way === 1) {
      this.stay(visit, seconds, isReady(visit.id));
    }
  }

  isOver(visit, { allowed, present }) {
    if (!allowed || !present.has(visit.id)) return true;
    if (visit.kind === 'tour' && this.waiting.length > 0) return true;
    return visit.patience <= 0 || visit.stayed >= STAY_SECONDS[visit.kind];
  }

  leave(visit, present) {
    visit.leaving = true;
    this.hooks.onLeave(visit);
    if (visit.kind === 'arrival' && !visit.near && present.has(visit.id)) this.hooks.onMissed(visit.id);
  }

  stay(visit, seconds, ready) {
    if (!ready) {
      visit.patience -= seconds;
      return;
    }
    if (!visit.near) {
      visit.near = true;
      this.hooks.onNear(visit);
    }
    visit.stayed += seconds;
  }

  /** @returns {Visit | null} */
  next(present, isReady) {
    if (this.waiting.length) return { id: this.waiting.shift(), kind: 'arrival' };
    if (this.rested < REST_SECONDS) return null;
    for (const id of this.visited) {
      if (!present.has(id)) this.visited.delete(id);
    }
    const ready = [...present.keys()].filter(isReady);
    if (!ready.length) return null;
    let id = ready.find((candidate) => !this.visited.has(candidate));
    if (!id) {
      this.visited.clear();
      [id] = ready;
    }
    this.visited.add(id);
    return { id, kind: 'tour' };
  }
}

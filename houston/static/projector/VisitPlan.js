/**
 * Whose turn it is to be visited by the camera, and how near the camera is.
 *
 * A new planet is welcomed at once: a visit that is only part of the tour ends for
 * it. When nobody arrives, every planet has its turn, so each child sees the drawing
 * as large as the wall. This file knows names and seconds, nothing else;
 * PlanetVisits.js moves the camera.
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
/** The way back is this much faster while a new planet waits. */
const HURRY = 1.6;
/** From flying on to flying back, when the camera turns round on its way. */
const TURN_ROUND_SECONDS = 1;

/** Starts and stops without a jolt. */
const ease = (x) => x * x * x * (x * (x * 6 - 15) + 10);

/** From one value towards another, but not further than one step. */
const towards = (from, to, step) => from + Math.max(-step, Math.min(step, to - from));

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
    /** 1 is on the way there at full speed, -1 on the way back. */
    this.pace = 0;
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
    return true;
  }

  /**
   * @param {number} seconds since the last call
   * @param {{ allowed: boolean, touring: boolean,
   *   present: { has: (id: string) => boolean, keys: () => Iterable<string> },
   *   isReady: (id: string) => boolean }} wall whether the camera may leave the wide
   *   view at all, and whether it may when nobody arrives
   */
  advance(seconds, { allowed, touring, present, isReady }) {
    if (!allowed) this.waiting.splice(0).forEach((id) => this.hooks.onMissed(id));
    this.waiting = this.waiting.filter((id) => present.has(id));

    if (!this.current) {
      this.rested += seconds;
      const next = allowed ? this.next(touring, present, isReady) : null;
      if (!next) return;
      this.current = { ...next, near: false, stayed: 0, patience: PATIENCE_SECONDS, leaving: false };
      this.hooks.onStart(this.current);
    }

    const visit = this.current;
    if (!visit.leaving && this.isOver(visit, { allowed, touring, present })) this.leave(visit, present);
    this.travel(seconds, visit.leaving ? (this.waiting.length ? -HURRY : -1) : 1);

    if (visit.leaving) {
      if (this.way > 0) return;
      this.current = null;
      this.rested = 0;
      this.hooks.onEnd(visit);
    } else if (this.way === 1) {
      this.stay(visit, seconds, isReady(visit.id));
    }
  }

  /** The pace changes little by little, so the camera can turn round anywhere. */
  travel(seconds, pace) {
    this.pace = towards(this.pace, pace, (2 * seconds) / TURN_ROUND_SECONDS);
    this.way = Math.min(1, Math.max(0, this.way + (this.pace * seconds) / TRAVEL_SECONDS));
    if (this.way === 0 || this.way === 1) this.pace = 0;
  }

  isOver(visit, { allowed, touring, present }) {
    if (!allowed || !present.has(visit.id)) return true;
    if (visit.kind === 'tour' && (!touring || this.waiting.length > 0)) return true;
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
      this.visited.add(visit.id);
      this.hooks.onNear(visit);
    }
    visit.stayed += seconds;
  }

  /** @returns {Visit | null} */
  next(touring, present, isReady) {
    if (this.waiting.length) return { id: this.waiting.shift(), kind: 'arrival' };
    return touring && this.rested >= REST_SECONDS ? this.tour(present, isReady) : null;
  }

  /**
   * The newest planet that had no turn yet, so whoever missed the welcome is next.
   *
   * @returns {Visit | null}
   */
  tour(present, isReady) {
    for (const id of this.visited) {
      if (!present.has(id)) this.visited.delete(id);
    }
    const ready = [...present.keys()].filter(isReady).reverse();
    if (!ready.length) return null;
    let id = ready.find((candidate) => !this.visited.has(candidate));
    if (!id) {
      this.visited.clear();
      [id] = ready;
    }
    return { id, kind: 'tour' };
  }
}

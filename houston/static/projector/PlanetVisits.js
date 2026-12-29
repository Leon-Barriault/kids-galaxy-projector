import * as THREE from 'three';

import { VisitPlan } from './VisitPlan.js';

/** Near enough for a planet to fill two thirds of the height of the wall. */
const DISTANCE = 5.4;
/** Where the camera stands: beside the planet, towards the sun, a little above. */
const STAND = Object.freeze({ beside: 0.9, sunward: 0.3, above: 0.24 });
/** The planet is right of the middle of the wall, and the words are left of it. */
const ROOM_FOR_WORDS = 0.2;
/** The camera flies in a gentle arc, above what lies between. */
const ARC = 2.2;
/**
 * The body with every stroke in its shape, once the planet is large enough to show
 * it. By then most other planets have left the picture, so the wall has about as much
 * to draw as in the wide view. Earlier it had twice as much, and the flight stuttered.
 */
const SHOW_FULL_BODY_FROM = 0.75;
/** After a picture that came late the camera goes on from where it was, without a jump. */
const LONGEST_STEP_SECONDS = 0.1;
/** A planet that is visited looks slowly from side to side instead of turning away. */
const SWAY = 0.42;
/** Whoever moves the view by hand has it to themselves for this long... */
const HANDS_ON_SECONDS = 60;
/** ...but once they let go, a planet that arrives gets its welcome. */
const LET_GO_SECONDS = 3;
const UP = new THREE.Vector3(0, 1, 0);

/** The shorter way round from one direction to another. */
function turnBetween(from, to) {
  return Math.atan2(Math.sin(to - from), Math.cos(to - from));
}

/**
 * The camera leaves the wide view, glides to one planet, stays, and glides back.
 * VisitPlan.js says whose turn it is; this moves the camera, turns the drawing to
 * the room and finds the words.
 */
export class PlanetVisits {
  /**
   * @param {{ view: import('./CameraController.js').CameraController, planets: Map<string, any>,
   *   celebration: any, behavior: () => any, reducedMotion: () => boolean }} wall
   */
  constructor({ view, planets, celebration, behavior, reducedMotion }) {
    this.view = view;
    this.planets = planets;
    this.celebration = celebration;
    this.behavior = behavior;
    this.reducedMotion = reducedMotion;
    /** The camera of a visit. The one of the wide view stays where people put it. */
    this.camera = view.camera.clone();
    this.guest = null;
    this.departing = false;
    this.swayed = 0;
    this.handsOn = 0;
    this.eye = new THREE.Vector3();
    this.look = new THREE.Vector3();
    this.sunward = new THREE.Vector3();
    this.beside = new THREE.Vector3();
    this.plan = new VisitPlan({
      onStart: (visit) => this.leaveWideView(visit),
      onNear: (visit) => this.meet(visit),
      onLeave: ({ kind }) => this.celebration.finishVisit({ isNews: kind === 'arrival' }),
      onEnd: () => this.release(),
      onMissed: (id) => this.welcomeFromAfar(id),
    });
    view.onMovedByHand(() => { this.handsOn = HANDS_ON_SECONDS; });
  }

  /** Whether the camera may leave the wide view for a new planet. */
  get allowed() {
    const handsOff = this.handsOn <= HANDS_ON_SECONDS - LET_GO_SECONDS;
    return this.behavior()?.planet_visits !== false && handsOff && !this.reducedMotion();
  }

  /** A new planet has arrived. */
  welcome(entity) {
    if (!this.allowed || !this.plan.welcome(entity.id)) this.welcomeFromAfar(entity.id);
  }

  /**
   * Somebody asked for something in the wide view. The camera comes back, and the tour
   * waits as if the view had been moved by hand. A new planet still gets its welcome.
   */
  stayWide() {
    this.handsOn = Math.max(this.handsOn, HANDS_ON_SECONDS - LET_GO_SECONDS);
  }

  /** The words and the painting, without the camera. */
  welcomeFromAfar(id) {
    const entity = this.planets.get(id);
    if (!entity) return;
    this.celebration.show(entity.sourcePayload);
    entity.startPainting();
  }

  leaveWideView({ id, kind }) {
    this.departing = true;
    this.swayed = 0;
    const { name } = this.planets.get(id).sourcePayload;
    this.celebration.startVisit(kind === 'tour' ? name : '');
  }

  meet({ id, kind }) {
    if (kind !== 'arrival') return;
    const entity = this.planets.get(id);
    this.celebration.welcomeNear(entity.sourcePayload);
    entity.startPainting();
  }

  release() {
    this.guest?.showFullBody(false);
    this.guest = null;
  }

  /**
   * @param {number} sinceLastPicture in seconds
   * @returns {any} the camera to draw this picture with
   */
  update(sinceLastPicture) {
    const seconds = Math.min(sinceLastPicture, LONGEST_STEP_SECONDS);
    this.handsOn = Math.max(0, this.handsOn - seconds);
    this.plan.advance(seconds, {
      allowed: this.allowed,
      touring: this.handsOn <= 0,
      present: this.planets,
      isReady: (id) => this.planets.get(id).isFinished,
    });
    const visit = this.plan.current;
    if (!visit) return this.view.camera;

    // A planet that is taken away during its visit stays the point to look at.
    this.follow(this.planets.get(visit.id) ?? this.guest);
    this.swayed += seconds;
    const { closeness } = this.plan;
    if (!visit.leaving) this.turnToRoom(closeness);
    // The very first picture shows the full body too: the graphics card takes it over
    // while the camera still stands, and not in full flight.
    this.guest.showFullBody(this.departing || closeness > SHOW_FULL_BODY_FROM);
    this.departing = false;
    return this.moveCamera(closeness);
  }

  follow(entity) {
    if (entity === this.guest) return;
    this.guest?.showFullBody(false);
    this.guest = entity;
    this.turnedFrom = entity.mesh.rotation.y;
  }

  /** Stand on the sunny side, with the planet right of the words. */
  placeCamera() {
    const planet = this.guest.mesh.position;
    this.sunward.copy(planet).setY(0).normalize().negate();
    this.beside.crossVectors(UP, this.sunward);
    this.eye
      .copy(planet)
      .addScaledVector(this.beside, DISTANCE * STAND.beside)
      .addScaledVector(this.sunward, DISTANCE * STAND.sunward)
      .addScaledVector(UP, DISTANCE * STAND.above);
    const right = this.look.subVectors(planet, this.eye).cross(UP).normalize();
    this.look = right.multiplyScalar(-DISTANCE * ROOM_FOR_WORDS).add(planet);
  }

  moveCamera(closeness) {
    const { camera: wide, controls } = this.view;
    this.placeCamera();
    const { camera } = this;
    if (camera.aspect !== wide.aspect || camera.fov !== wide.fov) {
      Object.assign(camera, { aspect: wide.aspect, fov: wide.fov });
      camera.updateProjectionMatrix();
    }
    camera.position.lerpVectors(wide.position, this.eye, closeness);
    camera.position.y += Math.sin(Math.PI * closeness) * ARC;
    camera.lookAt(this.look.lerp(controls.target, 1 - closeness));
    return camera;
  }

  /** Bring the drawn side round while the camera comes nearer, then sway. */
  turnToRoom(closeness) {
    const { position, rotation } = this.guest.mesh;
    this.placeCamera();
    const facing = Math.atan2(this.eye.x - position.x, this.eye.z - position.z);
    const wanted = facing + Math.sin(this.swayed * 0.42 - 1.6) * SWAY;
    rotation.y = this.turnedFrom + turnBetween(this.turnedFrom, wanted) * Math.min(1, closeness * 1.15);
  }
}

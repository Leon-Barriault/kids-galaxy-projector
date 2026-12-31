import * as THREE from 'three';

import {
  normalizePlanetRendering,
  PLANET_RENDERING_CLASSIC,
} from './FrontViewProjection.js';
import { LiveUpdates } from './LiveUpdates.js';
import { PlanetEntity } from './PlanetEntity.js';
import { BUILD_HEADER } from './ProjectorBuildWatcher.js';

const DEFAULT_POLL_INTERVAL_MS = 2500;
/**
 * How often a wall with a healthy stream looks again anyway. The pack-up script
 * clears names without the server, a holiday starts at midnight, and a stream
 * that falls behind drops events. Nobody is there to reload the page.
 */
export const RECHECK_INTERVAL_MS = 5 * 60 * 1000;
/** How long the wall waits before it asks again for a picture that did not come. */
export const RETRY_PICTURE_MS = 10_000;
const RGB_HEX = /^#[0-9a-fA-F]{6}$/;

/** Owns the projector's planet collection and all server synchronization. */
export class PlanetLoader {
  constructor({
    scene,
    animator,
    celebration,
    gallerySize,
    behaviorController = null,
    snapshotPublisher = null,
    buildWatcher = null,
    pollIntervalMs = DEFAULT_POLL_INTERVAL_MS,
  }) {
    this.scene = scene;
    this.animator = animator;
    this.celebration = celebration;
    this.gallerySize = gallerySize;
    this.behaviorController = behaviorController;
    this.snapshotPublisher = snapshotPublisher;
    this.buildWatcher = buildWatcher;
    this.pollIntervalMs = pollIntervalMs;
    this.kidPlanets = new Map();
    this.textureLoader = new THREE.TextureLoader();
    this.arrivalCounter = 0;
    this.newestTimestamp = -Infinity;
    this.galleryReady = false;
    this.pollTimer = null;
    this.recheckTimer = null;
    this.retryTimer = null;
    // Planets whose picture did not come, until it does.
    this.missing = new Set();
    this.pollInFlight = false;
    // Questions to the server and news from it, in the order they happened. An
    // answer older than the latest news must not undo it.
    this.ticket = 0;
    this.appliedTicket = 0;
    this.liveUpdates = null;
    this.welcome = (entity) => {
      this.celebration.show(entity.sourcePayload);
      entity.startPainting();
    };
    // How kid drawings are wrapped onto planets; chosen on the manager tablet.
    this.planetRendering = PLANET_RENDERING_CLASSIC;
  }

  /**
   * Switch every planet on the wall to a different rendering.
   *
   * The surface stages build a planet once, as its texture arrives, and several
   * of them mutate the entity as they go - so a planet is rebuilt from its
   * stored drawing rather than re-wrapped in place. Orbits are derived from the
   * planet id and arrival order is preserved, so the sky does not reshuffle,
   * and nothing is celebrated: these are not new arrivals.
   */
  setPlanetRendering(value) {
    const next = normalizePlanetRendering(value);
    if (next === this.planetRendering) return false;
    this.planetRendering = next;
    this.rebuildAll();
    return true;
  }

  rebuildAll() {
    const entries = Array.from(this.kidPlanets.values()).sort((a, b) => a.order - b.order);
    entries.forEach((entry) => this.takeDown(entry.id));
    entries.forEach((entry) => this.add(entry.sourcePayload, false));
  }

  textureUrlOf(payload) {
    return payload.url || payload.texture_url || null;
  }

  manifestUrlOf(payload) {
    return typeof payload.drawing_manifest_url === 'string' ? payload.drawing_manifest_url : null;
  }

  displayNameOf(payload) {
    return this.celebration.displayName(payload);
  }

  makeRoomForOne() {
    while (this.kidPlanets.size >= this.gallerySize) {
      let oldest = null;
      for (const entry of this.kidPlanets.values()) {
        // Not by `order`: a planet whose picture came late got a new one.
        if (!oldest || entry.sourcePayload.timestamp < oldest.sourcePayload.timestamp) oldest = entry;
      }
      if (!oldest) return;
      this.remove(oldest.id);
    }
  }

  async loadDrawingManifest(payload, entity) {
    const url = this.manifestUrlOf(payload);
    if (!url) return false;
    try {
      const response = await fetch(url, { cache: 'no-store' });
      if (!response.ok) return false;
      const manifest = await response.json();
      if (
        manifest?.version !== 1 ||
        manifest?.coordinate_space !== 'normalized-canvas-v1' ||
        !Array.isArray(manifest?.strokes)
      ) {
        return false;
      }
      entity.drawingManifest = manifest;
      entity.mesh.userData.kidsGalaxyDrawingManifest = true;
      return true;
    } catch (error) {
      console.warn('Kids Galaxy drawing manifest could not be loaded', payload.id, error);
      return false;
    }
  }

  loadTexture(payload, entity, textureUrl) {
    this.textureLoader.load(
      textureUrl,
      (texture) => {
        if (entity.disposed || this.kidPlanets.get(payload.id) !== entity) {
          texture.dispose();
          return;
        }
        entity.applyTexture(texture);
        if (this.missing.delete(payload.id)) this.nameNewest();
        // The manifest surface finishes asynchronously (its maps are built off
        // the main thread). Capture the print/PDF snapshot only once the final
        // WebGL object graph is in place.
        Promise.resolve(entity.surfaceReady).then(() => {
          if (!entity.disposed) this.snapshotPublisher?.schedule(entity);
        });
      },
      undefined,
      () => {
        // The picture of a planet that was just removed is gone too.
        if (this.kidPlanets.get(payload.id) !== entity) return;
        this.askAgainLater(payload.id);
        this.celebration.textureLoadFailed();
      },
    );
  }

  /** Off the wall until the next try, so that the gallery puts it back like a new one. */
  askAgainLater(id) {
    this.missing.add(id);
    this.remove(id);
    this.retrySoon();
  }

  /** One look for everything that is missing, however many pictures failed. */
  retrySoon() {
    if (this.retryTimer !== null) return;
    this.retryTimer = setTimeout(() => {
      this.retryTimer = null;
      this.reconcile();
    }, RETRY_PICTURE_MS);
  }

  add(payload, celebrate = false) {
    if (!payload || !payload.id) return;
    // A wall without a stream looks every few seconds. That is too often for a broken picture.
    if (this.retryTimer !== null && this.missing.has(payload.id)) return;
    const textureUrl = this.textureUrlOf(payload);
    const manifestUrl = this.manifestUrlOf(payload);
    if (!textureUrl || !manifestUrl || this.kidPlanets.has(payload.id)) {
      if (textureUrl && !manifestUrl) {
        window.kidsGalaxyIgnoredImageOnlyPlanets = window.kidsGalaxyIgnoredImageOnlyPlanets || [];
        window.kidsGalaxyIgnoredImageOnlyPlanets.push(payload.id);
      }
      return;
    }

    this.makeRoomForOne();
    const entity = new PlanetEntity({
      payload,
      order: (this.arrivalCounter += 1),
      gallerySize: this.gallerySize,
      scene: this.scene,
      animator: this.animator,
      celebrate,
    });
    entity.bodyColor =
      typeof payload.body_color === 'string' && RGB_HEX.test(payload.body_color)
        ? payload.body_color.toLowerCase()
        : null;
    entity.drawingManifest = null;
    entity.planetRendering = this.planetRendering;
    entity.sourcePayload = payload;
    this.newestTimestamp = Math.max(this.newestTimestamp, payload.timestamp || 0);
    this.kidPlanets.set(payload.id, entity);
    this.ensureOrbitSlots();

    // The drawing manifest is the authoritative rendering contract. Do not
    // display the archival PNG until its intent sidecar has been validated.
    this.loadDrawingManifest(payload, entity).then((loaded) => {
      if (entity.disposed || this.kidPlanets.get(payload.id) !== entity) return;
      if (!loaded) {
        this.askAgainLater(payload.id);
        return;
      }
      this.loadTexture(payload, entity, textureUrl);
    });

    if (!celebrate) return;
    this.nameNewest();
    this.welcome(entity);
  }

  /** Who welcomes a new planet, wired in the composition root. */
  welcomeWith(welcome) {
    this.welcome = welcome;
  }

  /** A planet leaves the wall, and its name with it. */
  remove(id) {
    if (this.takeDown(id)) this.nameNewest();
  }

  takeDown(id) {
    const entry = this.kidPlanets.get(id);
    if (!entry) return false;
    this.kidPlanets.delete(id);
    entry.dispose();
    this.ensureOrbitSlots();
    return true;
  }

  /** The wall names the newest planet that is on it, or waits for one. */
  nameNewest() {
    let newest = null;
    for (const { sourcePayload } of this.kidPlanets.values()) {
      if (!newest || sourcePayload.timestamp >= newest.timestamp) newest = sourcePayload;
    }
    if (newest) this.celebration.setPlanetName(this.displayNameOf(newest), false);
    else this.celebration.resetWaiting();
  }

  clear() {
    for (const entry of this.kidPlanets.values()) entry.dispose();
    this.kidPlanets.clear();
    this.celebration.resetWaiting();
  }

  /**
   * Give every planet a place of its own. Server-assigned slots stay put so a
   * deletion or reload does not reshuffle the sky; missing slots are filled
   * from the planet id without taking a place another planet already holds.
   */
  ensureOrbitSlots() {
    if (typeof this.animator?.assignSlot !== 'function') return;
    const occupied = new Set();
    const entries = Array.from(this.kidPlanets.values()).sort((left, right) => left.order - right.order);
    for (const entity of entries) {
      if (Number.isInteger(entity.slot) && !occupied.has(entity.slot)) {
        occupied.add(entity.slot);
        continue;
      }
      const slot = this.animator.assignSlot(entity.id, occupied, this.gallerySize);
      entity.takeOrbit(this.animator.orbitParamsFor(entity.id, this.gallerySize, slot));
      occupied.add(slot);
    }
  }

  update(t) {
    const behavior = this.behaviorController?.current || {};
    for (const entry of this.kidPlanets.values()) entry.update(t, behavior);
  }

  async syncGallery(celebrateNew) {
    const ticket = (this.ticket += 1);
    const response = await fetch('/api/planets?limit=' + this.gallerySize, {
      cache: 'no-store',
      signal: abortAfter(4000),
    });
    if (!response.ok) return;
    // Every reconnect re-reads the gallery, which is exactly when an update has
    // just happened. A different build means this page is running old code.
    if (this.buildWatcher?.observe(response.headers?.get?.(BUILD_HEADER))) return;
    const body = await response.json();
    // A planet came or went while this answer was on its way, and the answer does
    // not know. Taking it as it is would undo that until the next look, minutes
    // later. Ask again.
    if (ticket < this.appliedTicket) return this.syncGallery(celebrateNew);
    this.appliedTicket = ticket;
    const list = Array.isArray(body) ? body : body.planets || [];

    const live = new Set();
    let renamed = false;
    for (let i = list.length - 1; i >= 0; i--) {
      const planet = list[i];
      if (!planet || !planet.id) continue;
      live.add(planet.id);
      const known = this.kidPlanets.get(planet.id);
      if (known) {
        // Clearing the names also moves the files. A later rebuild needs the
        // new address, or the planet is dropped from the wall.
        renamed ||= known.sourcePayload?.name !== planet.name;
        known.sourcePayload = planet;
      }
      // Removing a planet brings an older one back into view. That is not news.
      const isNews = !(planet.timestamp <= this.newestTimestamp);
      this.add(planet, celebrateNew && this.galleryReady && isNews);
    }

    for (const id of Array.from(this.kidPlanets.keys())) {
      if (!live.has(id)) this.remove(id);
    }

    if (renamed || !this.galleryReady) this.nameNewest();
  }

  startPolling() {
    if (this.pollTimer !== null) return;
    const tick = () => {
      // One poll at a time. A dying server can accept a fetch and then never
      // answer; stacking those fills the browser's per-host connection pool
      // and the wall stops being able to ask for anything.
      if (this.pollInFlight) return;
      this.pollInFlight = true;
      Promise.allSettled([
        this.syncGallery(true),
        this.behaviorController?.refresh(),
      ]).finally(() => {
        this.pollInFlight = false;
      });
    };
    tick();
    this.pollTimer = setInterval(tick, this.pollIntervalMs);
  }

  stopPolling() {
    if (this.pollTimer === null) return;
    clearInterval(this.pollTimer);
    this.pollTimer = null;
  }

  /** Ask the server for the sky and the theme as they are now. */
  reconcile() {
    this.syncGallery(true).catch(() => {});
    this.behaviorController?.refresh().catch(() => {});
  }

  startRechecking() {
    this.stopRechecking();
    this.recheckTimer = setInterval(() => this.reconcile(), RECHECK_INTERVAL_MS);
  }

  stopRechecking() {
    if (this.recheckTimer === null) return;
    clearInterval(this.recheckTimer);
    this.recheckTimer = null;
  }

  handlePlanetEvent(raw) {
    let data;
    try {
      data = JSON.parse(raw);
    } catch (_error) {
      return;
    }
    if (!data) return;

    this.appliedTicket = this.ticket += 1;
    if (data.cleared) {
      this.clear();
      return;
    }
    if (data.names_cleared) {
      this.syncGallery(false).catch(() => {});
      return;
    }
    if (!data.id) return;
    if (data.removed || data.has_planet === false) {
      this.remove(data.id);
      return;
    }
    this.add(data, this.galleryReady && !this.kidPlanets.has(data.id));
  }

  connectLiveUpdates() {
    if (this.liveUpdates) return;
    if (typeof EventSource === 'undefined') {
      this.startPolling();
      return;
    }

    this.liveUpdates = new LiveUpdates({
      onPlanet: (raw) => this.handlePlanetEvent(raw),
      onPlanetRemoved: (raw) => this.handlePlanetEvent(raw),
      onBehavior: (raw) => this.behaviorController?.handleEvent(raw),
      onLive: () => {
        this.stopPolling();
        // The stream only primes the latest planet. Reconcile the gallery so
        // a planet that arrived while the socket was down still shows up,
        // without celebrating planets the wall already has.
        this.reconcile();
        this.startRechecking();
      },
      onOffline: () => {
        this.stopRechecking();
        this.startPolling();
      },
    });
    this.liveUpdates.start();
  }

  bootstrap() {
    return Promise.allSettled([this.syncGallery(false), this.behaviorController?.refresh()]).finally(() => {
      this.galleryReady = true;
      this.connectLiveUpdates();
    });
  }
}

function abortAfter(ms) {
  if (typeof AbortSignal !== 'undefined' && typeof AbortSignal.timeout === 'function') {
    return AbortSignal.timeout(ms);
  }
  return undefined;
}

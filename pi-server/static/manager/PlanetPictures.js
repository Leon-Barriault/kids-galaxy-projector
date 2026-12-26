const FIRST_RETRY_MS = 6_000;
const LAST_RETRY_MS = 60_000;

/**
 * Pictures of the planets as the wall draws them.
 *
 * Until one arrives the child's own drawing is shown. The wall needs a moment to
 * send the finished picture of a new planet, so a stand-in is asked for again.
 */
export class PlanetPictures {
  /** @param {import('./RoomServer.js').RoomServer} server */
  constructor(server) {
    this.server = server;
    /** @type {Map<string, { address: string, finished: boolean, again: number, wait: number }>} */
    this.pictures = new Map();
    /** @type {Map<string, any>} The planets on the page, by id. */
    this.wanted = new Map();
    this.loading = false;
  }

  /** @param {any[]} planets everything the page shows, in the order it shows it */
  want(planets) {
    this.wanted = new Map(planets.map((planet) => [planet.id, planet]));
    for (const [id, picture] of this.pictures) {
      if (this.wanted.has(id)) continue;
      URL.revokeObjectURL(picture.address);
      this.pictures.delete(id);
    }
    void this.#load();
  }

  /** @param {HTMLImageElement} image */
  show(image, planet) {
    image.dataset.planet = planet.id;
    const address = this.pictures.get(planet.id)?.address ?? planet.url;
    if (image.getAttribute('src') !== address) image.src = address;
  }

  /** Nothing of a child stays behind when the page locks. */
  forget() {
    this.want([]);
  }

  async #load() {
    if (this.loading) return;
    this.loading = true;
    try {
      // One at a time: the first look at an old gallery makes the server draw.
      for (let planet = this.#next(); planet; planet = this.#next()) {
        await this.#loadOne(planet);
      }
    } finally {
      this.loading = false;
    }
  }

  #next() {
    const now = Date.now();
    for (const planet of this.wanted.values()) {
      const picture = this.pictures.get(planet.id);
      if (!picture || (!picture.finished && picture.again <= now)) return planet;
    }
    return null;
  }

  async #loadOne(planet) {
    const before = this.pictures.get(planet.id);
    const wait = Math.min(LAST_RETRY_MS, before ? before.wait * 2 : FIRST_RETRY_MS);
    const again = Date.now() + wait;
    try {
      const { blob, finished } = await this.server.picture(planet.id);
      if (!this.wanted.has(planet.id)) return;
      const address = URL.createObjectURL(blob);
      this.pictures.set(planet.id, { address, finished, again, wait });
      for (const image of document.querySelectorAll(`img[data-planet="${CSS.escape(planet.id)}"]`)) {
        /** @type {HTMLImageElement} */ (image).src = address;
      }
      if (before) URL.revokeObjectURL(before.address);
    } catch {
      this.pictures.set(planet.id, { address: planet.url, finished: false, ...before, again, wait });
    }
  }
}

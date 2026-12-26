const TELL_SERVER_EVERY_MS = 20_000;

/**
 * Lock the page when nobody uses it.
 *
 * The server keeps the real ten minutes. This keeps the same time on the page,
 * so names leave the screen at that moment and not at the next question to the
 * server. Moving the mouse does not count: a desk that shakes would do it.
 */
export class Presence {
  /**
   * @param {import('./RoomServer.js').RoomServer} server
   * @param {() => void} onIdle
   */
  constructor(server, onIdle) {
    this.server = server;
    this.onIdle = onIdle;
    this.open = false;
    this.told = 0;
    this.lockTime = 0;
    const used = () => this.#used();
    for (const sign of ['pointerdown', 'keydown', 'wheel']) {
      document.addEventListener(sign, used, { passive: true, capture: true });
    }
  }

  /** @param {number} secondsLeft from the server */
  start(secondsLeft) {
    this.open = true;
    this.told = Date.now();
    this.#lockAt(this.told + secondsLeft * 1000);
  }

  stop() {
    this.open = false;
    clearTimeout(this.timer);
  }

  /** A timer stops while the computer sleeps. The time of day does not. */
  lockIfLate() {
    if (this.open && Date.now() >= this.lockTime) this.onIdle();
  }

  #lockAt(moment) {
    this.lockTime = moment;
    clearTimeout(this.timer);
    this.timer = setTimeout(() => this.lockIfLate(), moment - Date.now());
  }

  async #used() {
    if (!this.open || Date.now() - this.told < TELL_SERVER_EVERY_MS) return;
    const used = Date.now();
    this.told = used;
    try {
      const status = await this.server.stillInUse();
      // Counted from the touch, however long the answer took.
      if (this.open) this.#lockAt(used + status.locks_in_seconds * 1000);
    } catch {
      // Refused or unreachable. The next look at the server settles it.
    }
  }
}

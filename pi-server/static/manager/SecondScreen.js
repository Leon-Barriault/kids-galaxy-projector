const LOOK_AGAIN_MS = 500;

/**
 * Whether the wall could be showing this very screen.
 *
 * With Windows set to "Duplicate", or with one screen only, this page and the
 * wall share a picture. Edge and Chrome can tell. A browser that cannot is
 * trusted, and the guide explains what to check.
 */
export class SecondScreen {
  /** @param {() => void} onChange */
  constructor(onChange) {
    this.noProjector = false;
    this.wasShared = this.mayBeShared;
    setInterval(() => {
      if (this.#extended) this.noProjector = false;
      if (this.mayBeShared === this.wasShared) return;
      this.wasShared = this.mayBeShared;
      onChange();
    }, LOOK_AGAIN_MS);
  }

  get mayBeShared() {
    return this.#extended === false && !this.noProjector;
  }

  /** The adult says that nothing is connected. True until a second screen appears. */
  useThisScreen() {
    this.noProjector = true;
    this.wasShared = false;
  }

  /** @returns {boolean | undefined} */
  get #extended() {
    return /** @type {any} */ (window.screen).isExtended;
  }
}

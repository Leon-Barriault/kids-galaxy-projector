/**
 * What the manager wrote for today.
 *
 * It greets in large letters for as long as the little moon is there. Then it stands small
 * beside the name of the wall, where HolidayName.js writes it.
 */
export class WallWords {
  /** @param {{ large: HTMLElement | null, small: HTMLElement | null }} places */
  constructor({ large, small }) {
    this.large = large;
    this.small = small;
    this.words = '';
    this.lift = 0;
  }

  applyBehavior({ wall_words: words = '' }) {
    this.words = words;
    if (this.large) this.large.textContent = words;
    this.#share();
  }

  /** @param {number} lift 0 is gone, 1 is in its place, as for the little moon */
  follow(lift) {
    if (lift === this.lift) return;
    this.lift = lift;
    this.#share();
  }

  /** The words are in one place at a time. */
  #share() {
    if (!this.large || !this.small) return;
    const lift = this.words ? this.lift : 0;
    this.large.hidden = lift === 0;
    this.large.style.setProperty('--lift', lift.toFixed(3));
    this.small.style.opacity = (1 - lift).toFixed(3);
  }
}

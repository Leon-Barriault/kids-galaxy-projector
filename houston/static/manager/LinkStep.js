import { h } from './dom.js';
import { Refused } from './RoomServer.js';
import { TimedSquare } from './TimedSquare.js';

/** Step 3: the code that the app itself scans. It links one tablet, once. */
export class LinkStep {
  /**
   * @param {{ words: import('./messages.js').Words, redraw: () => void, role: () => string,
   *   linkCode: (role: string) => Promise<{ qr_png_base64: string, ttl_seconds: number }>,
   *   dropLinkCode?: (role: string) => void, complain: (sentence: string) => void }} parts
   */
  constructor({ words, role, linkCode, dropLinkCode, redraw, complain }) {
    this.title = 'stepLink';
    this.words = words;
    this.role = role;
    this.linkCode = linkCode;
    this.dropLinkCode = dropLinkCode;
    this.redraw = redraw;
    this.complain = complain;
    /** @type {TimedSquare | null} */
    this.square = null;
    this.expired = false;
    this.busy = false;
  }

  get isOn() {
    return this.square !== null;
  }

  get isDone() {
    return this.isOn;
  }

  tick() {
    this.square?.tick();
    if (!this.square?.isOver) return false;
    this.square = null;
    this.expired = true;
    return true;
  }

  close() {
    this.expired = false;
    if (!this.square) return;
    this.square = null;
    this.dropLinkCode?.(this.role());
  }

  /** @param {string} look of the button that shows the code */
  draw(look) {
    const { words, square } = this;
    const why = h('p', {}, words.say('stepLinkWhy'));
    if (square) {
      return [
        square.draw(),
        why,
        h('p', { class: 'good', role: 'status' }, words.say('qrWaiting')),
        h('div', { class: 'foot' }, square.countdown),
      ];
    }
    return [
      h(
        'div',
        { class: 'square empty' },
        h('button', { type: 'button', class: look, onclick: () => this.#show() }, words.say('showCode')),
      ),
      why,
      this.expired && h('p', { class: 'bad', role: 'status' }, words.say('qrExpired')),
    ];
  }

  async #show() {
    if (this.busy) return;
    this.busy = true;
    this.complain('');
    const role = this.role();
    try {
      const minted = await this.linkCode(role);
      if (role === this.role()) {
        this.square = new TimedSquare({ words: this.words, name: 'qrCode', left: 'qrExpiresIn', minted });
        this.expired = false;
        this.redraw();
      }
    } catch (error) {
      this.complain((error instanceof Refused && error.detail) || this.words.say('qrFailed'));
    } finally {
      this.busy = false;
    }
  }
}

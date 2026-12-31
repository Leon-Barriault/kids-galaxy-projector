import { h } from './dom.js';
import { Refused } from './RoomServer.js';
import { TimedSquare } from './TimedSquare.js';

/** Step 3: the tablet finds the room, and an adult compares a number. A code does it too. */
export class LinkStep {
  /**
   * @param {{ words: import('./messages.js').Words, redraw: () => void, role: () => string,
   *   sharing: ReturnType<import('./RoomServer.js').RoomServer['sharing']>,
   *   linkCode: (role: string) => Promise<{ qr_png_base64: string, ttl_seconds: number }>,
   *   dropLinkCode?: (role: string) => void, complain: (sentence: string) => void }} parts
   */
  constructor({ words, role, sharing, linkCode, dropLinkCode, redraw, complain }) {
    this.title = 'stepLink';
    this.words = words;
    this.role = role;
    this.sharing = sharing;
    /** The tablets that wait for an answer. @type {{ id: string, number: string }[]} */
    this.requests = [];
    this.allowed = false;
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
    return this.square !== null || this.requests.length > 0;
  }

  update(requests) {
    const changed = JSON.stringify(requests) !== JSON.stringify(this.requests);
    this.requests = requests;
    if (requests.length > 0) this.allowed = false;
    return changed;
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
    this.requests = [];
    this.allowed = false;
    if (!this.square) return;
    this.square = null;
    this.dropLinkCode?.(this.role());
  }

  /** @param {string} look of the button that shows the code */
  draw(look) {
    const { words, square } = this;
    if (this.requests.length > 0) return this.requests.flatMap((request) => this.#question(request));
    const why = h('p', {}, words.say(square ? 'qrOnce' : 'stepLinkCode'));
    if (square) {
      return [
        square.draw(),
        why,
        h('p', { class: 'good', role: 'status' }, words.say('qrWaiting')),
        h('div', { class: 'foot' }, square.countdown),
      ];
    }
    return [
      h('p', {}, words.say('stepLinkWhy')),
      h('p', { class: 'good', role: 'status' }, words.say(this.allowed ? 'joinAllowed' : 'joinWaiting')),
      why,
      h('button', { type: 'button', class: look, onclick: () => this.#show() }, words.say('showCode')),
      this.expired && h('p', { class: 'bad', role: 'status' }, words.say('qrExpired')),
    ];
  }

  #question({ id, number }) {
    const { words } = this;
    return [
      h('p', { class: 'good', role: 'status' }, words.say('joinAsks')),
      h('p', { class: 'join-number' }, `${number.slice(0, 3)} ${number.slice(3)}`),
      h('p', {}, words.say('joinSame')),
      h(
        'div',
        { class: 'answers' },
        h('button', { type: 'button', class: 'main', onclick: () => this.#decide(id, true) }, words.say('joinAllow')),
        h('button', { type: 'button', class: 'quiet', onclick: () => this.#decide(id, false) }, words.say('joinRefuse')),
      ),
    ];
  }

  async #decide(id, yes) {
    if (this.busy) return;
    this.busy = true;
    this.complain('');
    try {
      await (yes ? this.sharing.allowTablet(id) : this.sharing.refuseTablet(id));
      this.requests = this.requests.filter((request) => request.id !== id);
      this.allowed = yes;
      // The room cancels the codes of this kind when it lets a tablet in.
      if (yes) this.square = null;
      this.redraw();
    } catch (error) {
      this.complain((error instanceof Refused && error.detail) || this.words.say('somethingWentWrong'));
    } finally {
      this.busy = false;
    }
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

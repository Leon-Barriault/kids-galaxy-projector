import { h } from './dom.js';
import { Refused } from './RoomServer.js';
import { TimedSquare } from './TimedSquare.js';

/** Step 2: a link that gives the app, for ten minutes at most. */
export class AppStep {
  /**
   * @param {{ words: import('./messages.js').Words, redraw: () => void, role: () => string,
   *   sharing: ReturnType<import('./RoomServer.js').RoomServer['sharing']>,
   *   complain: (sentence: string) => void }} parts
   */
  constructor({ words, sharing, role, redraw, complain }) {
    this.title = 'stepApp';
    this.words = words;
    this.sharing = sharing;
    this.role = role;
    this.redraw = redraw;
    this.complain = complain;
    /** @type {Record<string, any> | null} */
    this.apps = null;
    /** @type {TimedSquare | null} */
    this.square = null;
    this.openedAt = 0;
    this.wasClosed = false;
    this.busy = false;
  }

  get isOn() {
    return this.square !== null;
  }

  /** A tablet can have the app already, so an app that is missing here does not stop anyone. */
  get isDone() {
    return this.isOn || Boolean(this.apps?.[this.role()]?.problem);
  }

  update({ apps }, askedAt) {
    const gist = (all) =>
      JSON.stringify(all && Object.values(all).map((app) => [app.version, app.problem, app.link?.downloads]));
    const changed = gist(apps) !== gist(this.apps);
    this.apps = apps;
    // Closed from the other screen: this computer or the manager tablet.
    if (this.square && askedAt > this.openedAt && !apps[this.role()].link) this.#forget();
    return changed;
  }

  tick() {
    this.square?.tick();
    if (!this.square?.isOver) return false;
    this.#forget();
    return true;
  }

  close() {
    this.wasClosed = false;
    if (!this.square) return;
    this.square = null;
    void this.sharing.stop(this.role()).catch(() => {});
  }

  /** @param {string} look of the button that opens the link */
  draw(look) {
    const { words } = this;
    const app = this.apps?.[this.role()];
    if (!app) return [];
    if (app.problem) return [h('p', { class: 'bad' }, app.problem)];
    const facts = words.say('appFacts', { version: app.version, size: Math.max(1, Math.round(app.size / 1e6)) });
    if (!this.square) {
      return [
        h('div', { class: 'square empty' }, this.#button('appShare', look, () => this.#share())),
        h('p', {}, words.say('stepAppWhy')),
        h('p', { class: 'hint' }, facts),
        this.wasClosed && h('p', { class: 'good', role: 'status' }, words.say('appClosed')),
      ];
    }
    return [
      this.square.draw(),
      h('p', {}, words.say('stepAppWhy')),
      app.link?.downloads > 0 &&
        h('p', { class: 'good', role: 'status' }, words.say('appDownloads', { count: app.link.downloads })),
      h('div', { class: 'foot' }, this.square.countdown, this.#button('appStop', '', () => this.#stop())),
    ];
  }

  #button(word, look, onclick) {
    return h('button', { type: 'button', class: look, onclick }, this.words.say(word));
  }

  #forget() {
    this.square = null;
    this.wasClosed = true;
  }

  #stop() {
    this.close();
    this.wasClosed = true;
    this.redraw();
  }

  async #share() {
    if (this.busy) return;
    this.busy = true;
    this.complain('');
    const role = this.role();
    try {
      const minted = await this.sharing.share(role);
      if (role === this.role()) {
        this.square = new TimedSquare({ words: this.words, name: 'appCode', left: 'appClosesIn', minted });
        this.openedAt = performance.now();
        this.wasClosed = false;
        this.redraw();
      }
    } catch (error) {
      this.complain((error instanceof Refused && error.detail) || this.words.say('qrFailed'));
    } finally {
      this.busy = false;
    }
  }
}

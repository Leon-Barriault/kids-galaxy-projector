import { clockTime, h } from './dom.js';
import { Refused } from './RoomServer.js';

const DIGITS = 6;
const RESET_COMMAND = 'bash scripts/reset_manager_pin.sh';

/**
 * Choose the first PIN, type it, or wait after too many wrong ones.
 *
 * The digits are never put in a text field, so the browser cannot offer to
 * remember them for the next child at the keyboard.
 */
export class PinScreen {
  /**
   * @param {{
   *   words: import('./messages.js').Words,
   *   server: import('./RoomServer.js').RoomServer,
   *   status: { pin_chosen: boolean, tries_left: number, wait_seconds: number, platform: string },
   *   languageButton: () => HTMLElement,
   *   onOpened: (status: any) => void,
   *   onWaitOver: () => void,
   * }} parts
   */
  constructor({ words, server, status, languageButton, onOpened, onWaitOver }) {
    this.words = words;
    this.server = server;
    this.languageButton = languageButton;
    this.onOpened = onOpened;
    this.onWaitOver = onWaitOver;
    this.typed = '';
    /** @type {string | null} The first of the two entries of a new PIN. */
    this.first = null;
    this.message = '';
    this.busy = false;
    this.element = h('main', { class: 'pin-screen' });
    this.onKey = (event) => this.#key(event);
    document.addEventListener('keydown', this.onKey);
    this.#take(status);
    this.translate();
  }

  close() {
    document.removeEventListener('keydown', this.onKey);
    clearInterval(this.timer);
    this.typed = '';
    this.first = null;
  }

  /** Draw it again, after a step or in the other language. */
  translate() {
    const { words } = this;
    const [title, why] = this.#sentences();
    this.dots = h('div', { class: 'dots', role: 'status' });
    this.element.replaceChildren(
      h('div', { class: 'pin-corner' }, this.languageButton()),
      h(
        'div',
        { class: 'pin-words' },
        h('h1', {}, title),
        h('p', { class: 'why' }, why),
        h('p', { class: 'complaint', role: 'alert' }, this.message),
        this.pinChosen &&
          h(
            'p',
            { class: 'forgot' },
            ...(this.platform === 'windows'
              ? [words.say('forgotPinWindows')]
              : [words.say('forgotPin'), h('code', {}, RESET_COMMAND)]),
          ),
      ),
      ...(this.waitUntil ? [] : [this.#pad()]),
    );
    this.#showTyped();
  }

  /** News from the server while this screen is open. */
  update(status) {
    const waited = Boolean(this.waitUntil);
    this.#take(status);
    if (waited !== Boolean(this.waitUntil)) this.translate();
  }

  #take(status) {
    this.pinChosen = status.pin_chosen;
    this.platform = status.platform;
    clearInterval(this.timer);
    this.waitUntil = status.wait_seconds ? performance.now() + status.wait_seconds * 1000 : 0;
    if (!this.waitUntil) return;
    this.message = '';
    this.timer = setInterval(() => {
      const left = (this.waitUntil - performance.now()) / 1000;
      const why = this.element.querySelector('.why');
      if (why) why.textContent = this.words.say('waitWhy', { time: clockTime(left) });
      if (left <= 0) {
        clearInterval(this.timer);
        this.onWaitOver();
      }
    }, 500);
  }

  #sentences() {
    const { words } = this;
    if (this.waitUntil) {
      const left = (this.waitUntil - performance.now()) / 1000;
      return [words.say('waitTitle'), words.say('waitWhy', { time: clockTime(left) })];
    }
    const step = this.pinChosen ? 'typePin' : this.first ? 'repeatPin' : 'choosePin';
    return [words.say(step), words.say(`${step}Why`)];
  }

  #pad() {
    const digit = (name) => h('button', { type: 'button', onclick: () => this.#type(name) }, name);
    this.open = h(
      'button',
      { type: 'button', class: 'open', onclick: () => this.#submit() },
      this.words.say('open'),
    );
    this.pad = h(
      'div',
      { class: 'pad' },
      ...['1', '2', '3', '4', '5', '6', '7', '8', '9'].map(digit),
      h(
        'button',
        { type: 'button', class: 'clear', onclick: () => this.#clear() },
        this.words.say('clearDigits'),
      ),
      digit('0'),
      this.open,
    );
    return h('div', { class: 'pin-card' }, this.dots, this.pad);
  }

  #key(event) {
    if (this.waitUntil || event.ctrlKey || event.altKey || event.metaKey) return;
    if (/^[0-9]$/.test(event.key)) {
      // After a click on the language, Enter must confirm the PIN and not change
      // the language back.
      const focused = /** @type {HTMLElement | null} */ (document.activeElement);
      if (focused && !this.pad?.contains(focused)) focused.blur();
      this.#type(event.key);
    } else if (event.key === 'Backspace') this.#clear(1);
    else if (event.key === 'Enter' && this.typed.length === DIGITS) {
      // On a digit button Enter would press that button once more. On another
      // button, such as the language, it still belongs to that button.
      const target = /** @type {Element} */ (event.target);
      if (target.closest('button') && !this.pad?.contains(target)) return;
      event.preventDefault();
      this.#submit();
    }
  }

  #type(digit) {
    if (this.busy || this.typed.length >= DIGITS) return;
    this.typed += digit;
    this.#showTyped();
  }

  #clear(count = DIGITS) {
    this.typed = this.typed.slice(0, Math.max(0, this.typed.length - count));
    this.#showTyped();
  }

  #showTyped() {
    const count = this.typed.length;
    this.dots.setAttribute('aria-label', this.words.say('digitsTyped', { count }));
    this.dots.replaceChildren(
      ...Array.from({ length: DIGITS }, (_, index) => h('span', { class: index < count && 'on' })),
    );
    // Kept in place and unreachable until it can do something.
    if (this.open) this.open.toggleAttribute('disabled', count < DIGITS || this.busy);
  }

  async #submit() {
    if (this.busy || this.typed.length < DIGITS) return;
    const pin = this.typed;
    this.typed = '';
    if (!this.pinChosen) {
      if (this.first === null) {
        this.first = pin;
        this.#next('');
        return;
      }
      const same = this.first === pin;
      this.first = null;
      if (!same) {
        this.#next(this.words.say('pinsDiffer'));
        return;
      }
    }
    this.busy = true;
    this.#showTyped();
    try {
      const status = await (this.pinChosen ? this.server.unlock(pin) : this.server.choosePin(pin));
      this.busy = false;
      this.onOpened(status);
    } catch (error) {
      this.busy = false;
      await this.#explain(error);
    }
  }

  async #explain(error) {
    if (!(error instanceof Refused)) {
      this.#next(this.words.say('noAnswer'));
      return;
    }
    let message = error.detail ?? this.words.say('somethingWentWrong');
    try {
      const status = await this.server.status();
      this.#take(status);
      if (error.code === 'pin_wrong') {
        message = this.words.say('wrongPin', { count: status.tries_left });
      }
    } catch {
      // The sentence of the server is enough.
    }
    this.#next(this.waitUntil ? '' : message);
  }

  #next(message) {
    this.message = message;
    this.translate();
  }
}

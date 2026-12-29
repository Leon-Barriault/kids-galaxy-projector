import { h } from './dom.js';
import { Refused } from './RoomServer.js';

/** The name that the hotspot scripts and the guides use. */
const USUAL_NAME = 'KidsGalaxy';

/** Step 1: the code that joins the Wi-Fi. An adult types the Wi-Fi once. */
export class WifiStep {
  /**
   * @param {{ words: import('./messages.js').Words, redraw: () => void,
   *   sharing: ReturnType<import('./RoomServer.js').RoomServer['sharing']>,
   *   complain: (sentence: string) => void, usualWifi?: string }} parts
   */
  constructor({ words, sharing, redraw, complain, usualWifi = USUAL_NAME }) {
    this.title = 'stepWifi';
    this.isOn = false;
    this.words = words;
    this.sharing = sharing;
    this.redraw = redraw;
    this.complain = complain;
    this.usualWifi = usualWifi;
    /** The name the server knows. `undefined` until it has answered. */
    this.known = undefined;
    this.savedAt = 0;
    this.typing = false;
    /** @type {{ name: string, qr_png_base64: string } | null} */
    this.code = null;
    this.name = this.#field({ id: 'wifi-name', value: usualWifi });
    this.password = this.#field({ id: 'wifi-password', autocapitalize: 'none' });
  }

  get isDone() {
    return Boolean(this.known) && !this.typing;
  }

  update({ wifi_name: name }, askedAt) {
    if (name === this.known || askedAt < this.savedAt) return false;
    this.known = name;
    if (name) void this.#fetch();
    else this.code = null;
    return true;
  }

  draw() {
    if (this.known === undefined) return [];
    return this.typing || !this.known ? this.#form() : this.#square();
  }

  #field(properties) {
    return /** @type {HTMLInputElement} */ (
      h('input', { type: 'text', autocomplete: 'off', spellcheck: 'false', maxlength: 64, ...properties })
    );
  }

  #form() {
    const { words } = this;
    return [
      h('p', {}, words.say('stepWifiType')),
      h(
        'form',
        { class: 'wifi-form', onsubmit: (event) => this.#remember(event) },
        h('label', { for: 'wifi-name' }, words.say('wifiName')),
        this.name,
        h('label', { for: 'wifi-password' }, words.say('wifiPassword')),
        this.password,
        h('button', { type: 'submit', class: 'main' }, words.say('showCode')),
      ),
    ];
  }

  #square() {
    const { words, code } = this;
    return [
      code &&
        h('img', { class: 'square', src: `data:image/png;base64,${code.qr_png_base64}`, alt: words.say('wifiCode') }),
      h('p', {}, words.say('stepWifiScan')),
      h(
        'div',
        { class: 'foot' },
        h('strong', {}, this.known),
        h('button', { type: 'button', class: 'quiet', onclick: () => this.#change() }, words.say('wifiChange')),
      ),
    ];
  }

  #change() {
    this.name.value = this.known ?? this.usualWifi;
    this.password.value = '';
    this.typing = true;
    this.redraw();
    this.password.focus();
  }

  async #fetch() {
    try {
      this.code = await this.sharing.wifiCode();
      this.redraw();
    } catch {
      this.complain(this.words.say('qrFailed'));
    }
  }

  async #remember(event) {
    event.preventDefault();
    this.complain('');
    try {
      this.code = await this.sharing.rememberWifi(this.name.value, this.password.value);
      this.known = this.code.name;
      this.savedAt = performance.now();
      this.typing = false;
      this.password.value = '';
      this.redraw();
    } catch (error) {
      this.complain((error instanceof Refused && error.detail) || this.words.say('somethingWentWrong'));
    }
  }
}

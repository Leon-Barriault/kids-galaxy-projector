import { h } from '../manager/dom.js';
import { Refused } from '../manager/RoomServer.js';
import { kindButtons, TabletCode } from '../manager/TabletCode.js';

const COMMAND = 'bash scripts/enroll_tablet.sh --role manager';

/**
 * Link the first tablet, before there is a manager who could do it. The setup
 * command opens this page for a while and shows the code that must be typed here.
 */
export class SetupScreen {
  /**
   * @param {{
   *   words: import('../manager/messages.js').Words,
   *   server: import('../manager/RoomServer.js').RoomServer,
   *   languageButton: () => HTMLElement,
   * }} parts
   */
  constructor({ words, server, languageButton }) {
    this.words = words;
    this.server = server;
    this.languageButton = languageButton;
    /** @type {{ unlocked: boolean, manager_linked: boolean, tablets_linked: number } | null} */
    this.status = null;
    /** @type {TabletCode | null} */
    this.code = null;
    /** What just happened, good or bad, as the key of a sentence or a sentence. */
    this.news = '';
    this.newsIsBad = false;
    this.busy = false;
    this.field = /** @type {HTMLInputElement} */ (
      h('input', { id: 'setup-code', autocomplete: 'off', autocapitalize: 'characters', spellcheck: 'false', maxlength: 16 })
    );
    this.element = h('main', { class: 'pin-screen setup' });
    this.timer = setInterval(() => this.code?.tick(), 500);
    this.translate();
  }

  close() {
    clearInterval(this.timer);
  }

  /** News from the server. The page is drawn again only when something changed. */
  update(status) {
    const { status: before } = this;
    this.status = status;
    if (JSON.stringify(before) === JSON.stringify(status)) return;
    if (this.code && status.tablets_linked > before.tablets_linked) {
      this.code = null;
      this.#tell('setupDone');
    }
    this.translate();
  }

  #tell(news, isBad = false) {
    this.news = news;
    this.newsIsBad = isBad;
  }

  translate() {
    const typing = document.activeElement === this.field;
    this.element.replaceChildren(
      h('div', { class: 'pin-corner' }, this.languageButton()),
      ...(this.code ? [h('div', { class: 'setup-code' }, ...this.code.draw())] : this.#start()),
    );
    if (typing) this.field.focus();
  }

  #start() {
    const { words, status } = this;
    return [
      h(
        'div',
        { class: 'pin-words' },
        h('h1', {}, words.say('setupTitle')),
        h('p', { class: 'why' }, words.say('setupWhy')),
        h('p', { class: this.newsIsBad ? 'complaint' : 'good', role: 'status' }, this.news && words.say(this.news)),
      ),
      status && h('div', { class: 'setup-card' }, ...(status.manager_linked ? this.#linked() : []), ...this.#next()),
    ].filter(Boolean);
  }

  #linked() {
    const { words } = this;
    return [
      h('p', {}, words.say('setupLinked')),
      h('a', { class: 'main', href: '/manager' }, words.say('openManagerPage')),
    ];
  }

  #next() {
    const { words, status } = this;
    if (!status.unlocked) {
      return status.manager_linked ? [] : [h('p', {}, words.say('setupClosed')), h('code', {}, COMMAND)];
    }
    return [
      h('label', { for: 'setup-code' }, words.say('setupTypeCode')),
      this.field,
      kindButtons(words, status.manager_linked ? ['kid'] : ['manager', 'kid'], (role) => this.#newCode(role)),
    ];
  }

  async #newCode(role) {
    if (this.busy) return;
    this.busy = true;
    try {
      const minted = await this.server.firstLinkCode(role, this.field.value);
      this.#tell('');
      this.code = new TabletCode({ words: this.words, role, minted, buttons: () => this.#codeButtons(role) });
    } catch (error) {
      this.code = null;
      this.#tell(this.#reason(error), true);
    } finally {
      this.busy = false;
    }
    this.translate();
  }

  /** The server says "not found" to a wrong code, and explains everything else. */
  #reason(error) {
    if (!(error instanceof Refused)) return 'noAnswer';
    return error.status === 403 ? 'setupWrongCode' : error.detail || 'qrFailed';
  }

  #codeButtons(role) {
    const button = (word, look, onclick) => h('button', { type: 'button', class: look, onclick }, this.words.say(word));
    return [
      button('qrNew', 'main', () => this.#newCode(role)),
      button('cancel', 'quiet', () => {
        this.code = null;
        this.translate();
      }),
    ];
  }
}

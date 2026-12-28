import { h, icon } from './dom.js';
import { ask } from './question.js';
import { Refused } from './RoomServer.js';
import { kindButtons, TabletCode } from './TabletCode.js';

/** See the linked tablets, add one with a QR code, link one again, remove one. */
export class TabletsTab {
  /**
   * @param {{
   *   words: import('./messages.js').Words,
   *   server: import('./RoomServer.js').RoomServer,
   *   tell: (sentence: string) => void,
   *   complain: (sentence: string) => void,
   * }} parts
   */
  constructor({ words, server, tell, complain }) {
    this.words = words;
    this.server = server;
    this.tell = tell;
    this.complain = complain;
    /** @type {any[] | null} */
    this.tablets = null;
    this.choosing = false;
    /** @type {TabletCode | null} */
    this.code = null;
    /** The tablet that is linked again, or null for a new one. */
    this.again = null;
    /** The tablets that were linked before the code was made. */
    this.before = new Set();
    this.busy = false;
    this.element = h('div', { class: 'single tablets', hidden: true });
    this.timer = setInterval(() => this.code?.tick(), 500);
  }

  async refresh() {
    const tablets = await this.server.tablets();
    const changed = JSON.stringify(tablets) !== JSON.stringify(this.tablets);
    this.tablets = tablets;
    const arrived = this.code && tablets.find((tablet) => this.#isTheNewOne(tablet));
    if (arrived) {
      this.code = null;
      this.tell(this.words.say('tabletIsLinked', { name: arrived.name }));
    }
    // Drawn again only for news, so the focus stays where it is.
    if (changed || arrived) this.translate();
  }

  close() {
    clearInterval(this.timer);
    this.#dropCode();
  }

  translate() {
    this.element.hidden = this.tablets === null;
    if (this.tablets === null) return;
    this.element.replaceChildren(
      ...(this.code ? this.code.draw() : this.choosing ? this.#kindView() : this.#listView()),
    );
  }

  #isTheNewOne(tablet) {
    if (tablet.status !== 'linked' || this.before.has(tablet.serial)) return false;
    return this.again === null || tablet.tablet_id === this.again;
  }

  #button(word, look, onclick) {
    return h('button', { type: 'button', class: look, onclick }, this.words.say(word));
  }

  #listView() {
    const { words } = this;
    return [
      h(
        'div',
        { class: 'headline' },
        h('h1', {}, words.say('tabletsTitle')),
        this.#button('addTablet', 'main', () => {
          this.choosing = true;
          this.translate();
        }),
      ),
      this.tablets.length === 0 && h('p', { class: 'hint' }, words.say('noTablets')),
      h('ul', { class: 'tablet-list' }, ...this.tablets.map((tablet) => this.#row(tablet))),
    ].filter(Boolean);
  }

  #row(tablet) {
    const { words } = this;
    const linked = tablet.status === 'linked';
    return h(
      'li',
      {},
      icon('tablet'),
      h(
        'span',
        { class: 'words' },
        h('strong', {}, tablet.name),
        ' ',
        h('span', { class: linked ? 'good' : 'bad' }, words.say(linked ? 'linked' : 'removedTablet')),
      ),
      linked
        ? this.#button('remove', 'danger', () => this.#remove(tablet))
        : this.#button('linkAgain', '', () => this.#newCode(tablet.role, tablet.tablet_id)),
    );
  }

  #kindView() {
    return [
      h('h1', {}, this.words.say('whichTablet')),
      kindButtons(this.words, ['kid', 'manager'], (role) => this.#newCode(role, null)),
      this.#button('cancel', 'quiet', () => {
        this.choosing = false;
        this.translate();
      }),
    ];
  }

  #codeButtons(role) {
    return [
      this.#button('qrNew', 'main', () => this.#newCode(role, this.again)),
      this.#button('cancel', 'quiet', () => {
        this.#dropCode();
        this.translate();
      }),
    ];
  }

  async #newCode(role, again) {
    if (this.busy) return;
    this.busy = true;
    this.tell('');
    try {
      const before = new Set(this.tablets?.map((tablet) => tablet.serial));
      const minted = await (again ? this.server.linkCodeAgain(again) : this.server.linkCode(role));
      this.choosing = false;
      this.again = again;
      this.before = before;
      this.code = new TabletCode({
        words: this.words,
        role,
        minted,
        buttons: () => this.#codeButtons(role),
      });
      this.translate();
    } catch (error) {
      this.complain((error instanceof Refused && error.detail) || this.words.say('qrFailed'));
    } finally {
      this.busy = false;
    }
  }

  /** A code nobody looks at any more must not link a tablet. */
  #dropCode() {
    if (!this.code) return;
    void this.server.cancelLinkCodes(this.code.role).catch(() => {});
    this.code = null;
  }

  async #remove(tablet) {
    const { words } = this;
    const agreed = await ask({
      title: words.say('removeTabletTitle'),
      why: words.say('removeTabletWhy', { name: tablet.name }),
      yes: words.say('remove'),
      no: words.say('keep'),
    });
    if (!agreed) return;
    try {
      await this.server.removeTablet(tablet.tablet_id);
      await this.refresh();
    } catch (error) {
      this.complain((error instanceof Refused && error.detail) || words.say('somethingWentWrong'));
    }
  }
}

import { AddTablet } from './AddTablet.js';
import { h, icon } from './dom.js';
import { ask } from './question.js';
import { Refused } from './RoomServer.js';
import { TabletCode } from './TabletCode.js';

/** See the tablets of each kind, add one, link one again, remove one, clear the removed ones. */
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
    /** The steps for a new tablet. @type {AddTablet | null} */
    this.adding = null;
    /** The code for a tablet that is linked again. @type {TabletCode | null} */
    this.code = null;
    /** The tablet that is linked again. */
    this.again = null;
    /** The tablets that were linked before the code was made. */
    this.before = new Set();
    this.busy = false;
    this.element = h('div', { class: 'single tablets', hidden: true });
    this.timer = setInterval(() => {
      this.adding?.tick();
      if (this.code?.tick()) this.translate();
    }, 500);
  }

  async refresh() {
    const tablets = await this.server.tablets();
    const changed = JSON.stringify(tablets) !== JSON.stringify(this.tablets);
    this.tablets = tablets;
    const arrived = (this.code || this.adding) && tablets.find((tablet) => this.#isTheNewOne(tablet));
    if (arrived) {
      this.#dropCode();
      this.tell(this.words.say('tabletIsLinked', { name: arrived.name }));
    }
    await this.adding?.look();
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
    const view = this.code?.draw() ?? this.#addView() ?? this.#listView();
    this.element.replaceChildren(.../** @type {HTMLElement[]} */ (view.filter(Boolean)));
  }

  #isTheNewOne(tablet) {
    if (tablet.status !== 'linked' || this.before.has(tablet.serial)) return false;
    // Somebody else may add the other kind at the same time.
    if (this.adding && tablet.role !== this.adding.role) return false;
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
        this.#button('addTablet', 'main', () => this.#add()),
      ),
      this.tablets.length === 0 && h('p', { class: 'hint' }, words.say('noTablets')),
      this.#group('managerTablets', 'managerTabletWhy', this.#linked('manager')),
      this.#group('kidTablets', 'kidTabletWhy', this.#linked('kid')),
      this.#group(
        'removedTablets',
        'removedTabletsWhy',
        this.tablets.filter((tablet) => tablet.status !== 'linked'),
        this.#button('clearRemoved', '', () => this.#clearRemoved()),
      ),
    ];
  }

  #linked(role) {
    return this.tablets.filter((tablet) => tablet.status === 'linked' && tablet.role === role);
  }

  /** @returns {HTMLElement | false} */
  #group(title, why, tablets, tool = null) {
    if (tablets.length === 0) return false;
    const { words } = this;
    return h(
      'section',
      { class: 'tablet-group' },
      h('div', { class: 'headline' }, h('h2', {}, words.say(title)), tool),
      h('p', { class: 'hint' }, words.say(why)),
      h('ul', { class: 'tablet-list' }, ...tablets.map((tablet) => this.#row(tablet))),
    );
  }

  #status(tablet) {
    const { words } = this;
    if (tablet.status !== 'linked') return words.say('removedTablet');
    if (tablet.in_use === false) return words.say('cardNotUsed');
    if (!tablet.last_seen_at) return words.say('linked');
    const when = new Date(tablet.last_seen_at).toLocaleString(`${words.language}-CA`, {
      dateStyle: 'medium',
      timeStyle: 'short',
    });
    return words.say('linkedLastOpened', { when });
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
        tablet.device_name && h('span', { class: 'device' }, tablet.device_name),
        ' ',
        h('span', { class: linked ? 'good' : 'bad' }, this.#status(tablet)),
      ),
      linked
        ? this.#button('remove', 'danger', () => this.#remove(tablet))
        : this.#button('linkAgain', '', () => this.#linkAgain(tablet.role, tablet.tablet_id)),
    );
  }

  #addView() {
    if (!this.adding) return null;
    return [...this.adding.draw(), this.#button('backToTablets', 'quiet', () => this.#backToList())];
  }

  #add() {
    this.tell('');
    this.again = null;
    this.#rememberTablets();
    this.adding = new AddTablet({
      words: this.words,
      sharing: this.server.sharing(),
      roles: ['kid', 'manager'],
      linkCode: (role) => this.server.linkCode(role),
      dropLinkCode: (role) => this.#cancelCodes(role),
      redraw: () => this.translate(),
      complain: this.complain,
    });
    this.translate();
    this.adding.look().catch(() => this.complain(this.words.say('noAnswer')));
  }

  #backToList() {
    this.#dropCode();
    this.translate();
  }

  #rememberTablets() {
    this.before = new Set(this.tablets?.map((tablet) => tablet.serial));
  }

  #cancelCodes(role) {
    void this.server.cancelLinkCodes(role).catch(() => {});
  }

  #codeButtons(role) {
    return [
      this.#button('qrNew', 'main', () => this.#linkAgain(role, this.again)),
      this.#button('cancel', 'quiet', () => this.#backToList()),
    ];
  }

  async #linkAgain(role, again) {
    if (this.busy) return;
    this.busy = true;
    this.tell('');
    try {
      const minted = await this.server.linkCodeAgain(again);
      this.again = again;
      this.#rememberTablets();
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

  /** A code nobody looks at any more must not open anything. */
  #dropCode() {
    this.adding?.close();
    this.adding = null;
    if (this.code) this.#cancelCodes(this.code.role);
    this.code = null;
  }

  async #remove(tablet) {
    const { words } = this;
    const isOnlyManager = tablet.role === 'manager' && this.#linked('manager').length === 1;
    const agreed = await ask({
      title: words.say('removeTabletTitle'),
      why: words.say(isOnlyManager ? 'removeOnlyManagerWhy' : 'removeTabletWhy', { name: tablet.name }),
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
  async #clearRemoved() {
    try {
      await this.server.forgetRemovedTablets();
      await this.refresh();
    } catch (error) {
      this.complain((error instanceof Refused && error.detail) || this.words.say('somethingWentWrong'));
    }
  }
}

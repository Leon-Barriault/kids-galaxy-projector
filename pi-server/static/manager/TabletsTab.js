import { clockTime, h, icon } from './dom.js';
import { ask } from './question.js';
import { Refused } from './RoomServer.js';

const KINDS = {
  kid: { name: 'kidTablet', why: 'kidTabletWhy', add: 'addKidTablet', steps: 'qrStepsKid' },
  manager: {
    name: 'managerTablet',
    why: 'managerTabletWhy',
    add: 'addManagerTablet',
    steps: 'qrStepsManager',
  },
};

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
    /** @type {{ role: string, again: string | null, picture: string, ends: number, before: Set<string> } | null} */
    this.code = null;
    this.busy = false;
    this.element = h('div', { class: 'single tablets', hidden: true });
    this.timer = setInterval(() => this.#tick(), 500);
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
      ...(this.code ? this.#codeView() : this.choosing ? this.#kindView() : this.#listView()),
    );
    this.#tick();
  }

  #isTheNewOne(tablet) {
    if (tablet.status !== 'linked') return false;
    return this.code.again === null
      ? !this.code.before.has(tablet.serial)
      : tablet.tablet_id === this.code.again && !this.code.before.has(tablet.serial);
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
    const { words } = this;
    const kind = (role) =>
      h(
        'button',
        { type: 'button', class: 'kind', onclick: () => this.#newCode(role, null) },
        icon('tablet'),
        h(
          'span',
          { class: 'words' },
          h('strong', {}, words.say(KINDS[role].name)),
          ' ',
          h('span', {}, words.say(KINDS[role].why)),
        ),
      );
    return [
      h('h1', {}, words.say('whichTablet')),
      h('div', { class: 'kinds' }, kind('kid'), kind('manager')),
      this.#button('cancel', 'quiet', () => {
        this.choosing = false;
        this.translate();
      }),
    ];
  }

  #codeView() {
    const { words, code } = this;
    const kind = KINDS[code.role];
    return [
      h('h1', {}, words.say(kind.add)),
      h('p', { class: 'hint' }, words.say(kind.steps)),
      h(
        'div',
        { class: 'code' },
        h('img', { src: code.picture, alt: words.say('qrCode') }),
        h(
          'div',
          {},
          h('p', { class: 'countdown' }),
          h('p', { class: 'hint once' }),
          h(
            'div',
            { class: 'answers' },
            this.#button('qrNew', 'main', () => this.#newCode(code.role, code.again)),
            this.#button('cancel', 'quiet', () => {
              this.#dropCode();
              this.translate();
            }),
          ),
        ),
      ),
    ];
  }

  #tick() {
    if (!this.code) return;
    const { words } = this;
    const left = (this.code.ends - Date.now()) / 1000;
    const say = (where, sentence) => {
      const line = this.element.querySelector(where);
      if (line && line.textContent !== sentence) line.textContent = sentence;
    };
    if (left <= 0) this.element.querySelector('.code img')?.remove();
    say('.countdown', left > 0 ? words.say('qrExpiresIn', { time: clockTime(left) }) : words.say('qrExpired'));
    say('.once', left > 0 ? `${words.say('qrOnce')} ${words.say('qrWaiting')}` : words.say('qrExpiredWhy'));
  }

  async #newCode(role, again) {
    if (this.busy) return;
    this.busy = true;
    this.tell('');
    try {
      const before = new Set(this.tablets?.map((tablet) => tablet.serial));
      const code = await (again ? this.server.linkCodeAgain(again) : this.server.linkCode(role));
      this.choosing = false;
      this.code = {
        role,
        again,
        picture: `data:image/png;base64,${code.qr_png_base64}`,
        ends: Date.now() + code.ttl_seconds * 1000,
        before,
      };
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

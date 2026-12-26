import { clockTime, h, icon } from './dom.js';

const KINDS = {
  kid: { name: 'kidTablet', why: 'kidTabletWhy', add: 'addKidTablet', steps: 'qrStepsKid' },
  manager: {
    name: 'managerTablet',
    why: 'managerTabletWhy',
    add: 'addManagerTablet',
    steps: 'qrStepsManager',
  },
};

/** One large button for each kind of tablet. */
export function kindButtons(words, roles, choose) {
  return h(
    'div',
    { class: 'kinds' },
    ...roles.map((role) =>
      h(
        'button',
        { type: 'button', class: 'kind', onclick: () => choose(role) },
        icon('tablet'),
        h(
          'span',
          { class: 'words' },
          h('strong', {}, words.say(KINDS[role].name)),
          ' ',
          h('span', {}, words.say(KINDS[role].why)),
        ),
      ),
    ),
  );
}

/** The QR code that links one tablet, what to do with it, and the time it has left. */
export class TabletCode {
  /**
   * @param {{ words: import('./messages.js').Words, role: 'kid' | 'manager',
   *   minted: { qr_png_base64: string, ttl_seconds: number }, buttons: () => HTMLElement[] }} parts
   */
  constructor({ words, role, minted, buttons }) {
    this.words = words;
    this.role = role;
    this.picture = `data:image/png;base64,${minted.qr_png_base64}`;
    this.ends = Date.now() + minted.ttl_seconds * 1000;
    this.buttons = buttons;
  }

  /** @returns {HTMLElement[]} */
  draw() {
    const { words } = this;
    const kind = KINDS[this.role];
    this.square = h('img', { src: this.picture, alt: words.say('qrCode') });
    this.countdown = h('p', { class: 'countdown' });
    this.once = h('p', { class: 'hint' });
    this.tick();
    return [
      h('h1', {}, words.say(kind.add)),
      h('p', { class: 'hint' }, words.say(kind.steps)),
      h(
        'div',
        { class: 'code' },
        this.square,
        h('div', {}, this.countdown, this.once, h('div', { class: 'answers' }, ...this.buttons())),
      ),
    ];
  }

  tick() {
    if (!this.square) return;
    const { words } = this;
    const left = (this.ends - Date.now()) / 1000;
    const say = (line, sentence) => {
      if (line.textContent !== sentence) line.textContent = sentence;
    };
    if (left <= 0) this.square.remove();
    say(this.countdown, left > 0 ? words.say('qrExpiresIn', { time: clockTime(left) }) : words.say('qrExpired'));
    say(this.once, left > 0 ? `${words.say('qrOnce')} ${words.say('qrWaiting')}` : words.say('qrExpiredWhy'));
  }
}

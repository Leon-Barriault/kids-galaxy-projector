import { h, icon } from './dom.js';
import { TimedSquare } from './TimedSquare.js';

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

/** The code that links a tablet again. That tablet has its app and its Wi-Fi already. */
export class TabletCode {
  /**
   * @param {{ words: import('./messages.js').Words, role: 'kid' | 'manager',
   *   minted: { qr_png_base64: string, ttl_seconds: number }, buttons: () => HTMLElement[] }} parts
   */
  constructor({ words, role, minted, buttons }) {
    this.words = words;
    this.role = role;
    this.square = new TimedSquare({ words, name: 'qrCode', left: 'qrExpiresIn', minted });
    this.buttons = buttons;
    this.wasOver = false;
  }

  /** @returns {(HTMLElement | false)[]} */
  draw() {
    const { words, square } = this;
    const kind = KINDS[this.role];
    const over = square.isOver;
    return [
      h('h1', {}, words.say(kind.add)),
      h('p', { class: 'hint' }, words.say(kind.steps)),
      h(
        'div',
        { class: 'code' },
        !over && square.draw(),
        h(
          'div',
          {},
          over ? h('p', { class: 'countdown' }, words.say('qrExpired')) : square.countdown,
          h('p', { class: 'hint' }, over ? words.say('qrExpiredWhy') : `${words.say('qrOnce')} ${words.say('qrWaiting')}`),
          h('div', { class: 'answers' }, ...this.buttons()),
        ),
      ),
    ];
  }

  /** True once, when the time is over. */
  tick() {
    const over = this.square.isOver;
    if (!over) this.square.tick();
    const news = over && !this.wasOver;
    this.wasOver = over;
    return news;
  }
}

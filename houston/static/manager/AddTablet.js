import { AppStep } from './AppStep.js';
import { h } from './dom.js';
import { LinkStep } from './LinkStep.js';
import { WifiStep } from './WifiStep.js';

const NAMES = { kid: 'kidDevice', manager: 'managerDevice' };

/** Everything for a new tablet or phone: the Wi-Fi, the app, and the link to the room. */
export class AddTablet {
  /**
   * @param {{
   *   words: import('./messages.js').Words,
   *   sharing: ReturnType<import('./RoomServer.js').RoomServer['sharing']>,
   *   roles: ('kid' | 'manager')[],
   *   linkCode: (role: string) => Promise<{ qr_png_base64: string, ttl_seconds: number }>,
   *   dropLinkCode?: (role: string) => void,
   *   usualWifi?: string,
   *   redraw: () => void,
   *   complain: (sentence: string) => void,
   * }} parts
   */
  constructor(parts) {
    this.words = parts.words;
    this.roles = parts.roles;
    this.redraw = parts.redraw;
    this.role = parts.roles[0];
    this.wifi = new WifiStep(parts);
    this.app = new AppStep({ ...parts, role: () => this.role });
    this.link = new LinkStep({ ...parts, role: () => this.role });
    this.sharing = parts.sharing;
  }

  /** What the room has now. Throws when the server refuses. */
  async look() {
    const askedAt = performance.now();
    const role = this.role;
    // While this page asks, a new tablet of this kind may ask to join. Nobody else can.
    const [news, { requests }] = await Promise.all([this.sharing.look(), this.sharing.watchForTablets(role)]);
    const changed = [
      this.wifi.update(news, askedAt),
      this.app.update(news, askedAt),
      role === this.role && this.link.update(requests),
    ];
    if (changed.includes(true)) this.redraw();
  }

  tick() {
    const over = [this.app.tick(), this.link.tick()];
    if (over.includes(true)) this.redraw();
  }

  /** A code nobody looks at any more must not open anything. */
  close() {
    this.app.close();
    this.link.close();
  }

  /** @returns {(HTMLElement | false)[]} */
  draw() {
    const { words } = this;
    const steps = [this.wifi, this.app, this.link];
    const next = steps.find((step) => !step.isDone);
    return [
      h('h1', {}, words.say('addTablet')),
      h('p', { class: 'hint' }, words.say('addTabletWhy')),
      this.roles.length > 1 &&
        h('div', { class: 'choice', role: 'group' }, ...this.roles.map((role) => this.#choice(role))),
      h('ol', { class: 'steps' }, ...steps.map((step, index) => this.#card(step, index + 1, step === next))),
    ];
  }

  /** The next step has the golden button. The others can be pressed too: some tablets need only one. */
  #card(step, number, isNext) {
    return h(
      'li',
      { class: step.isOn ? 'step on' : 'step' },
      h('h2', {}, h('span', { class: 'number', 'aria-hidden': 'true' }, String(number)), this.words.say(step.title)),
      ...step.draw(isNext ? 'main' : 'later'),
    );
  }

  #choice(role) {
    return h(
      'button',
      {
        type: 'button',
        'aria-pressed': String(role === this.role),
        onclick: () => {
          if (role === this.role) return;
          this.close();
          this.role = role;
          this.redraw();
        },
      },
      this.words.say(NAMES[role]),
    );
  }
}

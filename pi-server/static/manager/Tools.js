import { h, icon } from './dom.js';
import { HealthTab } from './HealthTab.js';
import { PlanetPictures } from './PlanetPictures.js';
import { PlanetsTab } from './PlanetsTab.js';
import { dropQuestions } from './question.js';
import { SkyTab } from './SkyTab.js';
import { TabletsTab } from './TabletsTab.js';

const TABS = {
  planets: PlanetsTab,
  sky: SkyTab,
  health: HealthTab,
  tablets: TabletsTab,
};

/** The open page: what the adult can do in the room. */
export class Tools {
  /**
   * @param {{
   *   words: import('./messages.js').Words,
   *   server: import('./RoomServer.js').RoomServer,
   *   galaxy: () => string,
   *   languageButton: () => HTMLElement,
   *   onLock: () => void,
   * }} parts
   */
  constructor({ words, server, galaxy, languageButton, onLock }) {
    this.words = words;
    this.server = server;
    this.languageButton = languageButton;
    this.onLock = onLock;
    /** @type {boolean | null} */
    this.wallConnected = null;
    this.message = h('p', { class: 'message', role: 'status' });
    this.complaint = h('p', { class: 'message complaint', role: 'alert' });
    this.parts = {
      words,
      server,
      galaxy,
      pictures: new PlanetPictures(server),
      tell: (sentence) => this.#say(sentence, ''),
      complain: (sentence) => this.#say('', sentence),
    };
    this.opened = 'planets';
    /** @type {PlanetsTab | SkyTab | HealthTab | TabletsTab} */
    this.tab = new PlanetsTab(this.parts);
    this.element = h('div', { class: 'tools' });
    this.translate();
  }

  close() {
    dropQuestions();
    this.tab.close();
    this.element.replaceChildren();
    for (const sheet of document.querySelectorAll('.card-to-print')) sheet.remove();
  }

  translate() {
    const { words } = this;
    this.wall = h('span', { class: 'wall' });
    this.#say('', '');
    this.tab.translate();
    this.element.replaceChildren(
      h(
        'header',
        {},
        h('div', { class: 'brand' }, icon('planet'), words.say('title')),
        h(
          'nav',
          { 'aria-label': words.say('tabs') },
          ...Object.keys(TABS).map((name) =>
            h(
              'button',
              {
                type: 'button',
                'aria-current': name === this.opened && 'page',
                onclick: () => this.#open(name),
              },
              words.say(name),
            ),
          ),
        ),
        h(
          'div',
          { class: 'corner' },
          this.wall,
          this.languageButton(),
          h(
            'button',
            { type: 'button', class: 'quiet', onclick: this.onLock },
            icon('lock'),
            words.say('lock'),
          ),
        ),
      ),
      h('main', {}, h('div', { class: 'messages' }, this.message, this.complaint), this.tab.element),
    );
    this.#drawWall();
  }

  /** Look at the room again. Rejects when the server does not answer. */
  async update() {
    const health = await this.server.health();
    this.wallConnected = health.wall_connected;
    this.#drawWall();
    await this.tab.refresh(health);
  }

  #open(name) {
    if (name === this.opened) return;
    this.tab.close();
    this.opened = name;
    this.tab = new TABS[name](this.parts);
    this.translate();
    /** @type {HTMLElement | null} */ (this.element.querySelector('[aria-current]'))?.focus();
    void this.update().catch(() => {});
  }

  #drawWall() {
    if (this.wallConnected === null) return;
    this.wall.className = `wall ${this.wallConnected ? 'on' : 'off'}`;
    this.wall.replaceChildren(
      icon(this.wallConnected ? 'wall-on' : 'wall-off'),
      this.words.say(this.wallConnected ? 'wallConnected' : 'wallNotConnected'),
    );
  }

  #say(message, complaint) {
    this.message.textContent = message;
    this.complaint.textContent = complaint;
  }
}

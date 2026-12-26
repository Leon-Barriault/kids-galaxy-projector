import { h, icon } from './dom.js';
import { PlanetPictures } from './PlanetPictures.js';
import { PlanetsTab } from './PlanetsTab.js';
import { dropQuestions } from './question.js';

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
    this.pictures = new PlanetPictures(server);
    /** @type {boolean | null} */
    this.wallConnected = null;
    this.message = h('p', { class: 'message', role: 'status' });
    this.complaint = h('p', { class: 'message complaint', role: 'alert' });
    this.tab = new PlanetsTab({
      words,
      server,
      pictures: this.pictures,
      galaxy,
      tell: (sentence) => this.#say(sentence, ''),
      complain: (sentence) => this.#say('', sentence),
      refresh: () => this.update(),
    });
    this.element = h('div', { class: 'tools' });
    this.translate();
  }

  close() {
    dropQuestions();
    this.pictures.forget();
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
          h('button', { type: 'button', 'aria-current': 'page' }, words.say('planets')),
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
    const [planets, onTheWall, health] = await Promise.all([
      this.server.planets(),
      this.server.planetsOnTheWall(),
      this.server.health(),
    ]);
    this.wallConnected = health.wall_connected;
    this.#drawWall();
    this.tab.update(planets, onTheWall);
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

import { h, icon } from './dom.js';
import { printCard, saveModel } from './exports.js';
import { ask } from './question.js';

const SHAPES = {
  classic: 'shapeClassic',
  ringed: 'shapeRinged',
  cratered: 'shapeCratered',
  spiky: 'shapeSpiky',
};

/** See the planets, print one, save it, remove it, erase the names, clear the wall. */
export class PlanetsTab {
  /**
   * @param {{
   *   words: import('./messages.js').Words,
   *   server: import('./RoomServer.js').RoomServer,
   *   pictures: import('./PlanetPictures.js').PlanetPictures,
   *   galaxy: () => string,
   *   tell: (sentence: string) => void,
   *   complain: (sentence: string) => void,
   * }} parts
   */
  constructor({ words, server, pictures, galaxy, tell, complain }) {
    this.words = words;
    this.server = server;
    this.pictures = pictures;
    this.galaxy = galaxy;
    this.tell = tell;
    this.complain = complain;
    this.open = true;
    /** @type {any[] | null} null until the first answer. */
    this.planets = null;
    /** @type {Set<string>} */
    this.onWall = new Set();
    /** @type {string | null} */
    this.chosenId = null;
    /** @type {string | null} what is being prepared: 'print' or 'model' */
    this.preparing = null;
    /** @type {Map<string, HTMLElement>} */
    this.cards = new Map();
    this.element = h('div', { class: 'planets' });
    this.translate();
  }

  translate() {
    const { words } = this;
    this.cards.clear();
    this.heading = h('h1', {});
    this.eraseButton = this.#button('eraseNames', 'quiet', () => this.#eraseNames());
    this.clearButton = this.#button('clearAll', 'quiet danger', () => this.#clearAll());
    this.wallGrid = h('div', { class: 'grid' });
    this.olderGrid = h('div', { class: 'grid' });
    this.older = h(
      'section',
      { class: 'older', 'aria-labelledby': 'older-title' },
      h('h2', { id: 'older-title' }, words.say('olderPlanets')),
      (this.olderWhy = h('p', {})),
      this.olderGrid,
    );
    this.chosenPicture = /** @type {HTMLImageElement} */ (h('img', { alt: '' }));
    this.chosenName = h('h2', { tabindex: -1 });
    this.chosenShape = h('p', {});
    this.printButton = this.#button('printCard', 'main', () => this.#print(), 'printer');
    this.modelButton = this.#button('saveModel', '', () => this.#saveModel());
    this.removeButton = this.#button('removePlanet', 'quiet danger', () => this.#remove());
    this.aside = h(
      'aside',
      { class: 'chosen' },
      h('div', { class: 'portrait' }, this.chosenPicture),
      this.chosenName,
      this.chosenShape,
      this.printButton,
      this.modelButton,
      this.removeButton,
    );
    this.element.replaceChildren(
      h(
        'div',
        { class: 'gallery' },
        h(
          'div',
          { class: 'headline' },
          this.heading,
          h('div', { class: 'headline-tools' }, this.eraseButton, this.clearButton),
        ),
        this.wallGrid,
        this.older,
      ),
      this.aside,
    );
    this.#draw();
  }

  async refresh() {
    const [planets, onTheWall] = await Promise.all([
      this.server.planets(),
      this.server.planetsOnTheWall(),
    ]);
    if (!this.open) return;
    this.planets = planets;
    this.onWall = new Set(onTheWall.map((planet) => planet.id));
    this.pictures.want(planets);
    this.#draw();
  }

  /** An answer that is still on its way must not bring names back. */
  close() {
    this.open = false;
    this.pictures.forget();
  }

  get #chosen() {
    return this.planets?.find((planet) => planet.id === this.chosenId) ?? null;
  }

  #draw() {
    const { words } = this;
    const planets = this.planets;
    this.element.hidden = planets === null;
    if (planets === null) return;
    if (!this.#chosen) this.chosenId = planets[0]?.id ?? null;
    const wall = planets.filter((planet) => this.onWall.has(planet.id));
    const older = planets.filter((planet) => !this.onWall.has(planet.id));
    this.heading.textContent = !planets.length
      ? words.say('noPlanets')
      : wall.length === 1
        ? words.say('planetOnWall')
        : words.say('planetsOnWall', { count: wall.length });
    this.#fill(this.wallGrid, wall);
    this.#fill(this.olderGrid, older);
    for (const [id, card] of this.cards) {
      if (planets.some((planet) => planet.id === id)) continue;
      card.remove();
      this.cards.delete(id);
    }
    this.older.hidden = older.length === 0;
    this.olderWhy.textContent = words.say('olderPlanetsWhy', { count: wall.length });
    this.clearButton.hidden = planets.length === 0;
    this.eraseButton.hidden = !planets.some((planet) => planet.name);
    this.#drawChosen();
  }

  /** Cards stay in place between two looks, so the focus does not get lost. */
  #fill(grid, planets) {
    planets.forEach((planet, index) => {
      let card = this.cards.get(planet.id);
      if (!card) {
        card = this.#card(planet.id);
        this.cards.set(planet.id, card);
      }
      const name = this.#nameOf(planet);
      const shape = planet.name ? this.#shapeOf(planet) : '';
      card.querySelector('.name').textContent = name;
      card.querySelector('.shape').textContent = shape;
      card.setAttribute('aria-pressed', String(planet.id === this.chosenId));
      this.pictures.show(card.querySelector('img'), planet);
      if (grid.children[index] !== card) grid.insertBefore(card, grid.children[index] ?? null);
    });
  }

  #card(id) {
    return h(
      'button',
      { type: 'button', class: 'planet', onclick: (event) => this.#choose(id, event.detail === 0) },
      h('img', { alt: '' }),
      h('span', { class: 'name' }),
      ' ',
      h('span', { class: 'shape' }),
    );
  }

  #choose(id, byKeyboard) {
    this.chosenId = id;
    this.#draw();
    // On a small or zoomed page the tools are below all the planets, and with a
    // keyboard they are after them. Go there instead of making people search.
    const { top, bottom } = this.printButton.getBoundingClientRect();
    if (byKeyboard || top < 0 || bottom > window.innerHeight) {
      this.aside.scrollIntoView({ block: 'start' });
      this.chosenName.focus({ preventScroll: true });
    }
  }

  #drawChosen() {
    const planet = this.#chosen;
    this.aside.hidden = !planet;
    if (!planet) return;
    this.pictures.show(this.chosenPicture, planet);
    this.chosenName.textContent = this.#nameOf(planet);
    this.chosenShape.textContent = planet.name ? this.#shapeOf(planet) : '';
    const busy = this.preparing !== null;
    this.printButton.toggleAttribute('disabled', busy);
    this.modelButton.toggleAttribute('disabled', busy);
  }

  #shapeOf(planet) {
    return this.words.say(SHAPES[planet.style] ?? SHAPES.classic);
  }

  #nameOf(planet) {
    return planet.name || this.#shapeOf(planet);
  }

  #button(word, look, onclick, picture = '') {
    return h(
      'button',
      { type: 'button', class: look, onclick },
      picture && icon(picture),
      this.words.say(word),
    );
  }

  #print() {
    const planet = this.#chosen;
    if (!planet) return;
    void this.#prepare('print', 'printPreparing', async () => {
      const card = await this.server.card(planet.id);
      this.tell('');
      await printCard(card, `${this.#nameOf(planet)} - Kids Galaxy`);
    });
  }

  #saveModel() {
    const planet = this.#chosen;
    if (!planet) return;
    void this.#prepare('model', 'modelPreparing', async () => {
      saveModel(await this.server.model(planet.id), planet);
      this.tell('');
    });
  }

  async #prepare(what, sentence, work) {
    if (this.preparing) return;
    this.preparing = what;
    this.tell(this.words.say(sentence));
    this.#drawChosen();
    try {
      await work();
    } catch {
      this.tell('');
      this.complain(this.words.say('exportFailed'));
    } finally {
      this.preparing = null;
      this.#drawChosen();
    }
  }

  async #remove() {
    const { words } = this;
    const galaxy = this.galaxy();
    const planet = this.#chosen;
    if (!planet) return;
    const agreed = await ask({
      title: words.say('removeTitle'),
      why: planet.name
        ? words.say('removeNamed', { name: planet.name, galaxy })
        : words.say('removeUnnamed', { galaxy }),
      yes: words.say('remove'),
      no: words.say('cancel'),
    });
    if (!agreed) return;
    await this.#change(async () => {
      await this.server.removePlanet(planet.id);
      return planet.name
        ? words.say('removedNamed', { name: planet.name })
        : words.say('removedUnnamed');
    });
  }

  async #eraseNames() {
    const { words } = this;
    const agreed = await ask({
      title: words.say('eraseTitle'),
      why: words.say('eraseWhy'),
      yes: words.say('eraseNames'),
      no: words.say('keepThem'),
    });
    if (!agreed) return;
    await this.#change(async () => {
      await this.server.eraseNames();
      return words.say('namesErased');
    });
  }

  async #clearAll() {
    const { words } = this;
    const galaxy = this.galaxy();
    const agreed = await ask({
      title: words.say('clearTitle'),
      why: words.say('clearWhy', { count: this.planets?.length ?? 0, galaxy }),
      yes: words.say('clearAll'),
      no: words.say('keepThem'),
    });
    if (!agreed) return;
    await this.#change(async () => {
      const { removed } = await this.server.clearPlanets();
      return words.say('cleared', { count: removed });
    });
  }

  async #change(work) {
    try {
      this.tell(await work());
      await this.refresh();
    } catch {
      this.complain(this.words.say('somethingWentWrong'));
    }
  }
}

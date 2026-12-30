import { h } from './dom.js';
import { SkyChooser } from './SkyChooser.js';

const LOOKS = [
  ['front-view', 'lookDrawing'],
  ['classic', 'lookClassic'],
];
const HOW_OFTEN = [
  ['rare', 'rare'],
  ['normal', 'normal'],
  ['frequent', 'frequent'],
];

/** In seconds. 0 is for as long as it is the newest. */
const NAME_STAYS = [
  [10, 'tenSeconds'],
  [30, 'halfMinute'],
  [60, 'oneMinute'],
  [300, 'fiveMinutes'],
  [0, 'always'],
];

/** The theme of the sky, the look of the planets and what moves on the wall. */
export class SkyTab {
  /**
   * @param {{
   *   words: import('./messages.js').Words,
   *   server: import('./RoomServer.js').RoomServer,
   *   complain: (sentence: string) => void,
   * }} parts
   */
  constructor({ words, server, complain }) {
    this.words = words;
    this.server = server;
    this.complain = complain;
    /** @type {any} What the server has. null until the first answer. */
    this.settings = null;
    /** @type {any} What was just pressed and is still on its way. */
    this.wanted = null;
    /** @type {any} What the calendar shows today, and what comes. */
    this.calendar = null;
    this.themeNow = 'default';
    this.saving = false;
    this.element = /** @type {HTMLElement} */ (h('div', { class: 'planets sky', hidden: true }));
    this.translate();
  }

  async refresh() {
    const state = await this.server.behavior();
    // An answer from before the last press would jump back and forth.
    if (this.saving) return;
    this.#take(state);
    this.#draw();
  }

  close() {}

  translate() {
    const { words } = this;
    /** Each control repeats itself from the settings after every change. */
    this.controls = [];
    this.sky = new SkyChooser({ words, change: (patch) => void this.#change(patch) });
    this.element.replaceChildren(
      this.sky.element,
      h(
        'aside',
        { class: 'side' },
        h('h2', {}, words.say('planetLook')),
        this.#looks(),
        h('p', { class: 'hint' }, words.say('planetLookWhy')),
        h('h2', {}, words.say('onTheWall')),
        this.#switch('calm_mode', () => ['calmSky', 'calmSkyWhy']),
        this.#switch('clean_wall', () => ['cleanWall', 'cleanWallWhy']),
        this.#newestName(),
        this.#switch('planet_visits', () => ['planetVisits', 'planetVisitsWhy']),
        this.#switch('ambient_effects', () => ['ambient', 'ambientWhy']),
        this.#switch('asteroid_belt_enabled', (easter) =>
          easter ? ['eggBelt', 'eggBeltWhy'] : ['asteroidBelt', 'asteroidBeltWhy'],
        ),
        this.#switch('comets_enabled', () => ['comets', 'cometsWhy'], 'comet_frequency'),
        this.#switch(
          'flyby_asteroids_enabled',
          (easter) => (easter ? ['eggFlybys', 'eggFlybysWhy'] : ['flybys', 'flybysWhy']),
          'flyby_frequency',
        ),
        h('h2', {}, words.say('wallLanguage')),
        this.#choice('wallLanguage', 'projector_language', [
          ['en', 'english'],
          ['fr', 'french'],
        ]),
      ),
    );
    this.#draw();
  }

  /** What the page shows: the last press wins over the server's last word. */
  get #shown() {
    return this.wanted ?? this.settings;
  }

  #take(state) {
    this.settings = state.settings;
    this.calendar = state.calendar;
    this.themeNow = state.effective.theme;
  }

  #draw() {
    this.element.hidden = this.settings === null;
    if (this.settings === null) return;
    this.sky.draw(this.#shown, this.calendar);
    for (const control of this.controls) control(this.#shown);
  }

  /** Show it at once, then send it. Several quick presses go out as one. */
  async #change(patch) {
    if (this.settings === null) return;
    this.wanted = { ...this.#shown, ...patch };
    this.#draw();
    if (this.saving) return;
    this.saving = true;
    try {
      while (this.wanted) {
        const sent = this.wanted;
        const state = await this.server.changeBehavior(sent);
        if (this.wanted === sent) this.wanted = null;
        this.#take(state);
      }
    } catch {
      this.wanted = null;
      this.complain(this.words.say('settingFailed'));
    } finally {
      this.saving = false;
      this.#draw();
    }
  }

  #looks() {
    const row = h('div', { class: 'looks', role: 'group', 'aria-label': this.words.say('planetLook') });
    for (const [value, name] of LOOKS) {
      const card = h(
        'button',
        {
          type: 'button',
          class: 'look',
          title: this.words.say(`${name}Why`),
          onclick: () => this.#change({ planet_rendering: value }),
        },
        h('img', { src: new URL(`looks/${value}.webp`, import.meta.url).href, alt: '' }),
        this.words.say(name),
      );
      this.controls.push((settings) => {
        card.setAttribute('aria-pressed', String(settings.planet_rendering === value));
      });
      row.append(card);
    }
    return row;
  }

  /** A few answers side by side, one of them chosen. */
  #choice(title, setting, options, about = {}) {
    const row = h('div', { class: 'choice', role: 'group', 'aria-label': this.words.say(title, about) });
    for (const [value, name] of options) {
      const button = h(
        'button',
        { type: 'button', onclick: () => this.#change({ [setting]: value }) },
        this.words.say(name),
      );
      this.controls.push((settings) => {
        button.setAttribute('aria-pressed', String(settings[setting] === value));
      });
      row.append(button);
    }
    return row;
  }

  /** How long the newest planet is named. A clean wall names nobody. */
  #newestName() {
    const { words } = this;
    const row = h(
      'div',
      { class: 'switch-row' },
      h(
        'p',
        { class: 'words' },
        h('strong', {}, words.say('newestName')),
        ' ',
        h('span', {}, words.say('newestNameWhy')),
      ),
      this.#choice('newestName', 'newest_name_seconds', NAME_STAYS),
    );
    this.controls.push((settings) => {
      row.hidden = settings.clean_wall;
    });
    return row;
  }

  /** @param {(easter: boolean) => string[]} wording at Easter the rocks become eggs */
  #switch(setting, wording, often = '') {
    const name = h('strong', {});
    const why = h('span', {});
    const button = h(
      'button',
      {
        type: 'button',
        class: 'switch',
        role: 'switch',
        onclick: () => this.#change({ [setting]: !this.#shown[setting] }),
      },
      h('span', { class: 'words' }, name, ' ', why),
      h('span', { class: 'knob' }),
    );
    const frequency =
      often && this.#choice('howOften', often, HOW_OFTEN, { what: this.words.say(wording(false)[0]) });
    this.controls.push((settings) => {
      const [title, hint] = wording(this.themeNow === 'easter');
      name.textContent = this.words.say(title);
      why.textContent = this.words.say(hint);
      button.setAttribute('aria-checked', String(settings[setting]));
      if (frequency) frequency.hidden = !settings[setting];
    });
    return h('div', { class: 'switch-row' }, button, frequency);
  }
}

import { h } from './dom.js';
import { dayOf, daysFromTo } from './HolidayDates.js';
import { provinceList } from './Provinces.js';

/** In the order of the year. The last three are not tied to a day. */
const THEMES = [
  ['new-year', 'themeNewYear'],
  ['valentine', 'themeValentine'],
  ['family-day', 'themeFamilyDay'],
  ['saint-patrick', 'themeSaintPatrick'],
  ['easter', 'themeEaster'],
  ['fete-nationale', 'themeFeteNationale'],
  ['canada-day', 'themeCanadaDay'],
  ['thanksgiving', 'themeThanksgiving'],
  ['halloween', 'themeHalloween'],
  ['remembrance-day', 'themeRemembrance'],
  ['christmas', 'themeChristmas'],
  ['birthday', 'themeBirthday'],
  ['default', 'themeDefault'],
  ['night-sky', 'themeNightSky'],
];
const NAMES = new Map(THEMES.map(([theme, name]) => [theme, name]));
const MODES = [
  ['auto', 'themeAuto'],
  ['manual', 'themeManual'],
  ['today', 'themeToday'],
];
const MOST_LETTERS = 40;

/** Which sky the wall shows: the one of the calendar, one chosen by hand, or one for today only. */
export class SkyChooser {
  /**
   * @param {{
   *   words: import('./messages.js').Words,
   *   change: (patch: Record<string, unknown>) => void,
   * }} parts
   */
  constructor({ words, change }) {
    this.words = words;
    this.change = change;
    /** @type {any} */
    this.settings = null;
    /** @type {any} What the calendar shows today, and what comes. */
    this.calendar = null;
    /** "Today only" was pressed, and no sky yet. */
    this.isChoosing = false;
    this.element = this.#build();
  }

  /** @returns {'auto' | 'manual' | 'today'} */
  get mode() {
    return this.settings.today_only || this.isChoosing ? 'today' : this.settings.mode;
  }

  draw(settings, calendar) {
    this.settings = settings;
    this.calendar = calendar;
    if (settings.today_only) this.isChoosing = false;
    this.#redraw();
  }

  #redraw() {
    const { mode, settings } = this;
    this.modes.forEach((button, value) => button.setAttribute('aria-pressed', String(value === mode)));
    this.sentence.textContent = this.#sentence(mode);
    this.hint.textContent = this.#hint(mode);
    this.cards.forEach((card, theme) => this.#drawCard(card, theme, mode));
    this.region.hidden = mode !== 'auto';
    this.provinces.value = settings.region;
    this.note.hidden = mode !== 'today';
    this.why.textContent = this.words.say(settings.clean_wall ? 'wallWordsHidden' : 'wallWordsWhy');
    // Nobody's half-written words are taken away by an answer of the room.
    if (document.activeElement !== this.field && !this.isChoosing) {
      this.field.value = settings.today_only?.words ?? '';
    }
  }

  #build() {
    const { words } = this;
    this.modes = new Map(
      MODES.map(([mode, name]) => [
        mode,
        h('button', { type: 'button', onclick: () => this.#choose(mode) }, words.say(name)),
      ]),
    );
    this.sentence = h('p', { class: 'now' });
    this.hint = h('p', { class: 'hint' });
    this.cards = new Map(THEMES.map(([theme, name]) => [theme, this.#card(theme, name)]));
    return h(
      'section',
      { class: 'gallery', 'aria-labelledby': 'theme-title' },
      h(
        'div',
        { class: 'headline' },
        h('h1', { id: 'theme-title' }, words.say('theme')),
        h('div', { class: 'choice', role: 'group', 'aria-label': words.say('theme') }, ...this.modes.values()),
      ),
      h('div', {}, this.sentence, this.hint),
      this.#wallWords(),
      h('div', { class: 'themes' }, ...[...this.cards.values()].map(({ button }) => button)),
      this.#provinces(),
    );
  }

  /** One line for the wall. A name in it is forgotten at midnight, like the sky. */
  #wallWords() {
    const { words } = this;
    this.field = /** @type {HTMLInputElement} */ (
      h('input', {
        id: 'wall-words',
        type: 'text',
        maxlength: MOST_LETTERS,
        autocomplete: 'off',
        placeholder: words.say('wallWordsExample'),
        'aria-describedby': 'wall-words-why',
        onchange: () => this.settings.today_only && this.#today(this.settings.today_only.theme),
      })
    );
    this.why = h('p', { class: 'hint', id: 'wall-words-why' });
    this.note = h(
      'div',
      { class: 'wall-words', hidden: true },
      h('label', { for: 'wall-words' }, words.say('wallWords')),
      this.field,
      this.why,
    );
    return this.note;
  }

  #provinces() {
    const { words } = this;
    this.provinces = provinceList(words, { id: 'region', choose: (region) => this.change({ region }) });
    this.region = h('p', { class: 'region' }, h('label', { for: 'region' }, words.say('region')), this.provinces);
    return this.region;
  }

  #card(theme, name) {
    const badge = h('span', { class: 'badge' });
    const dates = h('span', { class: 'dates' });
    const button = h(
      'button',
      { type: 'button', class: 'theme', onclick: () => this.#press(theme) },
      h('img', { src: new URL(`themes/${theme}.webp`, import.meta.url).href, alt: '' }),
      badge,
      h('span', { class: 'name' }, this.words.say(name), dates),
    );
    return { button, badge, dates };
  }

  /** By the calendar a card is a holiday that can be turned off. Otherwise it is a sky to choose. */
  #drawCard({ button, badge, dates }, theme, mode) {
    const { settings, calendar, words } = this;
    const comes = mode === 'auto' && calendar.holidays.find((holiday) => holiday.theme === theme);
    const isNow = mode === 'auto' && calendar.now?.theme === theme;
    const isOn = {
      auto: () => settings.enabled_themes.includes(theme),
      manual: () => settings.manual_theme === theme,
      today: () => settings.today_only?.theme === theme,
    }[mode]();
    // A birthday has no date, and not every province has every holiday.
    button.hidden = mode === 'auto' && !comes;
    button.setAttribute('aria-pressed', String(isOn));
    const isPicked = mode === 'auto' ? isNow : isOn;
    button.className = `theme ${isPicked ? 'picked' : mode === 'auto' && !isOn ? 'skipped' : ''}`;
    badge.textContent = mode !== 'auto' || (isOn && !isNow) ? '' : words.say(isNow ? 'themeNow' : 'themeSkipped');
    dates.textContent = comes ? daysFromTo(comes.from, comes.until, words.language) : '';
  }

  #choose(mode) {
    this.isChoosing = mode === 'today' && !this.settings.today_only;
    if (mode === 'today') this.#redraw();
    else this.change({ mode, today_only: null });
  }

  #press(theme) {
    const { mode, settings } = this;
    if (mode === 'today') {
      this.#today(theme);
    } else if (mode === 'manual') {
      this.change({ manual_theme: theme });
    } else {
      const { enabled_themes: enabled } = settings;
      this.change({
        enabled_themes: enabled.includes(theme) ? enabled.filter((one) => one !== theme) : [...enabled, theme],
      });
    }
  }

  /** The room knows which day it is there. */
  #today(theme) {
    this.isChoosing = false;
    this.change({ today_only: { theme, words: this.field.value } });
  }

  #sentence(mode) {
    const { settings, words } = this;
    if (mode === 'manual') return words.say('themeManualWhy');
    if (mode === 'today') {
      return settings.today_only
        ? words.say('todayUntil', { theme: this.#name(settings.today_only.theme) })
        : words.say('todayChoose');
    }
    const { now, next } = this.calendar;
    const today = now
      ? words.say('calendarNow', { theme: this.#name(now.theme), day: dayOf(now.until, words.language) })
      : words.say('calendarEveryday');
    const later = next
      ? words.say('calendarNext', { theme: this.#name(next.theme), day: dayOf(next.from, words.language) })
      : '';
    return `${today} ${later}`.trim();
  }

  #hint(mode) {
    if (mode === 'auto') return this.words.say('calendarWhy');
    const chosen = mode === 'manual' ? this.settings.manual_theme : this.settings.today_only?.theme;
    return chosen === 'remembrance-day' ? this.words.say('themeRemembranceWhy') : '';
  }

  #name(theme) {
    return this.words.say(NAMES.get(theme) ?? 'themeDefault');
  }
}

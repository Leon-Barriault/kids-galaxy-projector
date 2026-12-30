import { AddTablet } from '../manager/AddTablet.js';
import { h, icon } from '../manager/dom.js';
import { Refused } from '../manager/RoomServer.js';
import { CARDS } from './SetupCards.js';

const STEPS = {
  language: 'setupStepLanguage',
  network: 'setupStepNetwork',
  manager: 'setupStepManager',
  kids: 'setupStepKids',
  ready: 'setupStepReady',
};
const ORDER = Object.keys(STEPS);
const REMEMBERED_CODE = 'kids-galaxy-setup-code';
const KEYBOARD_STOPS = 'a, button, input, select, [tabindex]';

/**
 * Guided first-run page of the room computer. Codes stay on this computer.
 */
export class SetupScreen {
  /**
   * @param {{
   *   words: import('../manager/messages.js').Words,
   *   server: import('../manager/RoomServer.js').RoomServer,
   *   languageButton: () => HTMLElement,
   *   onLanguage: () => void,
   * }} parts
   */
  constructor({ words, server, languageButton, onLanguage }) {
    this.words = words;
    this.server = server;
    this.languageButton = languageButton;
    this.onLanguage = onLanguage;
    /** The last word of the server. @type {any} */
    this.status = null;
    /** What was changed on this page and is not saved yet. @type {Record<string, unknown>} */
    this.draft = {};
    /** The steps for a new tablet. @type {AddTablet | null} */
    this.adding = null;
    this.news = '';
    this.newsIsBad = false;
    this.busy = false;
    this.setupCode = rememberedCode();
    this.nameField = field({
      id: 'setup-system-name',
      maxlength: 63,
      oninput: () => {
        this.draft.system_name = this.nameField.value;
      },
    });
    this.codeField = field({ id: 'setup-code', autocapitalize: 'characters', maxlength: 16 });
    this.element = h('main', { class: 'pin-screen setup' });
    this.timer = setInterval(() => this.adding?.tick(), 500);
    this.translate();
  }

  close() {
    clearInterval(this.timer);
  }

  /** News from the server, every few seconds. What is typed or open here stays as it is. */
  update(status) {
    const before = this.status;
    this.status = status;
    if (!('language' in this.draft)) this.words.applyRoomLanguage(status.language);
    if (!status.unlocked) this.#rememberCode('');
    if (this.adding && status.tablets_linked > (before?.tablets_linked ?? 0)) {
      this.#stopAdding();
      this.#tell('setupDone');
    }
    void this.#lookAgain();
    if (JSON.stringify(before) === JSON.stringify(status)) return;
    this.translate();
    if (before && before.step !== status.step) this.#arrive();
  }

  translate() {
    keepFocus(this.element, () =>
      this.element.replaceChildren(...(this.adding ? [this.#addView()] : this.#page())),
    );
  }

  /** A new card is read from its title, wherever the button of the last one was. */
  #arrive() {
    window.scrollTo(0, 0);
    /** @type {HTMLElement | null} */ (this.element.querySelector('.setup-card h2'))?.focus({ preventScroll: true });
  }

  #page() {
    const { words, status } = this;
    if (!status) return [];
    return [
      h(
        'div',
        { class: 'setup-side' },
        h('h1', {}, words.say('setupWizardTitle')),
        h('p', { class: 'why' }, words.say('setupWhy')),
        h('ol', { class: 'setup-steps' }, ...ORDER.map((step, index) => this.#stepLine(step, index))),
        this.languageButton(),
      ),
      h(
        'section',
        { class: 'setup-card', 'aria-labelledby': 'setup-step' },
        h('h2', { id: 'setup-step', tabindex: '-1' }, words.say(this.#title())),
        h('p', { class: this.newsIsBad ? 'complaint' : 'good', role: 'status' }, this.news && words.say(this.news)),
        ...CARDS[status.step](this.#desk()),
        this.#nav(),
      ),
    ];
  }

  #title() {
    const { step, problems, manager_linked: linked, wall_connected: wall } = this.status;
    if (step !== 'ready') return STEPS[step];
    return problems.length === 0 && linked && wall ? 'setupReadyTitle' : 'setupAlmostTitle';
  }

  /** A step that was passed can be opened again. Once the room was ready, every step can. */
  #stepLine(step, index) {
    const { words, status } = this;
    const here = ORDER.indexOf(status.step);
    const passed = index < here || (status.finished && index !== here);
    const done = passed && this.#isDone(step);
    const label = words.say(STEPS[step]);
    const sign = h('span', { class: 'number', 'aria-hidden': 'true' }, done ? icon('check') : String(index + 1));
    return h(
      'li',
      { class: index === here ? 'on' : done ? 'done' : '', 'aria-current': index === here && 'step' },
      passed
        ? h('button', { type: 'button', onclick: () => this.#save({ step }) }, sign, label)
        : h('span', {}, sign, label),
    );
  }

  /** Nobody has to link a tablet to go on, so a tick needs more than having been here. */
  #isDone(step) {
    const { status } = this;
    if (step === 'network') return status.problems.length === 0;
    if (step === 'manager') return status.manager_linked;
    if (step === 'kids') return status.kid_linked;
    return true;
  }

  /** What the cards need. Unsaved choices win over the last word of the server. */
  #desk() {
    const status = { ...this.status, ...this.draft };
    if (document.activeElement !== this.nameField) this.nameField.value = status.system_name;
    return {
      words: this.words,
      status,
      nameField: this.nameField,
      codeField: this.codeField,
      hasCode: this.setupCode !== '',
      change: (name, value) => {
        this.draft[name] = value;
        this.translate();
      },
      speak: (language) => {
        this.draft.language = language;
        this.words.language = language;
        this.onLanguage();
      },
      link: (role) => void this.#link(role),
      go: (step) => void this.#save({ step }),
    };
  }

  #nav() {
    const { words, status } = this;
    const here = ORDER.indexOf(status.step);
    const go = (name, look, step) =>
      h('button', { type: 'button', class: look, onclick: () => this.#save({ step }) }, words.say(name));
    return h(
      'div',
      { class: 'setup-nav' },
      here > 0 && go('setupBack', 'quiet', ORDER[here - 1]),
      here < ORDER.length - 1 && go('setupNext', 'main', ORDER[here + 1]),
    );
  }

  #answers(changes) {
    const { status, draft } = this;
    return {
      language: status.step === 'language' ? this.words.language : status.language,
      system_name: String(draft.system_name ?? '').trim() || status.system_name,
      timezone: draft.timezone ?? status.timezone,
      region: draft.region ?? status.region,
      calm_sky: draft.calm_sky ?? status.calm_sky,
      network_mode: draft.network_mode ?? status.network_mode,
      finished: status.finished,
      ...changes,
    };
  }

  async #save(changes) {
    await this.#oneAtATime(async () => {
      try {
        const saved = await this.server.saveSetupWizard(this.#answers(changes));
        this.draft = {};
        this.#tell('');
        this.update(saved);
        this.translate();
      } catch {
        this.#complain('setupSaveFailed');
      }
    });
  }

  /**
   * The setup code opens the steps for a tablet. Until a manager tablet is linked this
   * page gets one by itself. A wrong one is refused by the first question.
   */
  async #link(role) {
    await this.#oneAtATime(async () => {
      try {
        if (!this.setupCode && !this.status.manager_linked) {
          this.#rememberCode((await this.server.unlockSetup()).setup_code ?? '');
        }
        const code = this.setupCode || this.codeField.value;
        const { linkCode, sharing } = this.server.withSetupCode(code);
        const adding = new AddTablet({
          words: this.words,
          sharing,
          roles: [role],
          linkCode,
          usualWifi: this.status.network_mode === 'home_wifi' ? '' : undefined,
          redraw: () => this.translate(),
          complain: (sentence) => this.#complain(sentence),
        });
        await adding.look();
        this.#rememberCode(code);
        this.#tell('');
        this.adding = adding;
        this.translate();
        window.scrollTo(0, 0);
      } catch (error) {
        this.#rememberCode('');
        this.#complain(this.#reason(error));
      }
    });
  }

  async #oneAtATime(work) {
    if (this.busy) return;
    this.busy = true;
    try {
      await work();
    } finally {
      this.busy = false;
    }
  }

  /** The room may get its app file or its Wi-Fi while this page is open. */
  async #lookAgain() {
    try {
      await this.adding?.look();
    } catch (error) {
      // The code was right when the steps opened. It works for a quarter of an hour.
      if (!(error instanceof Refused)) return;
      this.#stopAdding();
      this.#complain('setupPairingClosed');
    }
  }

  #stopAdding() {
    this.adding?.close();
    this.adding = null;
  }

  #tell(news, isBad = false) {
    this.news = news;
    this.newsIsBad = isBad;
  }

  #complain(sentence) {
    this.#tell(sentence, true);
    this.translate();
  }

  #reason(error) {
    if (!(error instanceof Refused)) return 'noAnswer';
    if (error.status === 403) return this.status.platform === 'windows' ? 'setupWrongCodeWindows' : 'setupWrongCode';
    return error.detail || 'qrFailed';
  }

  /** The same tab may be loaded again. The code is worth nothing after fifteen minutes. */
  #rememberCode(code) {
    if (code === this.setupCode) return;
    this.setupCode = code;
    try {
      if (code) sessionStorage.setItem(REMEMBERED_CODE, code);
      else sessionStorage.removeItem(REMEMBERED_CODE);
    } catch {
      // Without it, a page that is loaded again asks for the code.
    }
  }

  #addView() {
    const { words } = this;
    return h(
      'div',
      { class: 'setup-code adding' },
      this.languageButton(),
      ...this.adding.draw(),
      h('p', { class: 'complaint', role: 'status' }, this.newsIsBad && this.news ? words.say(this.news) : ''),
      h(
        'button',
        {
          type: 'button',
          class: 'quiet',
          onclick: () => {
            this.#stopAdding();
            this.#tell('');
            this.translate();
          },
        },
        words.say('setupBack'),
      ),
    );
  }
}

function field(properties) {
  return /** @type {HTMLInputElement} */ (
    h('input', { type: 'text', autocomplete: 'off', spellcheck: 'false', ...properties })
  );
}

function rememberedCode() {
  try {
    return sessionStorage.getItem(REMEMBERED_CODE) ?? '';
  } catch {
    return '';
  }
}

/** Drawing again must not take the keyboard away from whoever is using it. */
function keepFocus(element, draw) {
  const held = /** @type {HTMLElement | null} */ (
    element.contains(document.activeElement) ? document.activeElement : null
  );
  const [id, words] = [held?.id, held?.textContent];
  draw();
  if (!held || document.activeElement === held) return;
  /** @type {HTMLElement[]} */
  const stops = [...element.querySelectorAll(KEYBOARD_STOPS)];
  const same = stops.find((stop) => (id ? stop.id === id : stop.tagName === held.tagName && stop.textContent === words));
  same?.focus({ preventScroll: true });
}

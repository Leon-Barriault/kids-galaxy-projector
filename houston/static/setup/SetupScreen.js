import { AddTablet } from '../manager/AddTablet.js';
import { h } from '../manager/dom.js';
import { Refused } from '../manager/RoomServer.js';
import { kindButtons } from '../manager/TabletCode.js';

const COMMAND = 'bash scripts/enroll_tablet.sh --role manager';
const STEPS = ['language', 'network', 'manager', 'kids', 'ready'];
const STEP_LABEL = {
  language: 'setupStepLanguage',
  network: 'setupStepNetwork',
  manager: 'setupStepManager',
  kids: 'setupStepKids',
  ready: 'setupStepReady',
};
const TIMEZONES = [
  'America/St_Johns',
  'America/Halifax',
  'America/Toronto',
  'America/Winnipeg',
  'America/Edmonton',
  'America/Vancouver',
  'America/Whitehorse',
  'UTC',
];

/**
 * Guided first-run page of the room computer. Codes stay on this computer.
 */
export class SetupScreen {
  /**
   * @param {{
   *   words: import('../manager/messages.js').Words,
   *   server: import('../manager/RoomServer.js').RoomServer,
   *   languageButton: () => HTMLElement,
   * }} parts
   */
  constructor({ words, server, languageButton }) {
    this.words = words;
    this.server = server;
    this.languageButton = languageButton;
    /** @type {any} */
    this.status = null;
    /** The steps for a new tablet. @type {AddTablet | null} */
    this.adding = null;
    this.news = '';
    this.newsIsBad = false;
    this.busy = false;
    this.field = /** @type {HTMLInputElement} */ (
      h('input', {
        id: 'setup-code',
        autocomplete: 'off',
        autocapitalize: 'characters',
        spellcheck: 'false',
        maxlength: 16,
      })
    );
    this.nameField = /** @type {HTMLInputElement} */ (
      h('input', { id: 'setup-system-name', maxlength: 63 })
    );
    this.zoneField = /** @type {HTMLSelectElement} */ (h('select', { id: 'setup-timezone' }));
    this.element = h('main', { class: 'pin-screen setup' });
    this.timer = setInterval(() => this.adding?.tick(), 500);
    this.translate();
  }

  close() {
    clearInterval(this.timer);
  }

  /** News from the server. The page is drawn again only when something changed. */
  update(status) {
    const before = this.status;
    this.status = status;
    if (status?.language && status.language !== this.words.language) {
      this.words.language = status.language;
    }
    const arrived = this.adding && status.tablets_linked > (before?.tablets_linked ?? 0);
    if (arrived) {
      this.#stopAdding();
      this.#tell('setupDone');
    }
    void this.#lookAgain();
    if (JSON.stringify(before) === JSON.stringify(status)) return;
    this.translate();
  }

  #tell(news, isBad = false) {
    this.news = news;
    this.newsIsBad = isBad;
  }

  translate() {
    const typing = document.activeElement === this.field || document.activeElement === this.nameField;
    const active = document.activeElement;
    this.element.replaceChildren(
      h('div', { class: 'pin-corner' }, this.languageButton()),
      ...(this.adding ? [this.#addView()] : this.#page()),
    );
    if (typing && active instanceof HTMLElement) active.focus();
  }

  #page() {
    const { words, status } = this;
    return [
      h(
        'div',
        { class: 'pin-words' },
        h('h1', {}, words.say(status?.step === 'ready' ? 'setupReadyTitle' : 'setupWizardTitle')),
        h('p', { class: 'why' }, words.say('setupWhy')),
        h('ol', { class: 'setup-steps' }, ...STEPS.map((step) => this.#stepChip(step))),
        h('p', { class: this.newsIsBad ? 'complaint' : 'good', role: 'status' }, this.news && words.say(this.news)),
        ...this.#hints(),
      ),
      status && h('div', { class: 'setup-card' }, ...this.#card()),
    ].filter(Boolean);
  }

  #stepChip(step) {
    const current = this.status?.step === step;
    return h('li', { class: current ? 'on' : '', 'aria-current': current ? 'step' : undefined }, this.words.say(STEP_LABEL[step]));
  }

  #hints() {
    const hints = this.status?.hints ?? [];
    return hints.map((key) => h('p', { class: 'hint' }, this.words.say(key)));
  }

  #card() {
    const step = this.status?.step ?? 'language';
    if (step === 'network') return this.#network();
    if (step === 'manager') return this.#manager();
    if (step === 'kids') return this.#kids();
    if (step === 'ready') return this.#ready();
    return this.#language();
  }

  #language() {
    const { words, status } = this;
    this.nameField.value = status.system_name ?? '';
    this.zoneField.replaceChildren(
      ...TIMEZONES.map((zone) => h('option', { value: zone, selected: zone === status.timezone }, zone)),
    );
    return [
      h('p', {}, words.say('setupLanguageWhy')),
      h('div', { class: 'choice' }, this.#choice('en', 'English'), this.#choice('fr', 'Français')),
      h('label', { for: 'setup-system-name' }, words.say('setupSystemName')),
      this.nameField,
      h('label', { for: 'setup-timezone' }, words.say('setupTimezone')),
      this.zoneField,
      h(
        'label',
        { class: 'setup-check' },
        h('input', {
          id: 'setup-calm',
          type: 'checkbox',
          checked: status.calm_sky ? true : undefined,
        }),
        words.say('setupCalmSky'),
      ),
      h('p', { class: 'hint' }, words.say('setupCalmSkyWhy')),
      this.#nav(false, () => this.#save({ step: 'network' })),
    ];
  }

  #choice(language, label) {
    return h(
      'button',
      {
        type: 'button',
        'aria-pressed': this.words.language === language ? 'true' : 'false',
        onclick: () => {
          this.words.language = language;
          this.translate();
        },
      },
      label,
    );
  }

  #network() {
    const { words, status } = this;
    const lan = status.lan_ipv4
      ? words.say('setupLanAddress', { address: status.lan_ipv4 })
      : words.say('setupLanMissing');
    const mdns = status.mdns_advertising
      ? words.say('setupMdnsOn', { names: (status.mdns_names ?? []).join(', ') })
      : words.say('setupMdnsOff');
    return [
      h('p', {}, words.say('setupNetworkWhy')),
      h('p', {}, lan),
      h('p', {}, mdns),
      h('p', {}, words.say(this.#firewallKey(status.firewall_status))),
      h('p', {}, words.say(this.#certKey(status.certificate_status))),
      status.certificate_expires_at &&
        h('p', {}, words.say('setupCertExpires', { date: status.certificate_expires_at })),
      h('div', { class: 'kinds' }, this.#mode('room_mtls', 'setupRoomMtls', 'setupRoomMtlsWhy'), this.#mode('home_wifi', 'setupHomeWifi', 'setupHomeWifiWhy')),
      this.#nav(true, () => this.#save({ step: 'manager' })),
    ].filter(Boolean);
  }

  #mode(mode, title, why) {
    const pressed = (this.status.network_mode ?? 'room_mtls') === mode;
    return h(
      'button',
      {
        type: 'button',
        class: 'kind',
        'aria-pressed': pressed ? 'true' : 'false',
        onclick: () => {
          this.status = { ...this.status, network_mode: mode };
          this.translate();
        },
      },
      h('span', { class: 'words' }, h('strong', {}, this.words.say(title)), ' ', h('span', {}, this.words.say(why))),
    );
  }

  #firewallKey(status) {
    return (
      {
        private_ready: 'setupFirewallReady',
        public_network: 'setupFirewallPublic',
        rule_missing: 'setupFirewallMissing',
        not_windows: 'setupFirewallLinux',
      }[status] ?? 'setupFirewallUnknown'
    );
  }

  #certKey(status) {
    return (
      {
        valid: 'setupCertValid',
        expired: 'setupCertExpired',
        missing: 'setupCertMissing',
        invalid: 'setupCertMissing',
        not_needed: 'setupCertNotNeeded',
      }[status] ?? 'setupCertMissing'
    );
  }

  #manager() {
    const { words, status } = this;
    return [
      h('p', {}, words.say('setupManagerWhy')),
      h('p', {}, words.say('setupTypeAddress', { address: status.tablet_url })),
      h('p', { class: status.manager_tablets_live ? 'good' : 'hint' }, words.say(status.manager_tablets_live ? 'setupManagerLive' : 'setupManagerWaiting')),
      ...(status.manager_linked ? this.#linked() : []),
      ...this.#enroll(status.manager_linked ? [] : ['manager']),
      this.#nav(true, () => this.#save({ step: 'kids' })),
    ];
  }

  #kids() {
    const { words, status } = this;
    const live = status.kid_tablets_live
      ? words.say('setupKidsLive', { count: status.kid_tablets_live })
      : words.say('setupKidsNone');
    return [
      h('p', {}, words.say('setupKidsWhy')),
      h('p', {}, live),
      h('p', {}, words.say('setupTypeAddress', { address: status.tablet_url })),
      ...this.#enroll(['kid']),
      h('a', { class: 'main', href: '/' }, words.say('setupOpenWall')),
      this.#nav(true, () => this.#save({ step: 'ready', finished: true })),
    ];
  }

  #ready() {
    const { words, status } = this;
    return [
      h('p', {}, words.say('setupReadyWhy')),
      h('p', { class: 'good' }, words.say('setupHealthOk')),
      h('p', {}, words.say(this.#certKey(status.certificate_status))),
      status.certificate_expires_at &&
        h('p', {}, words.say('setupCertExpires', { date: status.certificate_expires_at })),
      h('p', {}, words.say('setupStartMenu')),
      h('a', { class: 'main', href: '/' }, words.say('setupOpenWall')),
      h('a', { href: '/manager' }, words.say('openManagerPage')),
      this.#nav(true, () => this.#save({ step: 'ready', finished: true })),
    ].filter(Boolean);
  }

  #linked() {
    const { words } = this;
    return [h('p', {}, words.say('setupLinked')), h('a', { href: '/manager' }, words.say('openManagerPage'))];
  }

  #enroll(roles) {
    const { words, status } = this;
    if (!status.unlocked) {
      return [h('p', {}, words.say('setupClosed')), h('code', {}, COMMAND)];
    }
    if (!roles.length) return [];
    return [
      h('label', { for: 'setup-code' }, words.say('setupTypeCode')),
      this.field,
      kindButtons(words, roles, (role) => this.#add(role)),
    ];
  }

  #nav(showBack, onward) {
    const { words, status } = this;
    const buttons = [];
    if (showBack) {
      buttons.push(
        h(
          'button',
          {
            type: 'button',
            class: 'quiet',
            onclick: () => this.#save({ step: STEPS[Math.max(0, STEPS.indexOf(status.step) - 1)] }),
          },
          words.say('setupBack'),
        ),
      );
    }
    if (status.step !== 'ready') {
      buttons.push(h('button', { type: 'button', class: 'main', onclick: onward }, words.say('setupNext')));
    }
    return h('div', { class: 'setup-nav' }, ...buttons);
  }

  #draft(extra) {
    const calm = /** @type {HTMLInputElement | null} */ (document.getElementById('setup-calm'));
    return {
      language: this.words.language,
      system_name: this.nameField.value || this.status.system_name,
      timezone: this.zoneField.value || this.status.timezone,
      calm_sky: calm ? calm.checked : this.status.calm_sky,
      network_mode: this.status.network_mode,
      step: this.status.step,
      finished: this.status.finished,
      ...extra,
    };
  }

  async #save(extra) {
    if (this.busy) return;
    this.busy = true;
    try {
      this.update(await this.server.saveSetupWizard(this.#draft(extra)));
      this.#tell('');
    } catch {
      this.#tell('setupSaveFailed', true);
      this.translate();
    } finally {
      this.busy = false;
    }
  }

  /** The setup code opens the steps. A wrong one is refused by the first question. */
  async #add(role) {
    if (this.busy) return;
    this.busy = true;
    const { linkCode, sharing } = this.server.withSetupCode(this.field.value);
    const adding = new AddTablet({
      words: this.words,
      sharing,
      roles: [role],
      linkCode,
      redraw: () => this.translate(),
      complain: (sentence) => this.#complain(sentence),
    });
    try {
      await adding.look();
      this.#tell('');
      this.adding = adding;
    } catch (error) {
      this.#tell(this.#reason(error), true);
    } finally {
      this.busy = false;
    }
    this.translate();
  }

  /** The room may get its app file or its Wi-Fi while this page is open. */
  async #lookAgain() {
    try {
      await this.adding?.look();
    } catch (error) {
      if (!(error instanceof Refused)) return;
      // The setup code works for a quarter of an hour.
      this.#stopAdding();
      this.#tell(this.#reason(error), true);
      this.translate();
    }
  }

  #stopAdding() {
    this.adding?.close();
    this.adding = null;
  }

  #complain(sentence) {
    this.#tell(sentence, true);
    this.translate();
  }

  #reason(error) {
    if (!(error instanceof Refused)) return 'noAnswer';
    return error.status === 403 ? 'setupWrongCode' : error.detail || 'qrFailed';
  }

  #addView() {
    const { words } = this;
    return h(
      'div',
      { class: 'setup-code adding' },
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

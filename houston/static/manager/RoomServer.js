/** An answer the server gave but the page did not want. */
export class Refused extends Error {
  /**
   * @param {number} status
   * @param {{ detail?: string, code?: string }} [answer]
   */
  constructor(status, answer = {}) {
    super(answer.detail || `HTTP ${status}`);
    this.status = status;
    this.code = answer.code ?? null;
    this.detail = typeof answer.detail === 'string' ? answer.detail : null;
  }
}

/**
 * The routes this page uses. Apart from the PIN they are the manager app's.
 * The cookie that opens them is out of reach for scripts, this one included.
 */
export class RoomServer {
  /** @param {import('./messages.js').Words} words */
  constructor(words) {
    this.words = words;
  }

  status() {
    return this.#json('GET', '/api/manager-page/status');
  }

  choosePin(pin) {
    return this.#json('POST', '/api/manager-page/pin', { pin });
  }

  unlock(pin) {
    return this.#json('POST', '/api/manager-page/unlock', { pin });
  }

  stillInUse() {
    return this.#json('POST', '/api/manager-page/activity');
  }

  lock() {
    return this.#json('POST', '/api/manager-page/lock');
  }

  async galaxyName() {
    return (await this.#json('GET', '/api/galaxy')).name;
  }

  async planets() {
    return (await this.#json('GET', '/api/planets?limit=30')).planets;
  }

  /** The planets the wall shows: the newest ones. */
  async planetsOnTheWall() {
    return (await this.#json('GET', '/api/scene')).planets;
  }

  health() {
    return this.#json('GET', '/api/admin/room-health');
  }

  /** What the wall does now, and what was chosen for it. */
  behavior() {
    return this.#json('GET', '/api/behavior');
  }

  /** @param {any} settings all of them: the server replaces the whole set */
  changeBehavior(settings) {
    return this.#json('PUT', '/api/behavior', settings);
  }

  async tablets() {
    return (await this.#json('GET', '/api/admin/tablets')).tablets;
  }

  linkCode(role) {
    return this.#json('POST', '/api/admin/tablets/enroll-tokens', { role });
  }

  linkCodeAgain(tabletId) {
    return this.#json('POST', `/api/admin/tablets/${encodeURIComponent(tabletId)}/relink`);
  }

  cancelLinkCodes(role) {
    return this.#json('DELETE', `/api/admin/tablets/enroll-tokens?role=${encodeURIComponent(role)}`);
  }

  removeTablet(tabletId) {
    return this.#json('POST', `/api/admin/tablets/${encodeURIComponent(tabletId)}/remove`);
  }

  forgetRemovedTablets() {
    return this.#json('DELETE', '/api/admin/tablets/removed');
  }

  /** Whether the setup command was run, and whether a manager tablet is linked. */
  setupStatus() {
    return this.#json('GET', '/api/setup/status');
  }

  /** The first-run wizard of this computer. */
  setupWizard() {
    return this.#json('GET', '/api/setup/wizard');
  }

  /** @param {Record<string, unknown>} choices */
  saveSetupWizard(choices) {
    return this.#json('POST', '/api/setup/wizard', choices);
  }

  /** Open the first pairing window from this page, before a manager tablet exists. */
  unlockSetup() {
    return this.#json('POST', '/api/setup/unlock');
  }

  /** For whoever can read the window where the setup command ran. */
  withSetupCode(setupCode) {
    const headers = { 'X-Kids-Galaxy-Setup-Code': setupCode };
    return {
      linkCode: (role) => this.#json('POST', '/api/setup/enroll-tokens', { role }, headers),
      sharing: this.sharing('/api/setup', headers),
    };
  }

  /**
   * The app and the Wi-Fi for a new tablet. The setup page asks at its own address,
   * with the setup code. A tablet asks with its card.
   *
   * @param {string} [address]
   * @param {Record<string, string>} [headers]
   */
  sharing(address = '/api/admin', headers = {}) {
    const ask = (method, path, body) => this.#json(method, `${address}${path}`, body, headers);
    return {
      look: () => ask('GET', '/apps'),
      share: (role) => ask('POST', `/apps/${encodeURIComponent(role)}/link`),
      stop: (role) => ask('DELETE', `/apps/${encodeURIComponent(role)}/link`),
      watchForTablets: (role) => ask('POST', '/join', { role }),
      allowTablet: (id) => ask('POST', `/join/${encodeURIComponent(id)}/allow`),
      refuseTablet: (id) => ask('POST', `/join/${encodeURIComponent(id)}/refuse`),
      wifiCode: () => ask('GET', '/wifi'),
      rememberWifi: (name, password) => ask('PUT', '/wifi', { name, password }),
    };
  }

  removePlanet(id) {
    return this.#json('DELETE', `/api/planets/${encodeURIComponent(id)}`);
  }

  clearPlanets() {
    return this.#json('DELETE', '/api/planets');
  }

  eraseNames() {
    return this.#json('POST', '/api/planets/clear-names');
  }

  /** The planet as the wall draws it, or the server's own drawing until then. */
  async picture(id) {
    const answer = await this.#ask('GET', `/api/admin/planets/${encodeURIComponent(id)}/preview.png`);
    return {
      blob: await answer.blob(),
      finished: answer.headers.get('X-Kids-Galaxy-Render-Source') === 'webgl',
    };
  }

  async card(id) {
    return (await this.#ask('GET', `/api/admin/planets/${encodeURIComponent(id)}/print.png`)).blob();
  }

  async model(id) {
    return (await this.#ask('GET', `/api/admin/planets/${encodeURIComponent(id)}/model.stl`)).blob();
  }

  async #json(method, path, body, more) {
    return (await this.#ask(method, path, body, more)).json();
  }

  async #ask(method, path, body, more = {}) {
    /** @type {Record<string, string>} */
    const headers = { 'Accept-Language': this.words.language, ...more };
    if (body) headers['Content-Type'] = 'application/json';
    const answer = await fetch(path, {
      method,
      headers,
      body: body ? JSON.stringify(body) : undefined,
      cache: 'no-store',
    });
    if (!answer.ok) throw new Refused(answer.status, await answer.json().catch(() => ({})));
    return answer;
  }
}

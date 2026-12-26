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

  async #json(method, path, body) {
    return (await this.#ask(method, path, body)).json();
  }

  async #ask(method, path, body) {
    /** @type {Record<string, string>} */
    const headers = { 'Accept-Language': this.words.language };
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

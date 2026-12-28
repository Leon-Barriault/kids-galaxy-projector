import { h, icon } from './dom.js';

/** Whether the server, the wall and the tablets talk to each other. */
export class HealthTab {
  /**
   * @param {{ words: import('./messages.js').Words }} parts
   */
  constructor({ words }) {
    this.words = words;
    /** @type {any} */
    this.health = null;
    this.element = h('div', { class: 'single', hidden: true });
  }

  /** @param {any} health what the page has just read for its header */
  async refresh(health) {
    this.health = health;
    this.translate();
  }

  close() {}

  translate() {
    const { words, health } = this;
    this.element.hidden = health === null;
    if (health === null) return;
    const line = (good, sentence) =>
      h('li', { class: good ? 'good' : 'bad' }, icon(good ? 'good' : 'bad'), sentence);
    const errors = health.recent_errors;
    this.element.replaceChildren(
      h('h1', {}, words.say('healthTitle')),
      h('p', { class: 'hint' }, words.say('healthWhy')),
      h(
        'ul',
        { class: 'health' },
        line(true, words.say('serverOk')),
        line(
          health.wall_connected,
          words.say(health.wall_connected ? 'wallConnected' : 'wallNotConnected'),
        ),
        h('li', {}, icon('tablet'), words.say('kidTabletsSeen', { count: health.kid_tablets })),
        h('li', {}, icon('tablet'), words.say('managerTabletsSeen', { count: health.manager_tablets })),
      ),
      h('h2', {}, words.say(errors.length ? 'recentErrors' : 'noErrors')),
      h(
        'ul',
        { class: 'errors' },
        ...errors.map((error) =>
          h(
            'li',
            {},
            words.say('errorLine', {
              time: new Date(error.recorded_at * 1000).toLocaleTimeString(`${words.language}-CA`),
              code: error.status_code,
              path: error.path,
            }),
          ),
        ),
      ),
    );
  }
}

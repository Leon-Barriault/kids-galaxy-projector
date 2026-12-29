import { h } from './dom.js';

/** Shown instead of anything private while the wall may be showing this screen. */
export class OneScreenNotice {
  /**
   * @param {{
   *   words: import('./messages.js').Words,
   *   languageButton: () => HTMLElement,
   *   onNoProjector: () => void,
   * }} parts
   */
  constructor({ words, languageButton, onNoProjector }) {
    this.words = words;
    this.languageButton = languageButton;
    this.onNoProjector = onNoProjector;
    this.element = h('main', { class: 'pin-screen notice' });
    this.translate();
  }

  translate() {
    const { words } = this;
    this.element.replaceChildren(
      h('div', { class: 'pin-corner' }, this.languageButton()),
      h(
        'div',
        { class: 'pin-words' },
        h('h1', {}, words.say('oneScreenTitle')),
        h('p', { class: 'why' }, words.say('oneScreenWhy')),
        h(
          'button',
          { type: 'button', class: 'quiet', onclick: this.onNoProjector },
          words.say('noProjector'),
        ),
        h(
          'button',
          { type: 'button', class: 'skip-link', onclick: this.onNoProjector },
          words.say('skip'),
        ),
      ),
    );
  }

  update() {}

  close() {}
}

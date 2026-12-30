import { holidayName, projectorCopy } from './messages.js';

/**
 * The name of today's holiday, beside the name of the wall. Words that the manager wrote
 * for today say more, so they have the place.
 *
 * A click calls the greeting back: it comes once more and leaves again.
 */
export class HolidayName {
  /** @param {{ button: HTMLElement | null, onPress: () => void }} parts */
  constructor({ button, onPress }) {
    this.button = button;
    button?.addEventListener('click', onPress);
  }

  applyBehavior({ theme, ambient_effects: effects, projector_language: language, wall_words: words = '' }) {
    if (!this.button) return;
    const name = words || (effects === false ? '' : holidayName(language, theme));
    const { moonAgain, wordsAgain } = projectorCopy(language);
    this.button.hidden = name === '';
    this.button.textContent = name;
    this.button.title = words ? wordsAgain : moonAgain;
  }
}

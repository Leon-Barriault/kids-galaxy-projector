import { holidayName, projectorCopy } from './messages.js';

/**
 * The name of today's holiday, beside the name of the wall.
 *
 * A click on it calls the little moon back: it greets once more and leaves again.
 */
export class HolidayName {
  /** @param {{ button: HTMLElement | null, onPress: () => void }} parts */
  constructor({ button, onPress }) {
    this.button = button;
    button?.addEventListener('click', onPress);
  }

  applyBehavior({ theme, ambient_effects: effects, projector_language: language }) {
    if (!this.button) return;
    const name = effects === false ? '' : holidayName(language, theme);
    this.button.hidden = name === '';
    this.button.textContent = name;
    this.button.title = projectorCopy(language).moonAgain;
  }
}

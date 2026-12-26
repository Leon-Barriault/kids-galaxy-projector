import { h } from './dom.js';

/**
 * Ask before something is lost. The safe answer has the focus, and Escape is a no.
 *
 * @param {{ title: string, why: string, yes: string, no: string }} words
 * @returns {Promise<boolean>}
 */
export function ask({ title, why, yes, no }) {
  return new Promise((resolve) => {
    let agreed = false;
    const answer = (value) => () => {
      agreed = value;
      dialog.close();
    };
    const dialog = /** @type {HTMLDialogElement} */ (
      h(
        'dialog',
        { class: 'question', 'aria-labelledby': 'question-title', 'aria-describedby': 'question-why' },
        h('h2', { id: 'question-title' }, title),
        h('p', { id: 'question-why' }, why),
        h(
          'div',
          { class: 'answers' },
          h('button', { type: 'button', autofocus: true, onclick: answer(false) }, no),
          h('button', { type: 'button', class: 'danger', onclick: answer(true) }, yes),
        ),
      )
    );
    dialog.addEventListener('close', () => {
      dialog.remove();
      resolve(agreed);
    });
    document.body.append(dialog);
    dialog.showModal();
  });
}

/** A lock takes open questions with it: they can hold a child's planet name. */
export function dropQuestions() {
  for (const dialog of document.querySelectorAll('dialog.question')) {
    /** @type {HTMLDialogElement} */ (dialog).close();
  }
}

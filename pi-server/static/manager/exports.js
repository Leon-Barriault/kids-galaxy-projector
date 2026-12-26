import { h } from './dom.js';

/**
 * Open the computer's print window with one planet card and nothing else.
 *
 * @param {Blob} card
 * @param {string} title becomes the name of the print job, and of a saved PDF
 */
export async function printCard(card, title) {
  const address = URL.createObjectURL(card);
  const image = /** @type {HTMLImageElement} */ (h('img', { src: address, alt: '' }));
  const sheet = h('div', { class: 'card-to-print' }, image);
  const pageTitle = document.title;
  try {
    await image.decode();
    document.body.append(sheet);
    document.title = title;
    await new Promise((resolve) => {
      window.addEventListener('afterprint', resolve, { once: true });
      window.print();
    });
  } finally {
    document.title = pageTitle;
    sheet.remove();
    URL.revokeObjectURL(address);
  }
}

/** @param {Blob} model */
export function saveModel(model, planet) {
  const address = URL.createObjectURL(model);
  h('a', { href: address, download: modelFileName(planet) }).click();
  setTimeout(() => URL.revokeObjectURL(address), 60_000);
}

/** The same file name as the manager app. */
function modelFileName({ id, name }) {
  const safe = name.trim().replace(/[^A-Za-z0-9._-]+/g, '_').replace(/^_+|_+$/g, '');
  return `${safe || 'planet'}_${id}.stl`;
}

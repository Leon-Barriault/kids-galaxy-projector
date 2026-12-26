/** Applies manager wall presentation: clean HUD and fitted planet names. */

const HUD_SELECTORS = ['#ui', '#celebration', '#sparkles'];

/**
 * @param {boolean} enabled
 * @param {Document | { body?: HTMLElement, querySelector: (selector: string) => HTMLElement | null }} [root]
 */
export function applyCleanWall(enabled, root = globalThis.document) {
  const body = root?.body;
  if (!body) return;
  body.classList.toggle('clean-wall', enabled === true);
  for (const selector of HUD_SELECTORS) {
    const element = /** @type {HTMLElement | null} */ (root.querySelector(selector));
    if (!element) continue;
    element.hidden = enabled === true;
  }
}

/**
 * Write a long name smaller until it fits on its line.
 *
 * @param {HTMLElement | null | undefined} element
 */
export function fitPlanetName(element) {
  if (!element) return;
  element.style.fontSize = '';
  const width = element.clientWidth;
  if (width <= 0 || element.scrollWidth <= width) return;
  const size = Number.parseFloat(getComputedStyle(element).fontSize);
  element.style.fontSize = `${Math.max(14, Math.floor((size * width) / element.scrollWidth))}px`;
}

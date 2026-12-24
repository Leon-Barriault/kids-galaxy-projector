/** Applies manager wall presentation: clean HUD and fitted planet names. */

const HUD_SELECTORS = ['#ui', '#hint', '#celebration', '#sparkles'];

export function applyCleanWall(enabled, root = globalThis.document) {
  const body = root?.body;
  if (!body) return;
  body.classList.toggle('clean-wall', enabled === true);
  for (const selector of HUD_SELECTORS) {
    const element = root.querySelector(selector);
    if (!element) continue;
    element.hidden = enabled === true;
  }
}

export function fitPlanetName(element) {
  if (!element) return;
  element.style.fontSize = '';
  const maxWidth = element.clientWidth || element.parentElement?.clientWidth || 0;
  if (maxWidth <= 0) return;
  const style = globalThis.getComputedStyle?.(element);
  let size = Number.parseFloat(style?.fontSize) || 28;
  const minimum = 14;
  while (element.scrollWidth > maxWidth + 1 && size > minimum) {
    size -= 1;
    element.style.fontSize = `${size}px`;
  }
}

/** The dates of the holidays, as people say them. The room sends a day as 2026-12-27. */

/** @type {Map<string, Intl.DateTimeFormat>} */
const looks = new Map();

function look(language, month) {
  const key = `${language} ${month}`;
  if (!looks.has(key)) {
    const place = language === 'fr' ? 'fr-CA' : 'en-CA';
    looks.set(key, new Intl.DateTimeFormat(place, { month, day: 'numeric', timeZone: 'UTC' }));
  }
  return /** @type {any} */ (looks.get(key));
}

const at = (day) => new Date(`${day}T12:00:00Z`);

/** The first of a month has its own word in French: 1er juillet. */
const said = (words, language) => (language === 'fr' ? words.replace(/(?<!\d)1(?=\s)/g, '1er') : words);

/** December 27, or 27 décembre. */
export function dayOf(day, language) {
  return said(look(language, 'long').format(at(day)), language);
}

/** Feb 7–14, or Oct 15 – Nov 1. */
export function daysFromTo(from, until, language) {
  const short = look(language, 'short');
  const inOneMonth = from.slice(0, 7) === until.slice(0, 7);
  const days = inOneMonth
    ? short.formatRange(at(from), at(until))
    : `${short.format(at(from))} – ${short.format(at(until))}`;
  return said(days, language);
}

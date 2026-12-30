/** Projector copy for English and Canadian French. Keys must match in both locales. */
export const PROJECTOR_MESSAGES = {
  en: {
    title: 'Kids Galaxy Projector',
    badge: 'Kids Galaxy',
    waiting: 'Waiting for a planet…',
    newest: 'Newest planet',
    visiting: 'Now visiting',
    drawHint: 'Draw on the tablet and launch into space!',
    orbitHint: 'Your planet orbits the sun and spins in space',
    textureFailed: 'One planet is still finding its way here…',
    recovering: 'The sky is finding its colours again…',
    newPlanet: 'A new planet',
    joinedSky: '{name} joined the sky!',
    moonAgain: 'Show the little moon again',
    wordsAgain: 'Show the words again',
    holidayNewYear: 'New Year',
    holidayValentine: 'Valentine’s Day',
    holidayFamilyDay: 'Family Day',
    holidaySaintPatrick: 'St. Patrick’s Day',
    holidayEaster: 'Easter',
    holidayFeteNationale: 'Fête nationale',
    holidayCanadaDay: 'Canada Day',
    holidayThanksgiving: 'Thanksgiving',
    holidayHalloween: 'Halloween',
    holidayRemembranceDay: 'Remembrance Day',
    holidayChristmas: 'Christmas',
    holidayBirthday: 'Birthday',
  },
  fr: {
    title: 'Projecteur Kids Galaxy',
    badge: 'Kids Galaxy',
    waiting: 'En attente d’une planète…',
    newest: 'La dernière planète',
    visiting: 'En visite chez',
    drawHint: 'Dessine sur la tablette et lance ta planète dans l’espace\u00a0!',
    orbitHint: 'Ta planète tourne autour du soleil et sur elle-même',
    textureFailed: 'Une planète cherche encore son chemin jusqu’ici…',
    recovering: 'Le ciel retrouve ses couleurs…',
    newPlanet: 'Une nouvelle planète',
    joinedSky: '{name} a rejoint le ciel\u00a0!',
    moonAgain: 'Revoir la petite lune',
    wordsAgain: 'Revoir les mots',
    holidayNewYear: 'Nouvel An',
    holidayValentine: 'Saint-Valentin',
    holidayFamilyDay: 'Jour de la famille',
    holidaySaintPatrick: 'Saint-Patrick',
    holidayEaster: 'Pâques',
    holidayFeteNationale: 'Fête nationale',
    holidayCanadaDay: 'Fête du Canada',
    holidayThanksgiving: 'Action de grâce',
    holidayHalloween: 'Halloween',
    holidayRemembranceDay: 'Jour du Souvenir',
    holidayChristmas: 'Noël',
    holidayBirthday: 'Anniversaire',
  },
};

export function projectorCopy(language) {
  return PROJECTOR_MESSAGES[language] || PROJECTOR_MESSAGES.en;
}

/** The name of a holiday, or nothing on every other day. */
export function holidayName(language, theme) {
  const word = String(theme || '').replace(/(^|-)([a-z])/g, (whole, dash, letter) => letter.toUpperCase());
  return projectorCopy(language)[`holiday${word}`] ?? '';
}

export function formatProjectorMessage(language, key, params = {}) {
  const catalog = projectorCopy(language);
  const template = catalog[key] ?? PROJECTOR_MESSAGES.en[key] ?? key;
  return String(template).replaceAll('{name}', params.name ?? '');
}

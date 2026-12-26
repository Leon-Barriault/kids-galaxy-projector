/** Projector copy for English and Canadian French. Keys must match in both locales. */
export const PROJECTOR_MESSAGES = {
  en: {
    title: 'Kids Galaxy Projector',
    badge: 'Kids Galaxy',
    newest: 'Newest planet',
    visiting: 'Now visiting',
    waiting: 'Waiting for a planet…',
    drawHint: 'Draw on the tablet and launch into space!',
    orbitHint: 'Your planet orbits the sun and spins in space',
    textureFailed: 'One planet is still finding its way here…',
    recovering: 'The sky is finding its colours again…',
    newPlanet: 'A new planet',
    joinedSky: '{name} joined the sky!',
  },
  fr: {
    title: 'Projecteur Kids Galaxy',
    badge: 'Kids Galaxy',
    newest: 'La dernière planète',
    visiting: 'En visite chez',
    waiting: 'En attente d’une planète…',
    drawHint: 'Dessine sur la tablette et lance ta planète dans l’espace\u00a0!',
    orbitHint: 'Ta planète tourne autour du soleil et sur elle-même',
    textureFailed: 'Une planète cherche encore son chemin jusqu’ici…',
    recovering: 'Le ciel retrouve ses couleurs…',
    newPlanet: 'Une nouvelle planète',
    joinedSky: '{name} a rejoint le ciel\u00a0!',
  },
};

export function projectorCopy(language) {
  return PROJECTOR_MESSAGES[language] || PROJECTOR_MESSAGES.en;
}

export function formatProjectorMessage(language, key, params = {}) {
  const catalog = projectorCopy(language);
  const template = catalog[key] ?? PROJECTOR_MESSAGES.en[key] ?? key;
  return String(template).replaceAll('{name}', params.name ?? '');
}

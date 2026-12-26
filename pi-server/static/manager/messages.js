/** Words of the manager page. Keys must match in both languages. */
export const MANAGER_MESSAGES = {
  en: {
    title: 'Kids Galaxy Manager',
    switchLanguage: 'Switch between English and French',
    tabs: 'Manager tools',
    planets: 'Planets',
    lock: 'Lock',
    wallConnected: 'The wall is connected',
    wallNotConnected: 'The wall is not connected',
    choosePin: 'Choose a PIN',
    choosePinWhy: 'These tools open on this computer only. The PIN keeps children out.',
    repeatPin: 'Type it again',
    repeatPinWhy: 'This makes sure it is the PIN you want.',
    pinsDiffer: 'The two PINs are different. Start again.',
    typePin: 'Type your PIN',
    typePinWhy: 'The manager tools open on this computer only. They lock again after 10 minutes without use.',
    digitsTyped: '{count} of 6 digits typed',
    clearDigits: 'Clear',
    open: 'Open',
    wrongPin: 'This is not the right PIN. Tries left: {count}.',
    waitTitle: 'Wait a little',
    waitWhy: 'Too many wrong PINs. Try again in {time}.',
    forgotPin: 'Forgot the PIN? On this computer, run this line in Ubuntu:',
    oneScreenTitle: 'The wall may be showing this screen too',
    oneScreenWhy: 'If a projector is on, everyone would see this page. Hold the Windows key, press P, and choose “Extend”.',
    noProjector: 'No projector is connected',
    planetOnWall: 'One planet on the wall',
    planetsOnWall: '{count} planets on the wall',
    noPlanets: 'No planets yet — kids can start drawing!',
    olderPlanets: 'Older planets',
    olderPlanetsWhy: 'The wall shows the {count} newest planets. The computer keeps these ones too.',
    eraseNames: 'Erase the names',
    clearAll: 'Clear all',
    shapeClassic: 'Classic',
    shapeRinged: 'Ringed',
    shapeCratered: 'Cratered',
    shapeSpiky: 'Spiky mountains',
    printCard: 'Print the card',
    printPreparing: 'Preparing the card…',
    saveModel: 'Save for 3D printing',
    modelPreparing: 'Preparing the 3D model… This can take a little while.',
    removePlanet: 'Remove this planet',
    removeTitle: 'Remove planet?',
    removeNamed: '“{name}” will leave {galaxy} and be deleted from the server. This cannot be undone.',
    removeUnnamed: 'This planet will leave {galaxy} and be deleted from the server. This cannot be undone.',
    remove: 'Remove',
    cancel: 'Cancel',
    clearTitle: 'Remove every planet?',
    clearWhy: 'This deletes all {count} planet(s) from {galaxy} and empties its projector. It cannot be undone.',
    keepThem: 'Keep them',
    eraseTitle: 'Erase the names?',
    eraseWhy: 'The planets stay on the wall. The names the children typed are erased. This cannot be undone.',
    removedNamed: 'Removed “{name}”',
    removedUnnamed: 'Planet removed',
    cleared: 'Cleared {count} planet(s)',
    namesErased: 'Planet names cleared',
    noAnswer: 'The galaxy server does not answer. This page keeps trying.',
    exportFailed: 'Could not prepare this export. Please try again.',
    somethingWentWrong: 'Something went wrong. Please try again.',
  },
  fr: {
    title: 'Gestionnaire Kids Galaxy',
    switchLanguage: 'Basculer entre l’anglais et le français',
    tabs: 'Outils de gestion',
    planets: 'Planètes',
    lock: 'Verrouiller',
    wallConnected: 'Le mur est connecté',
    wallNotConnected: 'Le mur n’est pas connecté',
    choosePin: 'Choisissez un NIP',
    choosePinWhy: 'Ces outils s’ouvrent seulement sur cet ordinateur. Le NIP en éloigne les enfants.',
    repeatPin: 'Tapez-le encore',
    repeatPinWhy: 'Cela confirme que c’est bien le NIP voulu.',
    pinsDiffer: 'Les deux NIP sont différents. Recommencez.',
    typePin: 'Tapez votre NIP',
    typePinWhy: 'Les outils de gestion s’ouvrent seulement sur cet ordinateur. Ils se verrouillent après 10 minutes sans utilisation.',
    digitsTyped: '{count} chiffres sur 6',
    clearDigits: 'Effacer',
    open: 'Ouvrir',
    wrongPin: 'Ce n’est pas le bon NIP. Essais restants\u00a0: {count}.',
    waitTitle: 'Attendez un peu',
    waitWhy: 'Trop de NIP incorrects. Réessayez dans {time}.',
    forgotPin: 'NIP oublié\u00a0? Sur cet ordinateur, lancez cette ligne dans Ubuntu\u00a0:',
    oneScreenTitle: 'Le mur montre peut-être aussi cet écran',
    oneScreenWhy: 'Si un projecteur est allumé, tout le monde verrait cette page. Maintenez la touche Windows, appuyez sur P et choisissez « Étendre ».',
    noProjector: 'Aucun projecteur n’est branché',
    planetOnWall: 'Une planète sur le mur',
    planetsOnWall: '{count} planètes sur le mur',
    noPlanets: 'Aucune planète pour le moment — les enfants peuvent commencer à dessiner\u00a0!',
    olderPlanets: 'Planètes plus anciennes',
    olderPlanetsWhy: 'Le mur montre les {count} planètes les plus récentes. L’ordinateur garde aussi celles-ci.',
    eraseNames: 'Effacer les noms',
    clearAll: 'Tout effacer',
    shapeClassic: 'Classique',
    shapeRinged: 'Avec anneau',
    shapeCratered: 'Avec cratères',
    shapeSpiky: 'Pics montagneux',
    printCard: 'Imprimer la carte',
    printPreparing: 'Préparation de la carte…',
    saveModel: 'Enregistrer pour l’impression 3D',
    modelPreparing: 'Préparation du modèle 3D… Cela peut prendre un certain temps.',
    removePlanet: 'Supprimer cette planète',
    removeTitle: 'Supprimer la planète\u00a0?',
    removeNamed: '« {name} » quittera {galaxy} et sera supprimée du serveur. Cette action est irréversible.',
    removeUnnamed: 'Cette planète quittera {galaxy} et sera supprimée du serveur. Cette action est irréversible.',
    remove: 'Supprimer',
    cancel: 'Annuler',
    clearTitle: 'Supprimer toutes les planètes\u00a0?',
    clearWhy: 'Cela supprime les {count} planète(s) de {galaxy} et vide son projecteur. Cette action est irréversible.',
    keepThem: 'Les garder',
    eraseTitle: 'Effacer les noms\u00a0?',
    eraseWhy: 'Les planètes restent sur le mur. Les noms tapés par les enfants sont effacés. Cette action est irréversible.',
    removedNamed: '« {name} » supprimée',
    removedUnnamed: 'Planète supprimée',
    cleared: '{count} planète(s) supprimée(s)',
    namesErased: 'Noms des planètes effacés',
    noAnswer: 'Le serveur de la galaxie ne répond pas. Cette page continue d’essayer.',
    exportFailed: 'Impossible de préparer cette exportation. Réessayez.',
    somethingWentWrong: 'Un problème est survenu. Réessayez.',
  },
};

const REMEMBERED = 'kids-galaxy-manager-language';

/** The page's language: the last choice on this computer, else the browser's. */
export class Words {
  constructor() {
    this.language = remembered() ?? (navigator.language?.toLowerCase().startsWith('fr') ? 'fr' : 'en');
  }

  /**
   * @param {string} key
   * @param {Record<string, string | number>} [values]
   */
  say(key, values = {}) {
    const text = MANAGER_MESSAGES[this.language][key] ?? key;
    // One pass, so a name that looks like {galaxy} stays the name a child typed.
    return text.replace(/\{(\w+)\}/g, (whole, name) => String(values[name] ?? whole));
  }

  toggle() {
    this.language = this.language === 'fr' ? 'en' : 'fr';
    try {
      localStorage.setItem(REMEMBERED, this.language);
    } catch {
      // A browser that keeps nothing starts in its own language next time.
    }
  }
}

function remembered() {
  try {
    const language = localStorage.getItem(REMEMBERED);
    return language === 'fr' || language === 'en' ? language : null;
  } catch {
    return null;
  }
}

# Liste de contrôle Windows native

Léon parcourt cette liste sur un vrai PC de salle Windows avant qu’une salle passe
à une version étiquetée. La CI construit l’installateur et joue un essai silencieux. Elle ne
voit pas le projecteur, les tablettes, ni SmartScreen sur ce PC.

Notez la date, le nom du PC et l’empreinte du fichier d’installation.

## Avant la visite

- [ ] `KidsGalaxyServer-Setup.exe` vient de la page de la version que la salle reçoit.
- [ ] L’empreinte SHA-256 correspond à `KidsGalaxyServer-Setup.exe.sha256`.
- [ ] Si SmartScreen avertit, l’empreinte correspond encore avant d’ouvrir
      le fichier.

## Installation

- [ ] L’installateur s’exécute en administrateur.
- [ ] Windows montre le numéro de la version dans Paramètres, Applications, à côté de Kids Galaxy Houston.
- [ ] Le PC n’a pas besoin de Git ni d’une autre installation OpenSSL.
- [ ] Sur un Windows français, l’installation verrouille le dossier des certificats et ne s’arrête pas à icacls.
- [ ] Une installation ratée n’affiche pas la page de succès. Pendant qu’une autre galaxie tourne dans Ubuntu ou Docker, l’installation s’arrête et nomme le port 8000 ou 8443.
- [ ] Relancer l’installation après une `ca.key` laissée en place termine l’installation.
- [ ] Relancer l’installation après un dossier `certs` verrouillé termine l’installation.
- [ ] Si WebView2 manque, l’assistant s’ouvre dans le navigateur par défaut, sans autre boîte.
- [ ] Après l’installation, aucune fenêtre PowerShell vide ne reste ouverte. Une planète est à côté de l’horloge.
- [ ] La page de préparation s’ouvre dans sa propre fenêtre, aussi pour une personne qui n’est pas administrateur. Les lettres sont nettes et la fenêtre tient dans l’écran.
- [ ] `install.log` ne montre pas d’erreur de connexion pendant que Houston démarre.
- [ ] Les fichiers du programme sont dans `C:\Program Files\Kids Galaxy\Houston\`.
- [ ] Les données de la salle sont dans `%ProgramData%\KidsGalaxy\`.
- [ ] `http://127.0.0.1:8000/health` répond sur ce PC.
- [ ] `http://127.0.0.1:8000/setup` s’ouvre sur ce PC.
- [ ] Une tablette ne peut pas ouvrir `/setup` ni `/manager`.
- [ ] Les règles du pare-feu sont seulement Privé. Public reste fermé.

## Assistant et commandes du jour

- [ ] Les cinq étapes de l’assistant marchent en anglais et en français du Québec.
- [ ] Le nom tapé à l’étape 1 est celui qu’une tablette affiche en moins d’une minute.
- [ ] L’étape 2 dit que le réseau est public quand il l’est, et remarque en quelques secondes que Windows est passé en privé.
- [ ] Sur une salle neuve, Associer la tablette de gestion sur `/setup` ouvre les trois étapes. La page ne parle jamais d’Ubuntu ni de bash.
- [ ] Après qu’une tablette de gestion est associée, le menu Démarrer et la barre ouvrent Jumeler une tablette, et Windows demande l’accord de l’administrateur.
- [ ] Un navigateur d’ordinateur sur `https://<salle>:8443` voit que cette porte est seulement pour les tablettes associées.
- [ ] La boîte avec le code de préparation reste devant la page jusqu’à ce qu’on la ferme.
- [ ] Les raccourcis du menu Démarrer ouvrent l’assistant, le mur et la page de gestion.
- [ ] Avec le projecteur branché et Étendre choisi, le mur s’ouvre sur le projecteur, en plein écran. Le lien de la fenêtre de préparation fait pareil.
- [ ] Pendant que le réseau est public, le lien de la fenêtre de préparation ouvre les paramètres réseau de Windows.
- [ ] Les messages français des raccourcis gardent leurs accents, comme prêt.
- [ ] La barre ouvre ces pages et peut démarrer et arrêter Houston. Elle dit quand Houston est prêt et quand il est arrêté, et la planète devient grise.
- [ ] État du service et journaux montre une boîte qui attend une réponse.
- [ ] Arrêter Houston laisse le mur se reconnecter au prochain démarrage.
- [ ] Après un redémarrage, Houston démarre et le mur peut s’ouvrir.

## Le mur

- [ ] Le mouvement reste fluide avec douze planètes, aussi avec une fête sur le mur.
- [ ] Quand le mur s’ouvre, la petite lune d’une fête salue pendant une demi-minute et s’en va. Un clic sur le nom de la fête la ramène.
- [ ] L’onglet Ciel montre les fêtes de la province de la salle, sur la page et sur la tablette de gestion.
- [ ] Aujourd’hui seulement met les mots sur le mur. Le lendemain matin, ils ont disparu.
- [ ] Pendant une visite, l’astronaute et le satellite d’une planète sont entiers et nets. La carte imprimée les montre à côté de la planète.

## Tablettes et mise à jour

- [ ] Une tablette enfant se joint par la porte mTLS au port 8443.
- [ ] Une tablette de gestion peut ouvrir les outils de gestion.
- [ ] Avec les deux fichiers d’application dans `%ProgramData%\KidsGalaxy\apps`, Ajouter une tablette sur la page de gestion affiche trois codes. Un téléphone Android se connecte au Wi-Fi, reçoit l’application enfant et est associé, sans câble.
- [ ] Après Arrêter le partage, le même lien sur le téléphone montre qu’il est fermé.
- [ ] Après Retirer dans les outils de gestion, le prochain lancement sur cette tablette enfant affiche Cette tablette n’est plus associée. Un code de Réassocier la ramène, aussi sur une tablette verrouillée.
- [ ] Une deuxième installation garde les planètes et les cartes de la salle. Une seule planète est à côté de l’horloge ensuite.
- [ ] La désinstallation retire les services et les règles du pare-feu Privé.
- [ ] La désinstallation laisse `%ProgramData%\KidsGalaxy\` en place.

## Signature

- Date :
- PC :
- SHA-256 du fichier :
- Résultat :

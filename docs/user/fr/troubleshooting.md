# Quand quelque chose ne va pas

Trouvez le titre qui correspond à ce que vous voyez.
Faites les étapes dans l’ordre.
Arrêtez-vous quand la salle fonctionne.
Ouvrez Ubuntu et allez dans le dossier du projet avant de coller une commande.

```bash
cd /home/omega/kids-galaxy-projector
```

<!-- section: how -->

## Comment utiliser cette page

<!-- step: how-match -->

1. Lisez la ligne qui commence par Vous voyez.
   Choisissez la section qui correspond.
   N’essayez pas chaque correctif de la page.

   **Ce que vous devez voir.** Un titre qui correspond à l’écran.

   **Sinon.** Demandez de l’aide et montrez les mots à l’écran.

<!-- fix: how -->

> **Si cela ne fonctionne pas**
>
> N’effacez pas une tablette tant qu’une étape ne le dit pas.

<!-- problem: emulator-online -->

## L’émulateur ne se met pas en ligne

**Vous voyez.** `Waiting for all target devices to come online`.
Cela s’arrête après environ 5 minutes.
La construction a déjà réussi.
Cela se passe sur Windows avec WSL2.

<!-- step: emulator-offline -->

1. Ouvrez PowerShell.
   Collez cette ligne.

```powershell
adb devices
```

   Si la ligne de l’émulateur dit `offline`, ouvrez Device Manager.
   Ouvrez le menu de cet appareil.
   Choisissez Cold Boot Now.
   Ouvrez Edit, puis Advanced settings.
   Réglez Boot option sur Cold boot.

   **Ce que vous devez voir.** La même ligne finit par `device`.
   L’émulateur montre son écran d’accueil.

   **Sinon.** Passez à l’étape suivante.

<!-- step: emulator-hypervisor -->

2. Activez Windows Hypervisor Platform.
   Ouvrez Démarrer.
   Cherchez les fonctionnalités Windows.
   Cochez Windows Hypervisor Platform.
   Redémarrez le PC.

   **Ce que vous devez voir.** La case reste cochée après le redémarrage.

   **Sinon.** Une personne-ressource doit activer cette fonction de Windows.

<!-- step: emulator-cold-boot -->

3. Dans Android Studio, ouvrez Device Manager.
   Démarrez votre émulateur depuis cette liste.

   **Ce que vous devez voir.** L’écran d’accueil de l’émulateur.

   **Sinon.** Utilisez une image API 34 ou API 35.
   Cette application n’a pas besoin d’une image API 37.

<!-- step: emulator-adb -->

4. Ouvrez PowerShell.
   Collez cette ligne.
   Si Ubuntu est ouvert, collez d’abord la même ligne là.
   Appuyez de nouveau sur Run dans Android Studio.

```powershell
adb kill-server
```

   **Ce que vous devez voir.** L’application s’ouvre dans l’émulateur.

   **Sinon.** Fermez Ubuntu.
   Collez la ligne de nouveau.
   Appuyez une fois sur Run.

<!-- fix: emulator-online -->

> **Si cela ne fonctionne pas**
>
> Ne choisissez pas un émulateur absent de Device Manager.
> Le projet ne choisit pas un émulateur à votre place.

<!-- problem: no-picture -->

## Le mur n’a pas d’image

**Vous voyez.** Un mur sombre, la mauvaise entrée, ou un message sans signal.

<!-- step: no-picture-power -->

1. Vérifiez le voyant du projecteur.
   Vérifiez le voyant du PC.
   Allumez ce qui est éteint.

   **Ce que vous devez voir.** Les deux voyants sont allumés.

   **Sinon.** Branchez chacun au mur.

<!-- step: no-picture-hdmi -->

2. Poussez la prise HDMI des deux côtés.
   Appuyez sur le bouton source jusqu’à HDMI.

   **Ce que vous devez voir.** Le bureau Windows sur le mur.

   **Sinon.** Essayez un deuxième câble HDMI.

<!-- step: no-picture-page -->

3. Dans Windows, ouvrez Chrome.
   Allez à `http://127.0.0.1:8000/`.

   **Ce que vous devez voir.** Le ciel sombre et les mots d’attente.

   **Sinon.** Faites l’étape suivante.

<!-- step: no-picture-setup -->

4. Dans Ubuntu, dans le dossier du projet, collez cette ligne.

```bash
bash scripts/setup_room.sh
```

   Puis collez cette ligne.

```bash
bash scripts/open_projector.sh
```

   **Ce que vous devez voir.** Chrome ouvre le ciel dans Windows.

   **Sinon.** Lisez les dernières lignes. Elles nomment ce qui manque.

<!-- fix: no-picture -->

> **Si cela ne fonctionne pas.**
>
> Vérifiez le projecteur ou le câble.
> L’écran du PC peut quand même sembler correct.

<!-- problem: no-connect -->

## La tablette ne peut pas se connecter

**Vous voyez.** Un message que la galaxie est injoignable, ou la planète n’apparaît jamais.

<!-- step: no-connect-wifi -->

1. Regardez le nom Wi-Fi de la tablette.
   Sur une tablette enfant verrouillée, faites cette vérification sur la tablette de gestion.
   Joignez `KidsGalaxy`.
   Ne joignez pas le Wi-Fi de la garderie.

   **Ce que vous devez voir.** Le même nom Wi-Fi que le PC.

   **Sinon.** Oubliez les autres réseaux sur la tablette, puis joignez `KidsGalaxy`.

<!-- step: no-connect-address -->

2. Dans l’application de dessin, maintenez le nom de la galaxie.
   Répondez à la question de nombres.
   L’adresse de la tablette est `https://192.168.0.52:8443`.

   **Ce que vous devez voir.** Un crochet, et aucun avertissement de certificat.

   **Sinon.** Utilisez cette adresse. Ne tapez pas une adresse de garderie.

<!-- step: no-connect-restart -->

3. Dans le dossier du projet, collez cette ligne.

```bash
bash scripts/setup_room.sh
```

   **Ce que vous devez voir.** `The galaxy computer is running.`

   **Sinon.** Si le PC n’est pas à `192.168.0.52`, l’installation s’arrête et garde cette adresse.
   Joignez `KidsGalaxy` et relancez la ligne.
   N’ajoutez pas `CHANGE_ADDRESS=1`, sauf si une personne-ressource veut vraiment déplacer la salle.

<!-- fix: no-connect -->

> **Si cela ne fonctionne pas**
>
> Utilisez le routeur de voyage nommé `KidsGalaxy`.
> N’utilisez pas le Wi-Fi de la garderie.
> Le point d’accès Windows est seulement un secours, et son adresse est `192.168.137.1`.

<!-- problem: not-linked -->

## Une tablette n’est plus associée, ou vient d’une autre salle

**Vous voyez.** `Cette tablette n’est plus associée`, ou `Cette tablette appartient à une autre salle.`
La deuxième phrase vient aussi quand la salle a été effacée et installée de nouveau.

<!-- step: not-linked-code -->

1. Faites un code pour la tablette.
   Sur une tablette de gestion, ou sur la page de gestion du PC, choisissez Tablettes.
   Choisissez Réassocier à côté du nom de la tablette.
   Si ce bouton n’existe pas, choisissez Ajouter une tablette et utilisez seulement la troisième étape.
   Faites la même chose pour une tablette d’une autre salle.

   **Ce que vous devez voir.** Un code QR, et le temps qui reste.

   **Sinon.** Si aucune tablette de gestion n’est associée, ouvrez `http://127.0.0.1:8000/setup` sur le PC et choisissez Associer la tablette de gestion.

<!-- step: not-linked-scan -->

2. Sur la tablette qui n’est plus associée, touchez Réassocier (adulte), puis scannez le code.
   Sur une tablette de gestion, le bouton est Scanner le code QR.

   **Ce que vous devez voir.** Les mots `Tablette associée !`

   **Sinon.** Chaque code ne sert qu’une fois, et seulement quelques minutes. Faites-en un nouveau.

<!-- step: not-linked-other-room -->

3. Si la tablette dit qu’elle appartient à une autre salle, ouvrez Ajouter une tablette sur la page de gestion.
   Comparez le numéro sur les deux écrans, puis choisissez Autoriser.
   Si la tablette montre encore ses outils, ouvrez la liste des systèmes.
   Dans l’application de dessin, maintenez le nom de la galaxie. Répondez à la question de nombres, puis touchez Changer la galaxie.
   Dans l’application de gestion, touchez le nom du système.
   Touchez Scanner le code QR de la salle, scannez le code, puis touchez Remplacer.

   **Ce que vous devez voir.** Les mots `Tablette associée !` La tablette appartient maintenant à cette salle seulement.

   **Sinon.** Si ce bouton n’existe pas, la tablette a une application plus ancienne. Installez d’abord la nouvelle.

<!-- fix: not-linked -->

> **Si cela ne fonctionne pas**
>
> Vérifiez la date et l’heure du PC et de la tablette.
> Lancez `bash scripts/check_room.sh`. Le script dit quand la liste d’annulation est trop vieille.

<!-- problem: stuck-lock -->

## La tablette enfant est bloquée en mode verrouillé

**Vous voyez.** Seulement l’application de dessin, et vous avez besoin des réglages.

<!-- step: stuck-home -->

1. Appuyez sur Accueil.

   **Ce que vous devez voir.** L’application de dessin reste ouverte.
   Cela veut dire que le mode verrouillé fait son travail.

   **Sinon.** Utilisez la tablette de gestion pour les tâches d’adulte.

<!-- step: stuck-usb -->

2. Branchez la tablette enfant au PC.
   Partagez-la avec Ubuntu, comme dans le guide d’installation.
   Touchez Autoriser si vous le voyez.
   Collez cette ligne seulement quand une personne-ressource est avec vous.

```bash
adb shell am task lock stop
```

   **Ce que vous devez voir.** L’écran normal de la tablette pendant un moment.
   L’application de dessin peut se verrouiller de nouveau à l’ouverture.

   **Sinon.** `adb devices` doit finir par `device` avant que cette ligne fonctionne.

<!-- step: stuck-erase -->

3. La voie sûre est d’effacer la tablette.
   Demandez de l’aide avant de le faire.
   Vous referez ensuite la préparation de la tablette enfant.

   **Ce que vous devez voir.** Une personne-ressource est d’accord avant l’effacement.

   **Sinon.** Débranchez la tablette et utilisez la tablette de gestion.

<!-- fix: stuck-lock -->

> **Si cela ne fonctionne pas**
>
> Ne continuez pas à deviner les boutons devant les enfants.
> Débranchez la tablette et utilisez la tablette de gestion jusqu’à l’effacement.

<!-- problem: wrong-language -->

## La langue est mauvaise

**Vous voyez.** Le français alors que vous vouliez l’anglais, ou l’inverse.

<!-- step: wrong-language-tablet -->

1. Sur la tablette de gestion, touchez EN / FR.

   **Ce que vous devez voir.** L’application se rouvre dans l’autre langue.
   Votre choix reste sur cette tablette.
   Sur la tablette enfant, maintenez EN / FR et répondez à la question de nombres.

   **Sinon.** Touchez EN / FR encore une fois.

<!-- step: wrong-language-wall -->

2. Si seul le mur est mauvais, ouvrez l’onglet Ciel de l’application de gestion.
   Trouvez Langue du projecteur.
   Touchez English ou Français.

   **Ce que vous devez voir.** Les nouveaux mots sur le mur.

   **Sinon.** Rechargez Chrome à `http://127.0.0.1:8000/`.

<!-- fix: wrong-language -->

> **Si cela ne fonctionne pas**
>
> Une nouvelle tablette suit la langue de la tablette la première fois.
> Touchez EN / FR une fois pour fixer le choix voulu.

<!-- problem: wrong-holiday -->

## Le mur montre la mauvaise fête

**Vous voyez.** Une fête déjà passée, aucune fête, ou quelqu’un de nouveau près d’une planète.

<!-- step: wrong-holiday-auto -->

1. Sur la tablette de gestion, ouvrez l’onglet Ciel.
   Choisissez Automatique.

   **Ce que vous devez voir.** Une ligne dit quel ciel est sur le mur, et lequel vient ensuite.

   **Sinon.** Cherchez le mot Désactivé sur une fête. Touchez cette fête pour la réactiver.

<!-- step: wrong-holiday-province -->

2. Trouvez Province sous les fêtes, et choisissez la vôtre.

   **Ce que vous devez voir.** Les fêtes de votre province ont des dates.

   **Sinon.** Vérifiez la date et l’heure du PC.

<!-- step: wrong-holiday-friend -->

3. À certaines fêtes, un visiteur prend la place de l’astronaute ou du satellite.
   C’est Cupidon, un lutin irlandais, un lapin, une petite sorcière ou le père Noël.

   **Ce que vous devez voir.** L’ami que l’enfant a choisi est de retour après la fête.

   **Sinon.** Une fête commence des jours avant. Touchez-la dans l’onglet Ciel pour la désactiver.

<!-- fix: wrong-holiday -->

> **Si cela ne fonctionne pas**
>
> Appuyez sur F5 dans Chrome pour recharger le mur.

<!-- problem: certificate -->

## Une erreur de certificat

**Vous voyez.** L’application se ferme tout de suite, ou elle dit que la connexion n’est pas fiable.

<!-- step: certificate-same-wifi -->

1. Mettez la tablette sur `KidsGalaxy`.
   Essayez de nouveau.

   **Ce que vous devez voir.** L’avertissement a disparu.

   **Sinon.** Un mauvais réseau peut ressembler à une mauvaise carte d’identité. Faites l’étape suivante.

<!-- step: certificate-rebuild -->

2. Les tablettes gardent `192.168.0.52`, sauf si vous la changez exprès.
   Joignez `KidsGalaxy` pour que le PC soit à cette adresse.
   Puis collez cette ligne.

```bash
bash scripts/setup_room.sh
```

   Utilisez la ligne suivante seulement si une personne-ressource veut déplacer la salle.
   Puis reconstruisez les applications des tablettes.

```bash
CHANGE_ADDRESS=1 SERVER_IP=192.168.0.52 bash scripts/setup_room.sh
```

   Utilisez cette ligne quand la carte d’adresse approche de sa date et que l’adresse reste la même.

```bash
NEW_CERTIFICATES=1 bash scripts/setup_room.sh
```

   **Ce que vous devez voir.** `The galaxy computer is running.`
   L’adresse des tablettes est encore `https://192.168.0.52:8443`.

   **Sinon.** Ne construisez pas de nouvelles applications tant que le changement d’adresse n’est pas confirmé.

<!-- step: certificate-right-app -->

3. Utilisez l’application de dessin sur la tablette enfant.
   Utilisez Gestionnaire Kids Galaxy sur la tablette adulte.

   **Ce que vous devez voir.** Chaque tablette ouvre sa propre application.

   **Sinon.** Les cartes d’identité ne sont pas les mêmes. Les échanger cause cette erreur.

<!-- fix: certificate -->

> **Si cela ne fonctionne pas**
>
> Ne copiez pas les fichiers de carte d’identité dans un courriel ou une conversation.
> Demandez de refaire l’installation sur l’ordinateur de la galaxie.

<!-- problem: print -->

## L’impression ou le STL a échoué

**Vous voyez.** Un message que l’export a échoué, ou le message d’attente ne finit pas.

<!-- step: print-wifi -->

1. Vérifiez que la tablette de gestion est sur `KidsGalaxy`.
   Touchez de nouveau Imprimer la carte ou Enregistrer pour l’impression 3D.
   Attendez une minute pour le fichier 3D.

   **Ce que vous devez voir.** La boîte d’impression, ou un fichier qui finit par `.stl`.

   **Sinon.** Faites l’étape suivante.

<!-- step: print-save -->

2. S’il n’y a pas d’imprimante, enregistrez le PDF quand la tablette l’offre.
   Ouvrez ce PDF dans une application PDF et imprimez de là.

   **Ce que vous devez voir.** Un PDF enregistré.

   **Sinon.** Redémarrez l’application de gestion.

<!-- fix: print -->

> **Si cela ne fonctionne pas**
>
> Redémarrez l’application de gestion.
> Si la page du mur est aussi fermée, lancez d’abord `bash scripts/setup_room.sh`.

<!-- problem: manager-page -->

## La page de gestion ne s’ouvre pas

**Vous voyez.** Un NIP que vous ne connaissez pas, un avertissement sur le mur, ou aucune page.

<!-- step: page-forgot -->

1. Si vous avez oublié le NIP d’une salle Windows, ouvrez le menu Démarrer.
   Choisissez Oublier le NIP de gestion. Windows demande la permission : choisissez Oui.
   Dans une salle avec Ubuntu, collez plutôt cette ligne dans Ubuntu.

```bash
bash scripts/reset_manager_pin.sh
```

   Puis ouvrez la page et choisissez-en un nouveau.

   **Ce que vous devez voir.** La page dit Choisissez un NIP.

   **Sinon.** Sous Windows, un administrateur de l’ordinateur doit choisir Oui.
   Dans Ubuntu, allez dans le dossier du projet et collez la ligne de nouveau.

<!-- step: page-extend -->

2. Si la page vous avertit au sujet du mur, maintenez la touche Windows et appuyez sur P.
   Choisissez Étendre.
   Sans projecteur, cliquez sur Aucun projecteur n’est branché, ou sur Passer.

   **Ce que vous devez voir.** La page demande le NIP.

   **Sinon.** Vérifiez la prise HDMI. Windows doit trouver deux écrans.

<!-- step: page-wrong-screen -->

3. Si la page s’ouvre sur le mur, glissez sa fenêtre vers votre propre écran.

   **Ce que vous devez voir.** Le ciel de nouveau sur le mur.

   **Sinon.** Dans les paramètres d’affichage de Windows, faites de votre écran l’écran principal.

<!-- step: page-missing -->

4. S’il n’y a aucune page, ouvrez la page du mur `http://127.0.0.1:8000/` sur le PC.

   **Ce que vous devez voir.** Le ciel. La page de gestion fonctionne aussi sur ce PC.

   **Sinon.** La galaxie n’est pas démarrée. Collez `bash scripts/setup_room.sh`.

<!-- fix: manager-page -->

> **Si cela ne fonctionne pas**
>
> Utilisez la tablette de gestion en attendant.
> Elle a les mêmes outils.

<!-- problem: slow -->

## Une planète est lente à apparaître

**Vous voyez.** La tablette dit qu’elle a envoyé la planète, mais le mur attend.

<!-- step: slow-wait -->

1. Attendez environ 15 secondes.
   La première planète après un démarrage peut être lente.

   **Ce que vous devez voir.** La planète arrive sans un autre toucher.

   **Sinon.** Faites l’étape suivante.

<!-- step: slow-reload -->

2. Rechargez la page de la galaxie sur le PC.
   Appuyez sur F5 dans Chrome.

   **Ce que vous devez voir.** Les planètes déjà enregistrées.
   Après un arrêt puis un démarrage, le mur se reconnecte tout seul en environ 15 secondes.

   **Sinon.** Vérifiez `KidsGalaxy`, puis essayez un seul autre lancement.

<!-- fix: slow -->

> **Si cela ne fonctionne pas**
>
> Ne touchez pas Lancer plusieurs fois.
> La salle demande à l’enfant d’attendre un moment entre les planètes.

<!-- section: onsite -->

## À la garderie

Utilisez cette section quand vous êtes dans la salle avec les enfants.
Le routeur de voyage est le seul réseau.

<!-- problem: onsite-router -->

## Le routeur de voyage n’est pas prêt

**Vous voyez.** Pas de voyant Wi-Fi, ou `KidsGalaxy` manque dans la liste.

<!-- step: onsite-router-power -->

1. Branchez le routeur au mur ou à la batterie externe.

   **Ce que vous devez voir.** Un voyant Wi-Fi stable.

   **Sinon.** Essayez l’autre source de courant.

<!-- step: onsite-router-wifi -->

2. Sur le PC, joignez `KidsGalaxy`.
   Ne joignez pas le Wi-Fi de la garderie.

   **Ce que vous devez voir.** Le nom du Wi-Fi est `KidsGalaxy`.

   **Sinon.** Rapprochez le routeur et rouvrez la liste Wi-Fi.

<!-- fix: onsite-router -->

> **Si cela ne fonctionne pas**
>
> Ne passez pas la visite sur le point d’accès Windows.
> Son adresse est `192.168.137.1`, et il refuse souvent de démarrer sans internet à partager.

<!-- problem: onsite-docker -->

## Docker Desktop tourne

**Vous voyez.** L’icône de baleine, ou la ligne d’installation de l’hôte s’arrête.

<!-- step: onsite-docker-quit -->

1. Faites un clic droit sur l’icône de baleine.
   Choisissez Quitter Docker Desktop.
   Éteignez le démarrage de Docker Desktop à l’ouverture de session.

   **Ce que vous devez voir.** L’icône de baleine a disparu.

   **Sinon.** Ouvrez les applications de démarrage et éteignez Docker Desktop.

<!-- step: onsite-docker-again -->

2. Dans le dossier du projet, collez la ligne de l’hôte de nouveau.

```bash
bash scripts/setup_host.sh
```

   **Ce que vous devez voir.** `The galaxy computer programs are installed.`

   **Sinon.** La ligne s’arrête tant que Docker Desktop tourne.
   Vous devriez voir `Docker Desktop is running on Windows.`
   Quittez-le, puis collez la ligne de nouveau.

<!-- fix: onsite-docker -->

> **Si cela ne fonctionne pas**
>
> Laissez Docker Desktop fermé pour toute la visite.
> Le Docker d’Ubuntu est celui que cette salle utilise.

<!-- problem: onsite-address -->

## L’adresse du PC a changé

**Vous voyez.** L’installation s’arrête, et l’adresse n’est pas `192.168.0.52`.

<!-- step: onsite-address-join -->

1. Joignez `KidsGalaxy` sur le PC.
   Oubliez le Wi-Fi de la garderie.

   **Ce que vous devez voir.** Le nom du Wi-Fi est `KidsGalaxy`.

   **Sinon.** Le voyant du routeur de voyage doit d’abord être allumé.

<!-- step: onsite-address-check -->

2. Dans Ubuntu, collez `hostname -I`.

   **Ce que vous devez voir.** `192.168.0.52`

   **Sinon.** Lancez `wsl --shutdown` dans PowerShell, ouvrez Ubuntu, et vérifiez de nouveau.

<!-- step: onsite-address-keep -->

3. Collez `bash scripts/install_room.sh`.
   Si le PC est à `192.168.0.52`, l’installation garde cette adresse.
   Si le routeur a donné une nouvelle adresse, l’installation renouvelle la carte d’adresse.
   Les tablettes peuvent trouver la salle sous le nom `kids-galaxy.local`.
   Les applications des tablettes n’ont pas besoin d’être reconstruites.

   **Ce que vous devez voir.** `The galaxy computer is running.`

   **Sinon.** Joignez `KidsGalaxy`, puis relancez la même ligne.
   Si une tablette ne se connecte toujours pas, tapez l’adresse de la carte papier.

<!-- fix: onsite-address -->

> **Si cela ne fonctionne pas**
>
> Ne joignez pas le Wi-Fi de la garderie pour suivre une nouvelle adresse.
> Restez sur `KidsGalaxy` quand ce routeur est dans la salle.

<!-- problem: onsite-tablet -->

## La tablette ne trouve pas le projecteur

**Vous voyez.** Le dessin part, mais le mur ne montre jamais la planète.

<!-- step: onsite-tablet-same -->

1. Mettez la tablette et le PC sur `KidsGalaxy`.

   **Ce que vous devez voir.** Les deux montrent ce même nom.

   **Sinon.** Quittez le Wi-Fi de la garderie.

<!-- step: onsite-tablet-sky -->

2. Dans Windows, ouvrez `http://127.0.0.1:8000/`.

   **Ce que vous devez voir.** Le ciel sombre.

   **Sinon.** Dans le dossier du projet, lancez `bash scripts/setup_room.sh`, puis ouvrez le mur de nouveau.

<!-- step: onsite-tablet-wait -->

3. Touchez Lancer une fois.
   Attendez environ 15 secondes.

   **Ce que vous devez voir.** La nouvelle planète sur le mur.

   **Sinon.** Rechargez la page du mur.
   Le mur se reconnecte aussi tout seul en environ 15 secondes.

<!-- fix: onsite-tablet -->

> **Si cela ne fonctionne pas**
>
> Vérifiez le voyant du routeur, puis l’adresse `192.168.0.52`, puis Docker Desktop.

<!-- problem: onsite-usb -->

## Ubuntu ne voit pas la tablette

**Vous voyez.** `No tablet is ready` après avoir branché le câble au PC.

<!-- step: onsite-usb-share -->

1. Suivez les étapes de partage USB du guide d’installation.
   Branchez une seule tablette, touchez Autoriser, puis attachez-la à Ubuntu.

   **Ce que vous devez voir.** `adb devices` finit par `device`.

   **Sinon.** Utilisez le même port USB que le code sur la carte papier.

<!-- fix: onsite-usb -->

> **Si cela ne fonctionne pas**
>
> Un câble de charge seule ne montre pas de tablette.
> Prenez un câble de données et attachez de nouveau.

<!-- problem: onsite-folder -->

## Une commande dit qu’elle ne trouve pas le script

**Vous voyez.** `No such file` après avoir collé une ligne.

<!-- step: onsite-folder-open -->

1. Ouvrez Ubuntu.
   Collez cette ligne.

```bash
cd /home/omega/kids-galaxy-projector
```

   **Ce que vous devez voir.** `pwd` affiche `/home/omega/kids-galaxy-projector`.

   **Sinon.** Vous avez collé la commande dans PowerShell ou dans le mauvais dossier.
   Ouvrez d’abord Ubuntu.

<!-- fix: onsite-folder -->

> **Si cela ne fonctionne pas**
>
> Le nom sur la ligne Ubuntu doit être `omega`.
> Fermez une fenêtre qui dit `root` et rouvrez Ubuntu.

<!-- problem: native-houston -->

## Houston est arrêté sur un PC Windows natif

**Vous voyez.** Le mur ne s’ouvre pas, et ce PC n’a pas l’application Ubuntu.

<!-- step: native-houston-start -->

1. Ouvrez le menu Démarrer.
   Choisissez Kids Galaxy.
   Choisissez Démarrer Houston.

   **Ce que vous devez voir.** Un message dit que Houston est prêt.

   **Sinon.** Choisissez État du service et journaux.
   Une boîte dit ce qui fonctionne et propose d’ouvrir les journaux.
   Demandez à une personne-ressource si Houston n’est pas installé.

<!-- step: native-houston-wall -->

2. Choisissez Ouvrir le mur du projecteur.

   **Ce que vous devez voir.** Le ciel sombre.

   **Sinon.** Ouvrez `http://127.0.0.1:8000/` sur ce PC.

<!-- fix: native-houston -->

> **Si cela ne fonctionne pas**
>
> Redémarrez le PC.
> Houston devrait démarrer tout seul.

<!-- problem: native-setup-failed -->

## L’installation Windows native a échoué

**Vous voyez.** L’installation s’arrête, ou l’assistant ne s’ouvre pas.
Ce PC n’a pas l’application Ubuntu.

<!-- step: native-setup-log -->

1. Lisez le message de l’installation. Il dit ce qui gêne.
   La même phrase est dans `%ProgramData%\KidsGalaxy\logs\setup-problem.txt`.

   **Ce que vous devez voir.** Une phrase, et ce qu’il faut faire.
   Sur un Windows français, un fichier d’installation à jour ne s’arrête pas au verrou des dossiers secrets.
   Si le dossier des certificats dit accès refusé, lancez le fichier d’installation plus récent en administrateur.

   **Sinon.** Montrez à une personne-ressource les dernières lignes de `install.log` dans le même dossier.

<!-- step: native-setup-port -->

2. La phrase dit-elle qu’un port est déjà utilisé ?
   Un autre programme tient la porte de la salle. C’est souvent une ancienne galaxie dans Ubuntu ou Docker.
   Arrêtez d’abord cette salle. La page [Une salle Windows sans Ubuntu](windows.md) dit comment.

   **Ce que vous devez voir.** `http://127.0.0.1:8000/` n’ouvre plus de ciel.

   **Sinon.** Redémarrez le PC et n’ouvrez ni Ubuntu ni Docker.

<!-- step: native-setup-retry -->

3. Relancez `KidsGalaxyServer-Setup.exe` en administrateur.
   Une clé de salle laissée en place n’empêche pas cette deuxième fois.
   Un dossier de certificats que personne ne peut ouvrir n’empêche pas cette deuxième fois.

   **Ce que vous devez voir.** L’installation se termine, et `http://127.0.0.1:8000/setup` s’ouvre.
   Aucune fenêtre PowerShell vide ne reste ouverte après l’installation.
   Pendant que Houston démarre, `install.log` peut dire qu’il attend. Cette ligne est normale.

   **Sinon.** Gardez `install.log` et demandez à une personne-ressource.

<!-- fix: native-setup-failed -->

> **Si cela ne fonctionne pas**
>
> N’installez pas Git seulement pour terminer Houston.
> Le fichier d’installation apporte déjà OpenSSL.
> Si un message français montre des lettres brisées, lancez le fichier d’installation plus récent.

<!-- problem: native-link -->

## Une tablette ne peut pas être associée sur Windows natif

**Vous voyez.** La page de préparation demande Ubuntu, ou l’association ne s’ouvre pas.

<!-- step: native-link-fresh -->

1. Ouvrez `http://127.0.0.1:8000/setup` sur ce PC.
   Allez à l’étape Tablette de gestion.
   Choisissez Associer la tablette de gestion et suivez les trois étapes.

   **Ce que vous devez voir.** Le carré reste sur cet ordinateur.
   La page ne demande jamais Ubuntu ni bash.

   **Sinon.** Restez sur ce PC. Une tablette ne peut pas ouvrir `/setup`.

<!-- step: native-link-later -->

2. Après qu’une tablette de gestion est associée, ouvrez le menu Démarrer.
   Choisissez Kids Galaxy.
   Choisissez Jumeler une tablette.
   Windows demande l’accord de l’administrateur.
   Tapez le code de préparation sur la page de préparation.

   **Ce que vous devez voir.** L’association reste ouverte pendant 15 minutes.

   **Sinon.** Demandez à une personne-ressource qui peut accepter la demande Windows.

<!-- step: native-link-door -->

3. Si un navigateur d’ordinateur ouvre `https://` et l’adresse de la salle, lisez la page.
   Cette porte est seulement pour les tablettes associées.
   Associez une tablette depuis la préparation sur ce PC.

   **Ce que vous devez voir.** Une courte page, pas une ligne de JSON.

   **Sinon.** Vérifiez que la tablette a sa carte de la salle.

<!-- fix: native-link -->

> **Si cela ne fonctionne pas**
>
> Toute personne à ce PC peut ouvrir `/setup`.
> Après qu’un gestionnaire existe, l’association demande l’accord de l’administrateur.
> La porte des tablettes demande encore une carte de la salle.

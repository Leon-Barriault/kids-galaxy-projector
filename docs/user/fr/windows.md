# Une salle Windows sans Ubuntu

Cette page est pour l’adulte qui prépare une salle sur un seul PC Windows.
Le fichier d’installation apporte tout ce qu’il faut à la salle.
Ce PC n’a besoin ni d’Ubuntu, ni de Docker, ni de lignes à taper chaque jour.
Une salle qui fonctionne dans Ubuntu garde son propre [guide de mise en service](production-setup.md).

<!-- section: who -->

## Pour qui est cette page

Vous pouvez le faire si vous savez installer un programme sur Windows.
Vous devez être administrateur de ce PC.
Le PC fonctionne avec Windows 10 ou Windows 11.
Le routeur, le projecteur et les tablettes sont ceux du [guide de mise en service](production-setup.md).
Les enfants ne devraient pas faire cette installation.

<!-- section: words -->

## Les mots utilisés

**Houston.** Le programme qui fait marcher la salle. Il démarre avec Windows.

**La barre.** Les petites icônes à côté de l’horloge. La planète Kids Galaxy s’y trouve.
Windows peut la cacher derrière la petite flèche. Glissez-la dehors une fois, et elle reste là.

**La page de préparation.** Cinq étapes sur ce PC. Une tablette ne peut jamais l’ouvrir.

<!-- section: setup -->

## Installer la salle

Environ 20 minutes.

<!-- step: win-old-room -->

1. Ce PC fait-il déjà marcher une galaxie dans Ubuntu ? Sinon, passez à l’étape suivante.
   Deux salles ne peuvent pas fonctionner sur un seul PC.
   Dans Ubuntu, allez dans le dossier du projet et collez cette ligne.

```bash
bash scripts/stop_room.sh
```

   Ouvrez ensuite PowerShell en administrateur dans le dossier du projet et collez ces deux lignes.

```powershell
powershell -ExecutionPolicy Bypass -File scripts\windows\kids-galaxy-autostart.ps1 -Remove
powershell -ExecutionPolicy Bypass -File scripts\windows\kids-galaxy-portproxy.ps1 -Remove
```

   **Ce que vous devez voir.** `http://127.0.0.1:8000/` n’ouvre plus de ciel.

   **Sinon.** Redémarrez le PC et n’ouvrez pas Ubuntu.
   Les tablettes de l’ancienne salle doivent être associées de nouveau.

<!-- step: win-file -->

2. Téléchargez [`KidsGalaxyServer-Setup.exe`](https://github.com/Leon-Barriault/kids-galaxy-projector/releases/latest/download/KidsGalaxyServer-Setup.exe), ou demandez-le à une personne-ressource.
   Prenez aussi le fichier [`KidsGalaxyServer-Setup.exe.sha256`](https://github.com/Leon-Barriault/kids-galaxy-projector/releases/latest/download/KidsGalaxyServer-Setup.exe.sha256).
   Ouvrez PowerShell dans ce dossier et collez cette ligne.

```powershell
Get-FileHash .\KidsGalaxyServer-Setup.exe
```

   **Ce que vous devez voir.** Le même long numéro que dans le deuxième fichier.

   **Sinon.** Ne lancez pas le fichier. Prenez-le de nouveau.

<!-- step: win-run -->

3. Ouvrez `KidsGalaxyServer-Setup.exe` et choisissez votre langue.
   Windows peut dire qu’il ne connaît pas ce programme.
   Choisissez Informations complémentaires, puis Exécuter quand même, seulement si les deux numéros étaient pareils.

   **Ce que vous devez voir.** Les mots `Kids Galaxy Houston est installé.`
   Une petite planète apparaît à côté de l’horloge.

   **Sinon.** L’installation dit ce qui gêne.
   Si un port est déjà utilisé, faites la première étape de cette page.

<!-- step: win-page -->

4. La page de préparation s’ouvre. Choisissez la langue, un nom pour la salle et le fuseau horaire.
   Choisissez aussi la province. Le mur montre ses fêtes.
   Choisissez Continuer.

   **Ce que vous devez voir.** L’étape Réseau et sécurité.

   **Sinon.** Cliquez sur la planète à côté de l’horloge avec le bouton droit.
   Choisissez Ouvrir l’assistant.

<!-- step: win-network -->

5. Lisez les quatre lignes sur le réseau.
   Si une ligne a un signe jaune, faites ce qu’elle dit. La page regarde de nouveau toute seule.

   **Ce que vous devez voir.** Quatre signes verts.

   **Sinon.** Connectez d’abord le PC au routeur de voyage.
   Le Wi-Fi d’une garderie garde souvent les tablettes loin du PC.

<!-- step: win-apps -->

6. L’installation a déjà mis les deux applications sur ce PC. Vous n’avez rien à construire ni à copier.
   L’étape suivante les donne à une tablette par code QR.

   **Ce que vous devez voir.** Le bouton Partager l’application, sous Obtenir l’application, à l’étape suivante.

   **Sinon.** Relancez le `KidsGalaxyServer-Setup.exe` le plus récent.

<!-- step: win-tablets -->

7. Sur la page de préparation, choisissez Associer la tablette de gestion et suivez ses trois étapes.
   Choisissez ensuite Continuer. La page dit comment associer chaque tablette enfant.

   **Ce que vous devez voir.** La page dit que la tablette est associée.

   **Sinon.** Lisez [Ajouter une tablette avec des codes QR](production-setup.md).

<!-- step: win-wall -->

8. Branchez le projecteur. Tenez la touche Windows, appuyez sur P, et choisissez Étendre.
   Sur la page de préparation, choisissez Ouvrir le mur du projecteur.

   **Ce que vous devez voir.** Le ciel remplit le projecteur. La page de préparation reste sur le PC.

   **Sinon.** Cliquez sur le ciel. Tenez les touches Windows et Maj, puis appuyez sur la flèche droite.
   Appuyez sur F11 pour le plein écran.

<!-- fix: setup -->

> **Si cela ne fonctionne pas**
>
> Relancez `KidsGalaxyServer-Setup.exe`. Il répare la salle et garde les planètes.
> Lisez ensuite la page [Quand quelque chose ne va pas](troubleshooting.md).

<!-- section: day -->

## Chaque jour

<!-- step: win-day-on -->

1. Allumez le routeur, le projecteur et le PC. Ouvrez votre session Windows.

   **Ce que vous devez voir.** La planète à côté de l’horloge dit que Houston est prêt.

   **Sinon.** Cliquez sur la planète avec le bouton droit et choisissez Démarrer Houston.

<!-- step: win-day-wall -->

2. Cliquez sur la planète avec le bouton droit et choisissez Ouvrir le mur du projecteur.
   Réveillez les tablettes.

   **Ce que vous devez voir.** Le ciel, et l’application de dessin sur les tablettes enfants.

   **Sinon.** Choisissez État du service et journaux dans le même menu.

<!-- step: win-day-off -->

3. À la fin, utilisez Avant de partir sur la tablette de gestion. Éteignez ensuite Windows.

   **Ce que vous devez voir.** Le lendemain, les planètes sont encore là, sans les noms.

   **Sinon.** La page de gestion a le même bouton. Ouvrez-la depuis la planète à côté de l’horloge.

Si vous oubliez le NIP de la page de gestion, ouvrez le menu Démarrer.
Choisissez Oublier le NIP de gestion, puis un nouveau NIP sur la page. Les planètes restent.

<!-- section: update -->

## Mettre la salle à jour

<!-- step: win-update -->

1. Ouvrez la page de la [plus récente version](https://github.com/Leon-Barriault/kids-galaxy-projector/releases/latest). Elle dit ce qui est nouveau.
   Téléchargez-y `KidsGalaxyServer-Setup.exe` et lancez-le sur ce PC.
   Faites-le avant l’arrivée des enfants. Aucune planète ne peut arriver pendant quelques minutes.

   **Ce que vous devez voir.** Les planètes, les réglages et les tablettes sont comme avant.

   **Sinon.** L’installation dit ce qui gêne. Relancez-la après.

<!-- section: copy -->

## Faire une copie de sécurité

La copie contient les clés de la salle. Rangez la clé USB sous clé.

<!-- step: win-copy -->

1. Cliquez sur la planète à côté de l’horloge avec le bouton droit et choisissez Arrêter Houston.
   Tapez `C:\ProgramData` dans la barre d’adresse d’un dossier. Windows cache ce dossier.
   Copiez le dossier `KidsGalaxy` sur une clé USB.
   Choisissez ensuite Démarrer Houston.

   **Ce que vous devez voir.** Le dossier `KidsGalaxy` sur la clé, avec `certs`, `state` et `uploads`.

   **Sinon.** Seule la personne qui a installé la salle peut copier ce dossier.

<!-- step: win-copy-back -->

2. Sur un nouveau PC, remettez d’abord le dossier dans `C:\ProgramData`.
   Lancez ensuite `KidsGalaxyServer-Setup.exe`.

   **Ce que vous devez voir.** Les planètes sont revenues, et les tablettes restent associées.

   **Sinon.** Le nouveau PC doit utiliser le même routeur. Associez de nouveau les tablettes qui ne le trouvent pas.

<!-- section: remove -->

## Retirer la salle

<!-- step: win-remove -->

1. Ouvrez les Paramètres de Windows, puis Applications. Choisissez Kids Galaxy Houston, puis Désinstaller.
   Windows demande s’il faut aussi effacer la salle. Choisissez Non pour garder les planètes, les réglages et les tablettes.
   Choisissez Oui pour repartir à neuf. C’est définitif, et chaque tablette devra être associée de nouveau.

   **Ce que vous devez voir.** La planète à côté de l’horloge n’est plus là.
   Une salle gardée reste dans `C:\ProgramData\KidsGalaxy`. La prochaine installation demande s’il faut l’utiliser.

   **Sinon.** Redémarrez le PC et essayez encore.
   N’effacez ce dossier à la main que si vous n’en avez plus jamais besoin.

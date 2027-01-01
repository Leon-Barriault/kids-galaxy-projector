# Préparer la salle pour qu’elle dure

Cette page est pour l’adulte qui prépare la salle.
Ce n’est pas le guide des programmeurs.
Les notes des programmeurs restent dans `DEVELOPMENT.md`.
Le guide d’installation a les photos des câbles et de la première planète.
Faites une étape à la fois.

<!-- section: who -->

## À qui s’adresse cette page

Vous pouvez le faire si vous savez coller une ligne dans Ubuntu.
Une personne-ressource aide pour le routeur et les tablettes.
Les enfants ne font pas cette préparation.

<!-- section: words -->

## Les mots que nous utilisons

**Ordinateur de la galaxie.** L’ordinateur qui crée l’image du mur.

**Porte des tablettes.** L’adresse que les tablettes utilisent.
Elle passe par le port `8443`.

**Carte d’identité.** Un petit fichier qui prouve quelle tablette parle.
Un enfant ne le tape jamais.

**Liste d’annulation.** La liste des tablettes perdues que la salle ne reconnaît plus.

**Clé de l’application.** Le sceau des applications de cette salle.

**Copie de secours.** Un fichier privé avec les planètes et les cartes d’identité.

**Mode verrouillé.** La tablette enfant reste dans l’application de dessin.

**Carte papier.** Une feuille que vous remplissez et gardez dans la salle.

<!-- section: hardware -->

## Quoi avoir sous la main

Achetez ceci avant le jour de l’installation.
Le guide d’installation liste le projecteur et les câbles.

<!-- step: hardware-computer -->

1. Le PC Windows 11 de cette salle.
   Ubuntu 22.04 tourne à l’intérieur, avec l’utilisateur `omega`.
   Il lui faut un port HDMI, ou un USB-C plus un adaptateur HDMI.
   Il doit ouvrir Chrome.

   **Ce que vous devez voir.** Windows montre un bureau sur le projecteur.

   **Sinon.** Suivez le guide d’installation pour placer l’ordinateur.

<!-- step: hardware-tablets -->

2. Deux tablettes Android.
   Une pour les enfants. Une pour un adulte.
   Lisez la section des specs avant d’acheter.

   **Ce que vous devez voir.** Les deux tablettes s’allument et chargent.

   **Sinon.** Essayez l’autre chargeur et un câble de données.

<!-- step: hardware-case -->

3. Un étui de caoutchouc épais et un protecteur d’écran pour la tablette enfant.
   Le rebord de l’étui doit dépasser le verre.
   Le bouton d’alimentation et le trou de charge doivent encore fonctionner.

   **Ce que vous devez voir.** Le rebord est plus haut que l’écran.

   **Sinon.** Rapportez l’étui. Achetez-en un avec un rebord relevé.

<!-- step: hardware-usb -->

4. Une clé USB, et un tiroir que vous pouvez barrer.
   La clé garde la copie de secours et la clé de l’application.
   Un câble USB de données sert aussi pour chaque tablette.

   **Ce que vous devez voir.** La clé apparaît quand vous la branchez à l’ordinateur.

   **Sinon.** Essayez un autre port USB.

<!-- step: hardware-power -->

5. Le chargeur fourni avec chaque tablette.
   Ne partagez pas un petit chargeur de téléphone avec la tablette enfant.

   **Ce que vous devez voir.** Une image de pile sur chaque tablette.

   **Sinon.** Enfoncez le câble jusqu’à ce qu’il tienne.

<!-- section: network -->

## Le routeur de voyage est le seul réseau

Environ 20 minutes.
Apportez ce routeur à chaque garderie.
Son Wi-Fi s’appelle `KidsGalaxy`.
L’adresse du PC sur ce réseau est `192.168.0.52`.
N’utilisez pas le Wi-Fi de la garderie.
Le point d’accès Windows est seulement un secours.
Ses limites sont dans la section du voyage.

<!-- step: network-paper -->

1. Prenez la carte papier.
   Écrivez le nom Wi-Fi `KidsGalaxy`.
   Écrivez le mot de passe du routeur de voyage sur la même carte.
   Gardez la carte avec l’adulte, pas avec les enfants.

   **Ce que vous devez voir.** `KidsGalaxy` et le mot de passe sont sur papier.

   **Sinon.** Ouvrez la page d’administration du routeur et lisez le nom sans fil.

<!-- step: network-address -->

2. L’adresse de l’ordinateur de la galaxie est `192.168.0.52`.
   Le routeur de voyage réserve cette adresse pour ce PC.
   Écrivez-la sur la carte papier.
   Le nom d’ordinateur à écrire est `kids-galaxy`.

   **Ce que vous devez voir.** Après un redémarrage, Ubuntu montre `192.168.0.52`.

   **Sinon.** Reprenez l’étape de réservation dans la section du voyage.
   Ne continuez pas avec une autre adresse.

<!-- step: network-ports -->

3. Écrivez ces ports sur la carte papier.
   Les tablettes utilisent `8443`.
   La page du mur utilise `8000` seulement sur l’ordinateur de la galaxie.
   La découverte de la salle utilise `5353`.
   L’adresse des tablettes est `https://192.168.0.52:8443`.

   **Ce que vous devez voir.** La carte papier a `192.168.0.52` et les trois numéros de port.

   **Sinon.** Copiez les numéros de cette étape avant de continuer.

<!-- step: network-isolation -->

4. Désactivez l’isolation des invités sur le routeur de voyage.
   Les tablettes doivent pouvoir voir le PC.
   Ne mettez pas le PC ni les tablettes sur le Wi-Fi de la garderie.

   **Ce que vous devez voir.** Une tablette sur `KidsGalaxy` peut ouvrir l’adresse plus tard.

   **Sinon.** Gardez l’ordinateur et les tablettes sur `KidsGalaxy`.

<!-- fix: network -->

> **Si cela ne fonctionne pas**
>
> 1. L’icône Wi-Fi doit dire `KidsGalaxy`.
> 2. Dans Ubuntu, collez `hostname -I` et cherchez `192.168.0.52`.
> 3. N’utilisez pas le Wi-Fi de la garderie. N’utilisez pas le Wi-Fi d’un café.

<!-- section: wsl -->

## Windows avec Ubuntu

Cette salle utilise le PC Windows nommé `DESKTOP-VJV7DLM`.
Ubuntu 22.04 tourne à l’intérieur, avec l’utilisateur `omega`.
Docker démarre déjà avec Ubuntu.
Faites cette section avant de préparer l’ordinateur de la galaxie.
Le seul Wi-Fi est le routeur de voyage nommé `KidsGalaxy`.
Ne joignez pas le Wi-Fi de la garderie.

<!-- step: wsl-version -->

1. Ouvrez PowerShell sur Windows.
   Collez cette ligne.

```powershell
systeminfo | findstr /B /C:"OS Name" /C:"OS Version"
```

   Puis collez cette ligne.

```powershell
wsl -l -v
```

   **Ce que vous devez voir.** Le nom du PC et un nom de distribution.
   Sur ce PC, le nom de distribution est `Ubuntu`.
   Windows 11, y compris la version 26H2, peut utiliser le mode miroir.
   Windows 10 utilise le mode NAT.
   Ouvrez Ubuntu dans ce dossier de projet et collez la ligne d’aide.
   Elle imprime les commandes Windows avec les vrais chemins.

```bash
bash scripts/print_windows_commands.sh
```

   L’aide imprime un dossier qui commence par `\\wsl$\` plus le nom de distribution.
   Sur ce PC, ce dossier contient `Ubuntu` et `omega`.

   **Sinon.** Demandez de l’aide avant de continuer. Le nom du PC doit être `DESKTOP-VJV7DLM`.
   Dans PowerShell, `wsl -l -q` montre le nom de distribution.

<!-- step: wsl-mirrored -->

2. Sur Windows 11, ouvrez le Bloc-notes.
   Enregistrez ce fichier sous `C:\Users\votre-nom\.wslconfig`.
   Le point devant le nom est obligatoire.

```ini
[wsl2]
networkingMode=mirrored
```

   Dans PowerShell, collez `wsl --shutdown`.
   Ouvrez Ubuntu de nouveau.
   Dans Ubuntu, collez `hostname -I`.

   **Ce que vous devez voir.** Une adresse qui commence par `192.168`.
   Sur ce PC, Ubuntu montre `192.168.0.52`.
   Elle doit correspondre à la carte papier.

   **Sinon.** Le fichier est dans le mauvais dossier, ou `wsl --shutdown` n’a pas été lancé.
   Utilisez alors l’étape NAT.

<!-- step: wsl-nat -->

3. Sur Windows 10, ou si le mode miroir ne tient pas, gardez le mode NAT.
   Ouvrez Ubuntu une fois pour qu’il ait une adresse.
   Ouvrez PowerShell en tant qu’administrateur.
   Collez la ligne de transfert que l’aide a imprimée.
   Cette ligne contient le nom de distribution et l’utilisateur Linux.

   **Ce que vous devez voir.** Une ligne qui dit que le port `8443` pointe vers une adresse qui commence par `172`.
   Les tablettes utilisent quand même l’adresse Windows de la carte papier.

   **Sinon.** Ouvrez Ubuntu d’abord. Le transfert a besoin qu’Ubuntu soit allumé.
   Relancez la même ligne après chaque `wsl --shutdown`.
   La tâche d’ouverture de session fait ce rafraîchissement pour vous.

<!-- step: wsl-firewall -->

4. Dans la même fenêtre PowerShell administrateur, collez la ligne de pare-feu que l’aide a imprimée.

   **Ce que vous devez voir.** Des règles pour `8443` et `5353`.
   Sur Windows 11 en mode miroir, une ligne parle aussi du pare-feu Hyper-V.
   Une règle déjà nommée KidsGalaxy est conservée.
   Le script n’ajoute pas une deuxième copie pour le même port.
   Les règles visent seulement un réseau privé.
   Une ligne dit aussi si un adaptateur branché est Public.

   **Sinon.** La fenêtre n’est pas une fenêtre administrateur.
   Fermez-la et ouvrez PowerShell avec Exécuter en tant qu’administrateur.
   Si le script dit que le réseau est Public, il imprime une ligne pour le mettre Privé.
   Lancez cette ligne seulement pour le routeur de voyage `KidsGalaxy`.
   Laissez un réseau de café en Public.
   Pour retirer les règles du script plus tard, ajoutez `-Remove` à la fin de la ligne.
   Les règles faites à la main restent en place.

<!-- step: wsl-mdns -->

5. Le nom `kids-galaxy.local` est un confort.
   En mode miroir, il peut marcher si le pare-feu laisse passer le port `5353`.
   Le routeur de voyage peut quand même cacher ce nom.
   En mode NAT, ce nom ne rejoint pas les tablettes.
   Ubuntu annoncerait une adresse `172` que les tablettes ne peuvent pas utiliser.
   Le script de transfert ne transporte que le port `8443`.
   Il ne transporte pas le nom.
   Dans les deux modes, écrivez l’adresse Windows sur la carte papier.
   Les tablettes doivent utiliser cette adresse.

   **Ce que vous devez voir.** La carte papier montre une adresse `192.168`, pas une adresse `172`.

   **Sinon.** Reprenez l’étape miroir ou l’étape NAT avant de construire les applications.

<!-- step: wsl-docker -->

6. Quittez Docker Desktop avant d’installer Docker dans Ubuntu.
   Éteignez le démarrage de Docker Desktop à l’ouverture de session.
   Dans Ubuntu, allez dans le dossier du projet.
   Collez la ligne des programmes de la section suivante.
   Si Docker Desktop tourne encore, cette ligne s’arrête.
   Quittez-le, puis relancez la ligne.
   Le script démarre Docker avec Ubuntu.
   Il ne crée pas de point d’accès Wi-Fi.

   **Ce que vous devez voir.** Les mots `The galaxy computer programs are installed.`
   Docker Desktop ne tourne pas.
   Sur ce PC, Docker démarre déjà avec Ubuntu.

   **Sinon.** Si la ligne s’arrête, vous devriez voir `Docker Desktop is running on Windows.`
   Quittez-le et relancez la ligne de l’hôte.
   Si Docker ne démarre pas avec Ubuntu, ajoutez ces lignes dans `/etc/wsl.conf`.

```ini
[boot]
systemd=true
```

   Lancez `wsl --shutdown` dans PowerShell, ouvrez Ubuntu, et relancez la ligne de l’hôte.
   Fermez Ubuntu et rouvrez-le avant `setup_room.sh`.
   Sinon Docker refuse encore votre utilisateur.

<!-- step: wsl-hotspot -->

7. Ne lancez pas le script Linux de point d’accès sur ce PC.
   Ubuntu dans Windows ne possède pas la carte Wi-Fi.
   Le script refuse de tourner.
   À chaque garderie, le PC et les tablettes joignent `KidsGalaxy`.
   Ne joignez pas le Wi-Fi de la garderie.
   Le point d’accès Windows est seulement un secours.
   Ses limites sont dans la section du voyage.

   **Ce que vous devez voir.** Le PC et une tablette montrent tous les deux `KidsGalaxy`.

   **Sinon.** Éteignez l’isolation des invités sur le routeur de voyage, comme dans la section réseau.

<!-- step: wsl-start -->

8. Windows n’ouvre pas Ubuntu tout seul après un redémarrage.
   Dans une fenêtre PowerShell administrateur, collez la ligne d’ouverture de session que l’aide a imprimée.

   **Ce que vous devez voir.** Les mots `The start task is in place.`
   La prochaine fois que vous ouvrez une session Windows, le programme de la galaxie démarre.

   **Sinon.** Ouvrez Ubuntu une fois avant cette ligne, pour que Windows voie le fichier.
   La tâche peut être lancée de nouveau sans risque.
   Si Windows demande une permission à l’ouverture de session, choisissez Oui.

<!-- step: wsl-wall -->

9. Branchez le projecteur sur le port HDMI.
   Appuyez ensemble sur la touche Windows et la touche P.
   Choisissez `Second screen only` pour le spectacle.
   Dans Ubuntu, collez cette ligne.

```bash
bash scripts/open_projector.sh
```

   Chrome s’ouvre en plein écran sur Windows à `http://127.0.0.1:8000/`.
   Un raccourci du Bureau nommé `Kids Galaxy wall` ouvre cette page en mode kiosque.
   Gardez le PC éveillé. Dans PowerShell, collez ces deux lignes.

```powershell
powercfg /change standby-timeout-ac 0
powercfg /change monitor-timeout-ac 0
```

   **Ce que vous devez voir.** Le mur montre la galaxie, et le PC branché ne s’endort pas.

   **Sinon.** Ouvrez Chrome vous-même à `http://127.0.0.1:8000/` et appuyez sur F11.
   Si l’image est sur l’écran du portable, appuyez sur la touche Windows, Maj, et la flèche droite.

<!-- section: travel -->

## Un réseau que vous pouvez transporter

La galaxie se déplace entre les garderies.
Une garderie peut n’avoir ni Wi-Fi ni Internet.
Utilisez la même adresse à chaque site.
Cette adresse est `192.168.0.52`.
Les applications des tablettes sont construites une fois pour cette adresse.
Vous ne les reconstruisez pas quand vous changez de salle.
Utilisez le routeur de voyage pour garder cette adresse.
Le point d’accès Windows ne peut pas l’utiliser.
Gardez le point d’accès Windows seulement comme secours.

<!-- step: travel-router -->

1. Achetez un petit routeur de voyage.
   Un Opal GLiNet ou un Beryl GLiNet convient.
   Le modèle Opal est `GL-SFT1200`.
   Le modèle Beryl est `GL-MT3000`.
   Chacun fonctionne sur USB-C ou sur une batterie externe.
   Un Opal coûte souvent de 35 à 50 dollars américains.
   Un Beryl coûte souvent de 80 à 110 dollars américains.
   Les prix changent. Ce n’est pas un prix de magasin.

   **Ce que vous devez voir.** La boîte indique une alimentation USB-C et le Wi-Fi.

   **Sinon.** Tout petit routeur qui peut enregistrer une adresse de PC peut faire ce travail.

<!-- step: travel-lan -->

2. Branchez le routeur sur le courant.
   Joignez son premier Wi-Fi depuis le PC.
   Ouvrez la page d’administration.
   Sur un routeur GLiNet neuf, cette page est souvent `http://192.168.8.1`.
   Réglez l’adresse du réseau local à `192.168.0.1`.
   Réglez le masque à `255.255.255.0`.
   Éteignez toute vérification qui a besoin d’Internet.
   Éteignez une page d’accueil et un interrupteur de coupure.
   Laissez le port Internet vide.

   **Ce que vous devez voir.** La page d’administration montre le réseau local `192.168.0.1`.
   Le routeur ne demande pas Internet.

   **Sinon.** Restez sur la première page d’administration et cherchez LAN ou DHCP.

<!-- step: travel-wifi -->

3. Réglez le nom du Wi-Fi à `KidsGalaxy`.
   Choisissez WPA2 ou WPA3.
   Créez un long mot de passe et écrivez-le sur la carte papier.
   Ne copiez pas un mot de passe de ce guide.

   **Ce que vous devez voir.** La carte papier a le nom du Wi-Fi et le mot de passe.

   **Sinon.** Ouvrez de nouveau la page sans fil et enregistrez.

<!-- step: travel-reserve -->

4. Sur le PC, ouvrez PowerShell et collez `getmac /v`.
   Trouvez l’adaptateur Wi-Fi.
   Écrivez son adresse physique sur la carte papier.
   Dans le routeur, enregistrez `192.168.0.52` pour cette adresse.
   Ubuntu dans Windows partage l’adresse Windows et la carte Wi-Fi Windows.
   Vous enregistrez la carte Windows.
   Il n’y a pas de carte Ubuntu séparée.
   Joignez le PC à `KidsGalaxy`.
   Dans Ubuntu, collez `hostname -I`.

   **Ce que vous devez voir.** Ubuntu montre `192.168.0.52`.

   **Sinon.** Oubliez les autres Wi-Fi sur le PC pour qu’il reste sur le routeur de voyage.
   Lancez `wsl --shutdown`, ouvrez Ubuntu, et vérifiez de nouveau.

<!-- step: travel-hotspot -->

5. Le point d’accès mobile de Windows est un secours.
   Son adresse est toujours `192.168.137.1`.
   Windows refuse souvent de le démarrer sans Internet à partager.
   Une fausse carte réseau peut le tromper.
   N’en construisez pas une pour une garderie.
   Le point d’accès s’éteint aussi quand la dernière tablette part.
   Partager le Wi-Fi pendant que le PC est aussi sur le Wi-Fi est peu fiable.
   Ubuntu peut ne pas voir cet adaptateur.
   Cette partie demande encore une vérification sur ce PC.
   L’adaptateur se montre souvent comme un réseau public.
   Si c’est le cas, mettez cet adaptateur en Privé, comme à l’étape du pare-feu.
   Collez la ligne de plan du point d’accès que l’aide a imprimée.
   Cette ligne finit par `-WhatIf` et ne démarre pas le point d’accès.

   **Ce que vous devez voir.** Le plan dit que le point d’accès a besoin d’une connexion à partager.
   Un vrai démarrage sans Internet doit s’arrêter.
   Il vous dit ensuite d’utiliser le routeur de voyage.

   **Sinon.** Utilisez le routeur de voyage.
   Ne passez pas la visite sur le point d’accès.

<!-- step: travel-cert -->

6. Les applications des tablettes gardent une adresse au moment de la construction.
   Des noms en plus sur la carte du serveur ne changent pas cette adresse.
   Construisez les applications une fois pour `192.168.0.52`.
   Ajoutez ensuite des noms de secours à la carte du serveur.
   Une adresse de secours peut encore correspondre à la carte.
   La carte de la salle et les cartes des tablettes restent les mêmes.
   Dans Ubuntu, collez cette ligne.

```bash
bash scripts/production_certs.sh add-addresses --ip 192.168.0.52 --ip 192.168.137.1 --dns kids-galaxy.local
```

   **Ce que vous devez voir.** Une ligne qui dit que la carte de la salle et les cartes des tablettes ont été gardées.
   La carte d’adresse couvre `192.168.0.52`, `192.168.137.1` et `kids-galaxy.local`.

   **Sinon.** Lancez `bash scripts/setup_room.sh` une fois pour que la carte de la salle existe.
   Relancez ensuite la ligne d’adresse.

<!-- step: travel-password -->

7. Un ordinateur Linux qui possède une carte Wi-Fi peut lancer le script de point d’accès.
   Le script crée un mot de passe et l’affiche.
   Écrivez ce mot de passe sur la carte papier.
   Le script n’utilise pas un mot de passe de ce guide.
   Ubuntu dans Windows ne peut pas lancer ce point d’accès.
   Il ne possède pas la carte Wi-Fi.
   Sur ce PC, utilisez le mot de passe du routeur de voyage.

   **Ce que vous devez voir.** La carte papier a le mot de passe du routeur de voyage.

   **Sinon.** Ne lancez pas le script Linux de point d’accès sur ce PC.
   Ubuntu le refuse. Lisez le mot de passe sur la page du routeur.

<!-- step: travel-arrive -->

8. Dans une nouvelle garderie, faites ces vérifications dans l’ordre.
   Branchez le PC et le projecteur.
   Branchez le routeur de voyage, ou alimentez-le avec la batterie externe.
   Attendez que son voyant Wi-Fi soit stable.
   Joignez le PC à `KidsGalaxy`.
   Ne joignez pas le Wi-Fi de la garderie.
   Quittez Docker Desktop s’il est ouvert.
   Ouvrez Ubuntu et allez dans le dossier du projet.
   Collez `hostname -I` et confirmez `192.168.0.52`.
   Collez `bash scripts/check_room.sh`.
   Joignez une tablette à `KidsGalaxy`.
   Ouvrez l’application enfant et envoyez un dessin.
   Ouvrez le mur avec `bash scripts/open_projector.sh`.

   **Ce que vous devez voir.** Le mur montre la nouvelle planète.

   **Sinon.** Si l’installation s’arrête, le PC est sur le mauvais réseau ou Docker Desktop tourne.
   Joignez `KidsGalaxy` et quittez Docker Desktop.
   Les tablettes gardent `192.168.0.52`.

<!-- step: travel-names -->

9. Sur la tablette de gestion, ouvrez l’onglet Planètes.
   Sous Avant de partir, touchez Effacer les noms.
   Confirmez la question.
   Les noms ne sont pas dans la copie de secours sur la clé USB.

   **Ce que vous devez voir.** Les noms des planètes ont disparu.

   **Sinon.** Restez sur la tablette de gestion et touchez Effacer les noms de nouveau.

<!-- step: travel-pack -->

10. Quand vous rangez l’étui, faites ces vérifications.
   Fermez Chrome sur le PC du mur.
   Éteignez Windows.
   Débranchez le câble du projecteur.
   Débranchez le routeur et la batterie externe.
   Mettez la carte papier, les tablettes, les chargeurs et le routeur dans l’étui.
   Les tablettes gardent leurs applications.
   Vous ne les reconstruisez pas pour le prochain site.

   **Ce que vous devez voir.** L’étui contient le routeur, la carte papier et les deux tablettes.

   **Sinon.** Laissez une note sur l’étui pour la pièce manquante avant la prochaine visite.

<!-- section: specs -->

## Specs minimales des tablettes

Ces faits viennent de la construction de l’application.
La page de la tablette enfant les répète pour la personne qui s’occupe des tablettes.

<!-- step: specs-android -->

1. L’application enfant permet Android 8 ou plus récent.
   Le numéro de construction pour cela est l’API 26.
   L’application vise l’API 36.
   Achetez Android 9 ou plus récent quand vous le pouvez.
   Android 9 donne un verrou plus fort sur le volet.

   **Ce que vous devez voir.** Paramètres, puis À propos de la tablette, montre Android 9 ou plus récent.

   **Sinon.** Android 8 peut encore lancer l’application. Demandez si le mode verrouillé est trop faible.

<!-- step: specs-screen -->

2. L’application ne fixe pas la taille de l’écran.
   Elle fonctionne à la verticale et à l’horizontale.
   Un écran de 10 pouces est plus facile pour les petites mains.
   Un écran de 8 pouces peut convenir.

   **Ce que vous devez voir.** La page de dessin remplit la tablette.

   **Sinon.** Utilisez la plus grande tablette pour les enfants.

<!-- step: specs-memory -->

3. La construction ne fixe pas une taille de mémoire.
   Pour la salle, prévoyez 3 Go de mémoire ou plus.
   Une tablette de 2 Go peut sembler juste pendant qu’un enfant dessine.

   **Ce que vous devez voir.** La boîte de la tablette indique 3 Go ou plus.

   **Sinon.** Préférez une autre tablette si la boîte indique 2 Go.

<!-- step: specs-play -->

4. L’application n’a pas besoin des services Google Play.
   N’ajoutez pas de compte Google sur la tablette enfant.
   La boutique Play est cachée plus tard par le mode verrouillé.

   **Ce que vous devez voir.** La préparation de la tablette permet de sauter le compte.

   **Sinon.** Effacez la tablette et sautez le compte. Le mode verrouillé ne s’active pas si un compte est présent.

<!-- step: specs-wifi -->

5. L’application n’exige pas une bande Wi-Fi.
   Le 2,4 GHz et le 5 GHz fonctionnent tous les deux.
   La tablette doit rester sur le même réseau que l’ordinateur.

   **Ce que vous devez voir.** Le nom Wi-Fi de la tablette correspond à la carte papier.

   **Sinon.** Joignez `KidsGalaxy` avant d’activer le mode verrouillé.

<!-- step: specs-fire -->

6. Une tablette Amazon Fire n’est pas la tablette enfant prise en charge.
   L’application de dessin peut s’installer, car les services Play ne sont pas requis.
   Le mode verrouillé sur Fire OS n’est pas promis.
   Préférez une Lenovo Tab ou une Samsung Galaxy Tab.
   Si la commande de verrou échoue, ne donnez pas cette tablette Fire aux enfants.

   **Ce que vous devez voir.** La tablette est une tablette Android normale, pas une tablette Fire.

   **Sinon.** Lisez la section des limites sur la page de la tablette enfant avant de compter sur une tablette Fire.

<!-- section: computer -->

## Préparer l’ordinateur de la galaxie

Environ 40 minutes la première fois.

<!-- step: computer-linux -->

1. Joignez `KidsGalaxy` sur le PC.
   Quittez Docker Desktop, et laissez-le fermé.
   Ouvrez Ubuntu. Le nom sur la ligne est `omega`.

   **Ce que vous devez voir.** Le nom `omega`.

   **Sinon.** Cliquez sur Démarrer, tapez Ubuntu, et ouvrez cette application.

<!-- step: computer-packages -->

2. Allez dans le dossier du projet, puis collez la ligne de l’hôte.

```bash
cd /home/omega/kids-galaxy-projector && bash scripts/setup_host.sh
```

   Tapez le mot de passe Ubuntu de `omega` s’il le demande.
   Vous ne verrez pas les lettres.

   **Ce que vous devez voir.** Les mots `The galaxy computer programs are installed.`

   **Sinon.** Si Docker Desktop tourne, la ligne s’arrête.
   Vous devriez voir `Docker Desktop is running on Windows.`
   Quittez-le et relancez la ligne.

<!-- step: computer-login -->

3. Fermez Ubuntu et rouvrez-le.
   Cela permet à `omega` d’utiliser Docker.

   **Ce que vous devez voir.** Le nom `omega` est revenu.

   **Sinon.** Redémarrez le PC, ouvrez la session, et rouvrez Ubuntu.

<!-- step: computer-setup -->

4. Retournez dans le dossier du projet, puis collez la ligne de la salle.

```bash
cd /home/omega/kids-galaxy-projector && bash scripts/setup_room.sh
```

   Attendez. Le premier passage peut prendre plusieurs minutes.

   **Ce que vous devez voir.** Les mots `The galaxy computer is running.`
   Vous devriez aussi voir `https://192.168.0.52:8443`.

   **Sinon.** Si le PC n’est pas à `192.168.0.52`, l’installation s’arrête et garde cette adresse.
   Joignez `KidsGalaxy` et relancez la ligne.

<!-- fix: computer -->

> **Si cela ne fonctionne pas**
>
> 1. Si Docker Desktop tourne, quittez-le et relancez la ligne de l’hôte.
> 2. Si l’adresse n’est pas `192.168.0.52`, joignez le routeur de voyage.
> 3. Ne changez pas l’adresse, sauf si vous voulez vraiment déplacer la salle.
> 4. Une personne-ressource utilise `CHANGE_ADDRESS=1` et un nouveau `SERVER_IP`, puis reconstruit les applications.

<!-- section: docker -->

## L’image du programme de la galaxie

L’ordinateur construit le programme. Il ne télécharge pas une copie publique.

<!-- step: docker-build -->

1. La ligne d’installation de la section précédente construit l’image.
   Le nom de l’image est `kids-galaxy-houston:room`.
   La porte des tablettes utilise l’image nginx nommée `nginx:stable-alpine`.
   La première installation et une mise à jour ont besoin d’Internet.
   Ensuite, la salle démarre sans Internet.

   **Ce que vous devez voir.** La ligne d’installation finit par le message de démarrage.
   Sans Internet, elle dit aussi `Starting the copy that is already on this computer.`
   C’est normal.

   **Sinon.** Lancez `bash scripts/check_room.sh` et lisez les dernières lignes.

<!-- step: docker-tag -->

2. Laissez le nom d’image `room`.
   Une mise à jour garde l’image précédente sous le nom `previous`.

   **Ce que vous devez voir.** Vous n’avez pas à taper un nom d’image pendant l’installation.

   **Sinon.** Demandez de l’aide avant de renommer des images.

<!-- step: docker-health -->

3. Collez cette ligne.

```bash
bash scripts/check_room.sh
```

   **Ce que vous devez voir.** Les mots `The room check passed.`
   Une ligne qui dit `Look soon` est un avertissement, pas un échec.

   **Sinon.** Relancez `bash scripts/setup_room.sh`.

<!-- section: certificates -->

## Faire les cartes d’identité

L’installation fait déjà les premières cartes.
Cette section montre comment les regarder.

<!-- step: cert-init -->

1. Collez cette ligne si vous devez refaire les cartes.

```bash
bash scripts/production_certs.sh init
```

   Un second passage garde la carte de la salle.
   La première carte enfant s’appelle `kid-1`.
   La première carte adulte s’appelle `manager-1`.
   Les cartes durent 825 jours, sauf si une personne-ressource change cela.

   **Ce que vous devez voir.** Les mots `ID cards are ready` et une adresse.

   **Sinon.** Joignez le Wi-Fi pour que l’ordinateur ait une adresse, puis relancez la ligne.

<!-- step: cert-password -->

2. Le fichier du mot de passe reste sur l’ordinateur.
   Le chemin est `houston/certs/p12-password`.
   Ne l’envoyez pas par courriel.
   Ne le lisez pas à voix haute près des enfants.

   **Ce que vous devez voir.** Le fichier est là après l’init. Vous n’avez pas à l’ouvrir.

   **Sinon.** Relancez la ligne d’init.

<!-- step: cert-list -->

3. Collez cette ligne.

```bash
bash scripts/production_certs.sh list
```

   **Ce que vous devez voir.** `kid-1` et `manager-1`, chacun avec une date.

   **Sinon.** Lancez la ligne d’init, puis la ligne de liste.

<!-- section: renew -->

## Renouveler une carte

<!-- step: renew-when -->

1. Lancez la vérification de la salle une fois par mois.
   Si elle dit que la carte d’adresse expire dans les 30 jours, renouvelez-la.
   Les cartes des tablettes restent valides si seule la carte d’adresse est renouvelée.
   La vérification dit aussi quand la carte d’une tablette va expirer.
   Une tablette de gestion liée avec un code QR a un an. Une tablette d’enfant en a deux.
   Liez cette tablette de nouveau avant la date.
   Après la date, la tablette dit elle-même qu’elle n’est plus associée.

   **Ce que vous devez voir.** La vérification dit que la carte d’adresse est à jour.

   **Sinon.** Faites l’étape suivante.

<!-- step: renew-server -->

2. Collez cette ligne quand la carte d’adresse approche de sa date.
   L’adresse reste `192.168.0.52`.

```bash
NEW_CERTIFICATES=1 bash scripts/setup_room.sh
```

   Ne reconstruisez pas les applications des tablettes pour ce renouvellement.
   Pour déplacer la salle exprès, une personne-ressource utilise `CHANGE_ADDRESS=1` et un nouveau `SERVER_IP`.
   Puis reconstruisez les applications des tablettes.

   **Ce que vous devez voir.** Le message de démarrage, et la même adresse `192.168.0.52`.

   **Sinon.** Vérifiez la carte papier et la réservation du routeur de voyage.

<!-- step: renew-crl -->

3. Collez cette ligne si la vérification demande de rafraîchir la liste d’annulation.

```bash
bash scripts/production_certs.sh renew-crl
```

   **Ce que vous devez voir.** Les mots `The cancel list is up to date.`

   **Sinon.** Lancez la ligne d’init, puis cette ligne de nouveau.

<!-- section: lost -->

## Annuler une tablette perdue

Faites ceci le jour même où une tablette enfant manque.

<!-- step: lost-name -->

1. Lisez le nom sur le ruban de l’étui.
   Exemple. `kid-1`.

   **Ce que vous devez voir.** Un nom court avec des lettres, des chiffres ou des tirets.

   **Sinon.** Lancez la commande de liste dans la section des cartes.

<!-- step: lost-command -->

2. Collez cette ligne avec le vrai nom.

```bash
bash scripts/production_certs.sh revoke-tablet --name kid-1
```

   **Ce que vous devez voir.** Les mots `The card for kid-1 is cancelled.`
   La ligne suivante dit que la porte des tablettes a redémarré.

   **Sinon.** Vérifiez le nom avec la commande de liste et relancez la ligne.

<!-- step: lost-rebuild -->

3. Ne donnez plus cette tablette aux enfants.
   Quand vous avez un remplacement, utilisez la page de la tablette enfant.
   La commande de remplacement fait une nouvelle carte.

   **Ce que vous devez voir.** La commande de liste montre l’ancien nom comme annulé.

   **Sinon.** Relancez la ligne d’annulation. Un second passage est sûr.

<!-- fix: lost -->

> **Si cela ne fonctionne pas**
>
> 1. Lancez `bash scripts/production_certs.sh list`.
> 2. Utilisez le nom de cette liste.
> 3. Demandez de l’aide si la porte des tablettes n’a pas redémarré.

<!-- section: qr-pair -->

## Ajouter une tablette avec des codes QR

Une tablette ou un téléphone Android reçoit tout de deux codes, pour le Wi-Fi et l’application.
L’application trouve ensuite la salle toute seule.
Aucun câble USB et aucun Internet ne sont nécessaires.

Le mode verrouillé de la tablette enfant est différent. `provision_kid_tablet.sh` demande encore un effacement d’usine et un câble USB.

<!-- step: qr-files -->

1. Les deux applications viennent avec la salle. L’installateur Windows les apporte.
   Dans Ubuntu, l’installation et la mise à jour les téléchargent. S’il en manque une, collez cette ligne.

```bash
bash scripts/get_app_files.sh
```

   Une salle qui signe ses propres applications utilise plutôt `bash scripts/build_tablets.sh --share`.

   **Ce que vous devez voir.** Les mots `Both tablet apps are ready to share.`

   **Sinon.** Cette ligne demande Internet. Réessayez à la maison, avant la visite.

<!-- step: qr-setup -->

2. Pour la première tablette, ouvrez `http://127.0.0.1:8000/setup` sur l’ordinateur de la galaxie.
   Sa première étape demande le nom, le fuseau horaire et la province de la salle.
   Le mur montre les fêtes de cette province.
   Allez ensuite à l’étape Tablette de gestion.
   Choisissez Associer la tablette de gestion.

   **Ce que vous devez voir.** Trois étapes côte à côte : Se connecter au Wi-Fi, Obtenir l’application, Associer à la salle.

   **Sinon.** Si une tablette de gestion est déjà associée, ce bouton n’est plus là. L’étape 6 ajoute une tablette depuis celle-ci.

<!-- step: qr-wifi -->

3. Tapez le nom et le mot de passe du Wi-Fi, puis choisissez Afficher le code.
   L’ordinateur s’en souvient pour la prochaine tablette.
   Scannez le premier code avec l’appareil photo de la tablette.

   **Ce que vous devez voir.** La tablette se connecte au Wi-Fi de la salle.

   **Sinon.** Connectez le Wi-Fi à la main. Si la tablette dit qu’il n’y a pas Internet, restez connecté.

<!-- step: qr-app -->

4. Choisissez Partager l’application et scannez le deuxième code avec l’appareil photo.
   Une page s’ouvre sur la tablette. Appuyez sur Télécharger l’application et suivez ses trois étapes.
   Android demande une fois si le navigateur peut installer des applications. Autorisez-le.

   **Ce que vous devez voir.** Gestionnaire Kids Galaxy est dans la liste des applications.

   **Sinon.** Le lien ferme après 10 minutes. Choisissez de nouveau Partager l’application.
   Si l’ordinateur dit qu’un fichier manque, refaites la première étape.

<!-- step: qr-link -->

5. Ouvrez l’application sur la tablette. Elle trouve la salle toute seule et montre un numéro.
   Comparez-le avec le numéro de la troisième étape sur l’ordinateur. S’il est pareil, choisissez Autoriser.

   **Ce que vous devez voir.** La page dit que la tablette est associée.

   **Sinon.** Laissez la page ouverte : une tablette peut seulement demander pendant ce temps.
   Si la tablette ne trouve rien, choisissez Afficher le code. Touchez Scanner le code QR sur la tablette et scannez-le.
   Si les numéros sont différents, choisissez Non, refuser.

<!-- step: qr-later -->

6. Ajoutez les tablettes suivantes depuis une tablette de gestion, ou depuis la page de gestion de l’ordinateur.
   Choisissez Tablettes, puis Ajouter une tablette. Les trois étapes sont les mêmes.
   La tablette de gestion montre aussi le numéro. Comparez-le là et choisissez Autoriser.

   **Ce que vous devez voir.** La nouvelle tablette est dans la liste.

   **Sinon.** Si la tablette de gestion montre seulement l’étape Associer à la salle, l’ordinateur a une version plus ancienne. Mettez-le à jour.
   Si la tablette de gestion ne montre aucun numéro, son application est plus ancienne. Utilisez Afficher le code, ou mettez l’application à jour.

Les codes n’apparaissent jamais sur le mur du projecteur.

Sur Windows natif, il n’y a pas Ubuntu. Sur une salle neuve, ouvrez `/setup` et associez la tablette de gestion. Ensuite, utilisez Jumeler une tablette dans le menu Démarrer. Windows demande l’accord de l’administrateur. Toute personne à l’ordinateur de la salle peut ouvrir `/setup`. Après qu’un gestionnaire existe, l’association demande cet accord. La porte des tablettes demande encore une carte de la salle.

<!-- section: tablets -->

## Signer et installer les applications

Environ 40 minutes la première fois.
Une tablette enfant plus tard utilise la commande de remplacement.

<!-- step: tablets-key -->

1. Collez cette ligne.

```bash
bash scripts/create_tablet_keystore.sh
```

   **Ce que vous devez voir.** Les mots `The app key is ready.`
   Un second passage dit que la clé a été laissée en place.

   **Sinon.** Installez Java ou Android Studio, puis relancez la ligne.

<!-- step: tablets-build -->

2. Collez cette ligne.

```bash
bash scripts/build_tablets.sh
```

   **Ce que vous devez voir.** Les mots `BUILD SUCCESSFUL`.

   **Sinon.** Si les outils Android manquent, une personne-ressource doit installer Android Studio.

<!-- step: tablets-kid -->

3. Effacez la tablette enfant.
   Sautez chaque compte.
   Activez le débogage USB, comme dans le guide d’installation.
   Branchez-la seule.
   Partagez-la avec Ubuntu avant cette ligne. Ubuntu ne voit pas le câble tout seul.
   Collez cette ligne.

```bash
bash scripts/prepare_kid_tablet.sh
```

   **Ce que vous devez voir.** L’application de dessin remplit l’écran.
   La ligne indique aussi le nombre de secondes.

   **Sinon.** Si la ligne dit qu’aucune tablette n’est prête, répétez les étapes de partage USB.
   Puis effacez la tablette de nouveau si un compte est encore dessus.

<!-- step: tablets-manager -->

4. Débranchez la tablette enfant.
   Branchez la tablette de gestion.
   Ne l’effacez pas, sauf si vous le voulez.
   Collez cette ligne.

```bash
bash scripts/prepare_manager_tablet.sh
```

   **Ce que vous devez voir.** Gestionnaire Kids Galaxy est dans la liste des applications.
   Cette tablette n’est pas verrouillée.

   **Sinon.** Touchez Autoriser sur la tablette et utilisez un câble de données.

<!-- section: first-run -->

## Vérifications du premier démarrage

<!-- step: first-check -->

1. Collez cette ligne sur l’ordinateur de la galaxie.

```bash
bash scripts/check_room.sh
```

   **Ce que vous devez voir.** `The room check passed.`

   **Sinon.** Lancez `bash scripts/setup_room.sh`, puis la vérification de nouveau.

<!-- step: first-sky -->

2. Collez cette ligne.

```bash
bash scripts/open_projector.sh
```

   Appuyez sur F11.

   **Ce que vous devez voir.** Un ciel sombre et les mots d’attente sur le mur.

   **Sinon.** Vérifiez le HDMI et le bouton source du projecteur.

<!-- step: first-planet -->

3. Sur la tablette enfant, dessinez un trait et touchez Lancer.

   **Ce que vous devez voir.** La planète apparaît sur le mur.

   **Sinon.** Utilisez le guide de dépannage. Vérifiez d’abord le nom du Wi-Fi.

<!-- step: first-reboot -->

4. Redémarrez la tablette enfant avec le menu d’alimentation.
   Attendez qu’elle revienne.

   **Ce que vous devez voir.** L’application de dessin est ouverte de nouveau. Vous ne choisissez pas la salle.

   **Sinon.** Lisez la section du démarrage sur la page de la tablette enfant.

<!-- section: backup -->

## Faire une copie de secours

Faites ceci après que la première planète fonctionne.
Refaites-le une fois par semaine.

<!-- step: backup-run -->

1. Collez cette ligne.

```bash
BACKUP_PASSPHRASE=choose-a-secret bash scripts/backup_room.sh
```

   **Ce que vous devez voir.** Un chemin qui finit par `.tar.gz.gpg`.
   Gardez le secret hors de la clé USB.

   **Sinon.** Lancez l’installation une fois, puis cette ligne de nouveau.

<!-- step: backup-usb -->

2. Branchez la clé USB.
   Copiez le fichier `.tar.gz.gpg` et le fichier `.sha256` à côté sur la clé.
   Débranchez la clé.

   **Ce que vous devez voir.** Les deux fichiers sont sur la clé.

   **Sinon.** Copiez les deux fichiers. Le fichier de contrôle doit rester à côté de la copie.

<!-- step: backup-drawer -->

3. Mettez la clé dans le tiroir barré.
   La copie contient les cartes d’identité et la clé de l’application.
   Ne l’envoyez pas par courriel.

   **Ce que vous devez voir.** La clé est dans le tiroir, pas dans un sac près de la porte.

   **Sinon.** Déplacez-la avant l’arrivée des enfants.

<!-- section: restore -->

## Remettre une copie de secours

<!-- step: restore-from -->

1. Branchez la clé USB.
   Collez cette ligne avec le vrai nom de fichier.

```bash
BACKUP_PASSPHRASE=choose-a-secret bash scripts/restore_room.sh --from /media/usb/kids-galaxy-DATE.tar.gz.gpg
```

   **Ce que vous devez voir.** Les mots `The files are back.`

   **Sinon.** Vérifiez le nom du fichier. Si le contrôle a échoué, n’utilisez pas cette copie.

<!-- step: restore-start -->

2. Collez cette ligne.

```bash
bash scripts/setup_room.sh
```

   **Ce que vous devez voir.** Le message de démarrage.

   **Sinon.** Lancez la vérification de la salle et lisez les dernières lignes.

<!-- step: restore-check -->

3. Ouvrez la page du mur et cherchez les anciennes planètes.

   **Ce que vous devez voir.** Les planètes d’avant la copie sont sur le mur.

   **Sinon.** Confirmez que vous avez remis la copie la plus récente, pas une plus vieille.

<!-- section: update -->

## Mettre la salle à jour

<!-- step: update-version -->

1. Faites d’abord une copie de secours, comme dans la section plus haut.
   Ouvrez ensuite la page de la [plus récente version](https://github.com/Leon-Barriault/kids-galaxy-projector/releases/latest). Elle dit ce qui est nouveau.
   Son nom est en haut, comme `v1.7.0`.
   Collez cette ligne avec ce nom.

```bash
bash scripts/update_room.sh --version v1.7.0
```

   **Ce que vous devez voir.** La vérification de la salle réussit à la fin.

   **Sinon.** Une salle de la version 1.3.0 s’arrête une fois, et l’ancien programme continue. Faites l’étape suivante.
   Dans une autre salle, la commande remet le programme précédent. Lisez ses dernières lignes.

<!-- step: update-rebuild -->

2. Utilisez cette ligne quand la mise à jour dit `This room comes from version 1.3.0`.
   Une personne-ressource s’en sert aussi quand les fichiers sur l’ordinateur sont déjà les bons.

```bash
bash scripts/update_room.sh --rebuild
```

   **Ce que vous devez voir.** La même vérification réussie.

   **Sinon.** Lancez la commande de retour de la section suivante.

<!-- step: update-see -->

3. Regardez le mur après la mise à jour.
   Envoyez une planète depuis la tablette enfant.

   **Ce que vous devez voir.** La planète apparaît encore.

   **Sinon.** Revenez en arrière, puis demandez de l’aide.

<!-- section: rollback -->

## Revenir au programme précédent

<!-- step: rollback-run -->

1. Collez cette ligne.

```bash
bash scripts/rollback_room.sh
```

   **Ce que vous devez voir.** Les mots `The previous program is running.`
   Puis la vérification de la salle réussit.

   **Sinon.** Si on vous dit qu’il n’y a pas d’ancienne copie, demandez de l’aide. Ne continuez pas les mises à jour.

<!-- step: rollback-see -->

2. Regardez le mur.

   **Ce que vous devez voir.** Le ciel est revenu. Les anciennes planètes sont encore là.

   **Sinon.** Lancez la vérification. Les planètes vivent dans la copie de secours si le disque a été remplacé.

<!-- section: watch -->

## Quoi surveiller

<!-- step: watch-check -->

1. Chaque semaine, collez cette ligne.

```bash
bash scripts/check_room.sh
```

   **Ce que vous devez voir.** `The room check passed.`

   **Sinon.** Suivez la ligne qui a échoué. L’installation, le renouvellement ou l’espace disque sont les correctifs habituels.

<!-- step: watch-logs -->

2. Si la vérification échoue, collez cette ligne.

```bash
docker compose -f docker-compose.secure.yml logs --tail 40
```

   **Ce que vous devez voir.** Des lignes récentes. Demandez de l’aide si la même erreur se répète.

   **Sinon.** Une personne-ressource peut lire les lignes. Vous n’avez pas à corriger le code.

<!-- step: watch-disk -->

3. Lisez la ligne d’espace libre dans la vérification.
   Faites une copie de secours avant que le disque soit presque plein.
   La salle garde jusqu’à 30 planètes.

   **Ce que vous devez voir.** L’espace libre n’est pas décrit comme presque plein.

   **Sinon.** Demandez de libérer de l’espace après une copie de secours.

<!-- section: golive -->

## Liste de mise en service

Faites ceci dans l’ordre le jour où les enfants utiliseront la salle.

<!-- step: golive-paper -->

1. La carte papier a le nom du Wi-Fi, l’adresse de l’ordinateur et le port `8443`.

   **Ce que vous devez voir.** Vous pouvez lire l’adresse sans ouvrir Terminal.

   **Sinon.** Remplissez la carte avant l’arrivée des enfants.

<!-- step: golive-check -->

2. Lancez `bash scripts/check_room.sh`.

   **Ce que vous devez voir.** `The room check passed.`

   **Sinon.** Ne mettez pas la salle en service. Corrigez d’abord la ligne échouée.

<!-- step: golive-lock -->

3. Sur la tablette enfant, appuyez sur Accueil.

   **Ce que vous devez voir.** L’application de dessin reste ouverte.

   **Sinon.** Relancez `bash scripts/prepare_kid_tablet.sh` sur une tablette effacée.

<!-- step: golive-manager -->

4. Ouvrez l’application de gestion.

   **Ce que vous devez voir.** Vous pouvez quitter l’application. Elle n’est pas verrouillée.

   **Sinon.** Vous avez branché la tablette enfant par erreur. Préparez de nouveau la tablette de gestion.

<!-- step: golive-planet -->

5. Lancez une planète.

   **Ce que vous devez voir.** Elle apparaît sur le mur.

   **Sinon.** Utilisez le guide de dépannage.

<!-- step: golive-backup -->

6. Faites une copie de secours, comme dans la section Faire une copie de secours. Copiez les deux fichiers sur la clé USB.

   **Ce que vous devez voir.** La clé est dans le tiroir barré.

   **Sinon.** Faites-le avant de dire que la salle est prête.

<!-- step: golive-case -->

7. La tablette enfant a l’étui et le protecteur d’écran.
   Le nom est sur un ruban sur l’étui.

   **Ce que vous devez voir.** Le rebord dépasse le verre.

   **Sinon.** Arrêtez-vous et posez l’étui. Lisez la page de la tablette enfant.

<!-- step: golive-reboot -->

8. Redémarrez la tablette enfant une fois.

   **Ce que vous devez voir.** L’application de dessin revient toute seule.

   **Sinon.** Lisez la section du démarrage sur la page de la tablette enfant avant la mise en service.

<!-- section: kid -->

## La tablette enfant

De jeunes enfants vont tenir cette tablette.
La page suivante est celle à imprimer pour eux.

<!-- step: kid-page -->

1. Lisez `docs/user/fr/kid-tablet.md` avant qu’un premier enfant utilise la tablette.
   Elle couvre l’étui, le mode verrouillé, la charge, les chutes et un remplacement.

   **Ce que vous devez voir.** Vous pouvez suivre cette page sans celle-ci ouverte.

   **Sinon.** Faites les étapes d’étui et de verrou là-bas avant la mise en service.

<!-- step: kid-replace -->

2. Pour remplacer une tablette enfant perdue ou brisée, effacez la nouvelle et collez cette ligne avec les vrais noms.

```bash
bash scripts/replace_kid_tablet.sh --name kid-2 --old-name kid-1
```

   **Ce que vous devez voir.** L’application de dessin remplit la nouvelle tablette.
   La commande indique le nombre de secondes.

   **Sinon.** La première construction peut prendre environ 30 minutes. Une suivante est plus courte. Lisez la page de la tablette enfant.

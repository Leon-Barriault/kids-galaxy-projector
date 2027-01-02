# Projecteur Kids Galaxy 🌍🚀

Système complet et adapté aux enfants : ils dessinent une planète sur une tablette Android et la voient apparaître en direct dans une galaxie 3D projetée, rendue par un ordinateur portable ou de bureau relié à un projecteur.

**English** : [README.md](README.md)

![Le mur en quatre images : les planètes autour du soleil, une planète de près avec un satellite et un astronaute, l’Halloween et Noël](docs/user/images/wall.jpg)

## Téléchargement

### [⬇ KidsGalaxyServer-Setup.exe](https://github.com/Leon-Barriault/kids-galaxy-projector/releases/latest/download/KidsGalaxyServer-Setup.exe)

Tout ce qu’il faut à l’ordinateur de la salle, sur Windows 10 ou 11. Sans Docker, sans Ubuntu.

- C’est la plus récente version. [Sa page](https://github.com/Leon-Barriault/kids-galaxy-projector/releases/latest) dit ce qui est nouveau. L’[empreinte](https://github.com/Leon-Barriault/kids-galaxy-projector/releases/latest/download/KidsGalaxyServer-Setup.exe.sha256) s’y trouve aussi.
- Le fichier n’est pas signé. Quand Windows dit qu’il a protégé votre ordinateur, choisissez **Informations complémentaires**, puis **Exécuter quand même**.
- [Une salle Windows sans Ubuntu](docs/user/fr/windows.md) donne toutes les étapes à la personne qui prépare la salle.
- Pour essayer la suite, prenez la [construction la plus récente de `main`](https://github.com/Leon-Barriault/kids-galaxy-projector/releases/download/windows-installer/KidsGalaxyServer-Setup.exe). GitHub l’essaie sur Windows, mais aucune salle ne l’a essayée.

## Par où commencer

**Parents, personnel enseignant et personnel de la garderie, commencez ici.** Ces pages utilisent des étapes courtes et des mots simples. Les notes des programmeurs restent dans ce fichier et dans [DEVELOPMENT.md](DEVELOPMENT.md).

- [Installer la salle](docs/user/fr/install.md)
- [Mise en production](docs/user/fr/production-setup.md)
- [Une salle Windows sans Ubuntu](docs/user/fr/windows.md)
- [La tablette enfant](docs/user/fr/kid-tablet.md)
- [Chaque jour](docs/user/fr/daily.md)
- [Quand quelque chose ne va pas](docs/user/fr/troubleshooting.md)
- [Fiche du jour](docs/user/fr/quick-start.md) ([PDF](docs/user/fr/quick-start.pdf))

[CHANGELOG.md](CHANGELOG.md) dit, en anglais, ce qui est nouveau dans chaque version.

**Âge visé** : 4 à 10 ans  
**Matériel** : tablette Android (kiosque / application unique) ou téléphone Android (Android 8+, application normale) + GPU d’ordinateur portable ou de bureau moderne + projecteur HDMI/DisplayPort  
**Réseau** : local seulement  
**Authentification** : certificats (mTLS) — aucun mot de passe, aucun compte, aucun jeton pendant l’utilisation

Le côté serveur est indépendant de la plateforme. Le rendu du projecteur vise un GPU d’ordinateur portable ou de bureau moderne, afin d’utiliser une géométrie plus dense, un rendu natif haute résolution, des ombres en temps réel, des objets saisonniers plus riches et des détails de planète plus complexes. Le côté serveur vit dans `houston/`. Ce nom de dossier ne décrit pas la machine de déploiement.

**Dépôt** : https://github.com/Leon-Barriault/kids-galaxy-projector

---

## Langues

L’application tablette (dessin et gestion), la page du projecteur et les messages du serveur existent en **anglais** et en **français canadien**.

- Au premier lancement, la tablette suit la langue de l’appareil. Un appareil en `fr` ou `fr-CA` s’ouvre en français.
- Le bouton **EN / FR** enregistre le choix et le conserve.
- Les appels API envoient ce choix dans `Accept-Language`, donc les messages d’erreur du serveur suivent la tablette.
- La langue affichée sur le projecteur partagé se règle dans l’application de gestion, afin qu’une salle garde un seul ciel.

Les chaînes françaises utilisent une espace insécable avant `:` `?` `!`. `make i18n` (inclus dans `make verify`) échoue si une clé manque, est en trop, ou si cette typographie est incorrecte.

---

## Obtenir le code (pour les programmeurs)

### Option A — Cloner avec Git (recommandé)

```bash
git clone https://github.com/Leon-Barriault/kids-galaxy-projector.git
cd kids-galaxy-projector
```

### Option B — Télécharger le ZIP (sans Git)

1. Ouvrir le dépôt : [https://github.com/Leon-Barriault/kids-galaxy-projector](https://github.com/Leon-Barriault/kids-galaxy-projector)
2. Cliquer sur le bouton vert **Code**
3. Choisir **Download ZIP**
4. Décompresser l’archive sur la machine

L’arbre complet du projet est alors disponible (`android/`, `houston/`, `docker-compose.yml`, scripts, docs, etc.).

---

## Points forts (orientés production, AI-DLC)

| Sujet | Approche |
|---------|----------|
| Rendu projecteur haute fidélité | Profil GPU portable/bureau, 1440p natif et rendu interne jusqu’à 4K |
| Développement local sans projecteur | Docker Compose (`docker compose up --build`) |
| Première installation de la salle | `bash scripts/install_room.sh` (Windows natif : `KidsGalaxyServer-Setup.exe`; WSL : `scripts/windows/kids-galaxy-install.ps1`) |
| Les tablettes retrouvent la salle après un changement d’adresse | Le nom mDNS `kids-galaxy.local` |
| Une nouvelle tablette sans câble | Trois codes QR : le Wi-Fi, l’application et une carte d’identité à elle |
| Fonctionnement hors ligne | Three.js est fourni dans le dépôt — le projecteur n’a pas besoin d’Internet |
| Mises à jour en direct | Server-Sent Events poussent chaque planète tout de suite (repli par interrogation) |
| Authentification par certificat | TLS mutuel, câblé côté serveur **et** tablette |
| Outils de gestion sans tablette | Une page sur l’ordinateur de la salle, `http://127.0.0.1:8000/manager`, protégée par un NIP |
| Android comme seule application tablette | Mode Lock Task + Device Owner / COSU |
| Architecture | Architecture propre des deux côtés ; frontières vérifiées en CI |
| Contrôle visuel du projecteur | Des tests Chromium/WebGL réels exercent la géométrie, les thèmes, SSE et la scène |
| Contrôles de la salle | La tablette et la page de gestion choisissent le ciel, calment le mur, cachent ses mots et montrent la santé de la salle |
| Fêtes | Douze ciels pour les jours spéciaux, un calendrier pour chaque province, et **Aujourd’hui seulement** pour un anniversaire |
| AI-DLC | Branche courte depuis `main`, pull request vers `main`, fusion après une CI verte et l’approbation de Léon |

Voir **[ARCHITECTURE.md](ARCHITECTURE.md)** pour le découpage et la stratégie de tests,
**[DEVELOPMENT.md](DEVELOPMENT.md)** pour les essais locaux, les certificats, le kiosque
et la définition de terminé, **[AI-DLC.md](AI-DLC.md)** pour le cycle de livraison,
et **[BRANCHING.md](BRANCHING.md)** pour le cycle de branches et de publications.

---

## Structure du projet

```
kids-galaxy-projector/
├── android/                     # Applications Android natives (Kotlin + Compose, kiosque)
│   ├── gradlew                  # Wrapper Gradle (constructions reproductibles)
│   ├── gradle/libs.versions.toml  # Versions Android partagées
│   ├── connection/              # Découverte, mTLS, HTTP et sélecteur de galaxie
│   ├── look/                    # Couleurs, lettres, ciel et boutons partagés
│   ├── manager/                 # Application de gestion + tests JVM
│   └── app/src/
│       ├── main/kotlin/com/kidsgalaxy/
│       │   ├── domain/          # Règles + entités (aucun import Android)
│       │   ├── data/            # Retrofit, mTLS, rendu Bitmap
│       │   ├── presentation/    # ViewModel + état d’interface
│       │   ├── ui/              # Écrans Compose
│       │   └── di/              # Racine de composition
│       └── test/                # Tests unitaires JVM (sans émulateur)
├── houston/                     # Serveur indépendant de la plateforme + galaxie Three.js
│   ├── main.py                  # Point d’entrée ASGI (app = create_app())
│   ├── app/
│   │   ├── domain/              # Règles + entités (aucun import FastAPI)
│   │   ├── application/         # Cas d’utilisation
│   │   ├── ports.py             # Abstractions dont dépendent les cas d’utilisation
│   │   ├── infrastructure/      # Fichiers, Pillow, pub/sub, limite de débit
│   │   ├── api/                 # Routage + traduction des erreurs
│   │   └── factory.py           # Racine de composition
│   ├── tests/                   # unit/{domain,application,infrastructure} + integration
│   ├── certs/                   # Génération des certificats mTLS (avec SAN)
│   ├── static/                  # Page galaxie + Three.js fourni (hors ligne)
│   └── uploads/
├── scripts/                     # Aides projecteur/navigateur et réseau
├── docker-compose.yml           # Pile locale complète
├── Makefile                     # make verify lance tout ce que lance la CI
├── .github/workflows/ci.yml     # CI : lint, architecture, tests, Android, Docker
├── ARCHITECTURE.md              # Découpage + stratégie de tests
├── AI-DLC.md                    # Inception, Construction, Operations
├── BRANCHING.md                 # Flux direct sur main
├── CHANGELOG.md                 # Notes des versions étiquetées
├── UNRELEASED.md                # Journal en préparation (style keep-a-changelog)
└── DEVELOPMENT.md               # Conseils locaux et définition de terminé
```

---

## 1. Développement local

```bash
docker compose up --build
# → http://localhost:8000
```

La pile d’essai publie le port 8000 seulement sur cet ordinateur
(`127.0.0.1:8000`). L’émulateur Android joint cette adresse locale par
`10.0.2.2:8000`.

Si l’émulateur ne joint pas le serveur (`ERR_ADDRESS_UNREACHABLE`, ou le
gestionnaire dit qu’il est impossible de joindre le système) :

1. Pointez l’app de debug vers `10.0.2.2:8000`.
2. Redémarrez l’émulateur à froid (Device Manager → Cold Boot Now).
3. Ou lancez `adb reverse tcp:8000 tcp:8000` et utilisez `127.0.0.1:8000`.

Une vraie tablette sur le Wi-Fi ne peut pas utiliser l’adresse locale.
Publiez la pile d’essai sur le réseau :

```bash
# Linux, macOS ou Git Bash
HOUSTON_BIND=0.0.0.0 docker compose up --build
```

```powershell
# Windows PowerShell
$env:HOUSTON_BIND="0.0.0.0"
docker compose up --build
```

Ensuite, `docker compose ps` doit afficher `0.0.0.0:8000->8000/tcp`. Autorisez
Docker dans le pare-feu sur le réseau privé, puis entrez l’adresse de ce PC
sur la tablette, par exemple `192.168.0.18:8000`. Une salle en production
utilise encore la passerelle sécurisée sur le port `8443`.

Un ordinateur de salle peut télécharger l’image publiée au lieu de la construire :

```bash
docker pull ghcr.io/leon-barriault/kids-galaxy-projector:latest
```

Lancer les tests :

```bash
make install-dev
make test-unit          # domaine / application / infrastructure (rapide)
make test-integration   # de bout en bout via l’API HTTP
make test-android       # tests JVM Kotlin (sans émulateur)
make verify             # tout ce que lance la CI : lint + architecture + tous les tests
```

---

## 2. Déploiement sur ordinateur portable ou de bureau

La machine d’exécution doit être un portable ou un bureau moderne avec WebGL accéléré. Un GPU discret est bienvenu, sans être obligatoire pour des résolutions modestes. Le rendu peut utiliser le 1440p natif et monter jusqu’à un tampon interne 3840×2160, avec un ratio de pixels jusqu’à 2.

### Réseau

Relier la machine serveur/projecteur et les tablettes Android au même réseau local privé. L’application reste locale et n’a pas besoin d’Internet. Un point d’accès dédié reste possible ; la topologie n’est pas liée à une plateforme serveur particulière.

### Côté serveur

Première installation de la salle :

```bash
bash scripts/install_room.sh --dry-run
bash scripts/install_room.sh --pull
```

Sur Windows, depuis le dossier du projet :

```powershell
powershell -ExecutionPolicy Bypass -File scripts/windows/kids-galaxy-install.ps1 -DryRun
powershell -ExecutionPolicy Bypass -File scripts/windows/kids-galaxy-install.ps1 -Pull
```

L’installateur vérifie Docker, le disque et les ports, réutilise les certificats existants et démarre la pile sécurisée. Les tablettes cherchent `kids-galaxy.local`. Si ce nom ne correspond pas au certificat de la salle, la tablette refuse la connexion et un adulte peut encore taper l’adresse.

```bash
cd houston
python3 -m venv venv && source venv/bin/activate
pip install -r requirements.txt
# Banc / développement, HTTP en clair, sans contrôle de rôle :
INSECURE_DEV=1 uvicorn main:app --host 127.0.0.1 --port 8000
```

### Installateur Windows natif

Un PC de salle Windows peut faire tourner Kids Galaxy Houston sans Docker Desktop ni WSL2. [Téléchargez `KidsGalaxyServer-Setup.exe`](#téléchargement), ou construisez-le, puis lancez-le en administrateur. [Une salle Windows sans Ubuntu](docs/user/fr/windows.md) donne toutes les étapes à la personne qui prépare la salle.

L’installateur place les fichiers du programme dans `C:\Program Files\Kids Galaxy\Houston\`. Les envois, l’état, les certificats et les journaux restent dans `%ProgramData%\KidsGalaxy\`. Un service Windows démarre Houston après un redémarrage. FastAPI écoute sur `127.0.0.1:8000`. Les tablettes passent par la porte mTLS au port 8443. La règle de pare-feu ouvre cette porte, et la découverte au port 5353, seulement pour le profil Privé. La désinstallation arrête les services et retire ces règles. Les données de la salle restent.

Après l’installation, ouvrez `http://127.0.0.1:8000/setup` sur ce même ordinateur. L’assistant bilingue demande le nom, le fuseau horaire et la province de la salle, vérifie le réseau, puis aide à joindre la tablette de gestion et les tablettes enfants. La page répond seulement sur l’ordinateur lui-même. Les raccourcis du menu Démarrer et la barre ouvrent l’assistant, le mur du projecteur et la page de gestion. Les mêmes commandes démarrent et arrêtent Houston, et la barre dit quand il est prêt ou arrêté. Le mur s’ouvre sur le projecteur quand Windows y étend le bureau. Une installation plus tard remplace tous les fichiers du programme et garde les données de la salle et les cartes mTLS dans `%ProgramData%\KidsGalaxy\`. Houston apporte sa propre configuration OpenSSL, donc un PC propre n’a pas besoin de Git ni d’une autre installation OpenSSL. L’installation verrouille les cartes de la salle par SID, donc un Windows français n’a pas besoin des noms de groupes anglais. Si une installation précédente a laissé le dossier des certificats verrouillé, la suivante l’ouvre de nouveau. La barre démarre sans fenêtre de console, y compris sur Windows 11 où Windows Terminal est l’hôte par défaut. Si l’installation échoue, elle s’arrête et dit pourquoi, par exemple quel programme utilise déjà le port 8000. Les détails sont dans `%ProgramData%\KidsGalaxy\logs\install.log`. Relancez le même fichier d’installation après un échec partiel. Les messages français des raccourcis gardent leurs accents.

Pour construire l’installateur sur Windows :

```powershell
powershell -ExecutionPolicy Bypass -File scripts/windows/kids-galaxy-houston-package.ps1 -WhatIf
powershell -ExecutionPolicy Bypass -File scripts/windows/kids-galaxy-houston-package.ps1
```

Le script de paquet vérifie les empreintes SHA-256 de Python embarqué et de WinSW, puis compile le fichier Inno Setup. Il écrit `KidsGalaxyServer-Setup.exe.sha256` à côté du fichier d’installation. Une version étiquetée a les deux fichiers sur sa page. La construction n’est pas signée, sauf si `KIDS_GALAXY_SIGN_PFX` pointe vers un certificat de signature. SmartScreen de Windows peut avertir pour un fichier non signé. Choisissez Informations complémentaires, puis Exécuter quand même, seulement quand l’empreinte correspond. Voir l’[ADR 0008](docs/decisions/0008-windows-native-server.md).

### Banc Windows natif

Les programmeurs peuvent encore lancer Houston depuis un environnement virtuel. Ce banc sert au travail sur le code. Il ne remplace pas l’installateur ni la passerelle mTLS.

```powershell
cd houston
python -m venv venv
.\venv\Scripts\Activate.ps1
pip install -r requirements.txt
$env:INSECURE_DEV="1"
uvicorn main:app --host 127.0.0.1 --port 8000
```

OpenSSL doit être dans `PATH`. Git pour Windows le fournit. L’assistant demande aussi quel Wi-Fi les tablettes utilisent. Les vérifications de certificats restent actives avec les deux réponses.

Les déploiements de terrain utilisent la passerelle nginx mTLS locale de
[docker-compose.secure.yml](docker-compose.secure.yml). La passerelle vérifie le
certificat client, déduit `kid` ou `manager` de l’OU du certificat, et transmet
ce rôle à FastAPI en boucle locale. Lancer uvicorn lui-même en TLS sur une
interface publique n’applique pas ces contrôles de rôle. Voir
[DEVELOPMENT.md](DEVELOPMENT.md).

### Navigateur du projecteur

Ouvrir l’URL du projecteur en plein écran dans Chromium/Chrome sur le portable. Le rendu utilise le profil `laptop-high`, avec une géométrie de planète dense, des ombres douces en temps réel, des champs d’étoiles plus fournis et des objets de scène thématiques plus riches.

L’aide existante `scripts/start_kiosk.sh` peut encore servir sur les déploiements Linux compatibles.

---

## 3. Authentification par certificat (mTLS)

Chaque tablette a sa propre carte d’identité, un certificat signé par sa salle. La tablette et
la salle se vérifient l’une l’autre. Aucun mot de passe ni nom d’utilisateur ne circule pendant
que les enfants dessinent.

- **Par code QR.** La tablette crée sa propre clé, et la salle signe une carte pour elle. Le code
  sert une seule fois. Une même application convient à toutes les tablettes, donc une nouvelle
  tablette ne demande aucune construction. Voir l’[ADR 0005](docs/decisions/0005-qr-tablet-enrollment.md).
- **Par câble**, pour une tablette enfant en mode verrouillé. `scripts/production_certs.sh` crée la
  carte de cette tablette, et `scripts/provision_kid_tablet.sh` la place dans l’application.

Le laboratoire et la CI partagent une carte par rôle :

```bash
# L’adresse IP du serveur doit être inscrite dans le certificat : Android ignore
# le nom commun et exige un subjectAltName.
(cd houston/certs && SERVER_IP=<ADRESSE_IP_LOCALE> ./generate_certs.sh)
cp houston/certs/client.p12 houston/certs/ca.crt \
   android/app/src/main/assets/
cd android
export KIDS_GALAXY_CERT_PASSWORD=<mot-de-passe-d-installation>
./gradlew assembleRelease -PkidsGalaxyServerHost=<ADRESSE_IP_LOCALE>
```

Les constructions de publication ont aussi besoin de `android/keystore.properties`. Elles
s’arrêtent quand l’adresse, le mot de passe ou la clé de signature manque.

Les détails complets sont dans [DEVELOPMENT.md](DEVELOPMENT.md).

---

## 4. Application Android (cœur / kiosque)

1. Ouvrir `android/` dans Android Studio.
2. Construire et installer.
3. Pour le mode application unique (propriétaire de l’appareil) :

```bash
adb shell dpm set-device-owner com.kidsgalaxy/.DeviceAdminReceiver
```

L’application est conçue pour être la seule expérience au premier plan sur la tablette (catégorie HOME + lockTaskMode).

---

## 5. Sécurité

- L’autorisation est active par défaut. Le banc d’essai la désactive avec `INSECURE_DEV=1`
- Les lectures d’une autre origine sont refusées, sauf si `ALLOWED_ORIGINS` est défini explicitement
- La taille d’envoi est rejetée **avant** la mise en mémoire du corps (Content-Length + lecture bornée)
- Validation des octets magiques, puis réencodage avec Pillow (retire les métadonnées glissées)
- Noms de fichiers assainis et stockage par UUID ; le nom affiché reste dans les métadonnées
- Protection contre la traversée de chemin (nom de base + contrôle d’appartenance)
- Les fichiers `/uploads` demandent le rôle projecteur ou gestionnaire
- Les journaux gardent l’identifiant de la planète, pas le nom tapé par l’enfant
- Limite de débit par client, avec une mémoire bornée
- mTLS — authentification de tablette par certificat, réalisée des deux côtés, avec
  des SAN IP/DNS pour qu’Android accepte vraiment la chaîne
- Les constructions de publication refusent le HTTP en clair. Le débogage l’autorise pour le banc et le réseau local
- Les constructions Gradle de publication échouent si l’hôte, le mot de passe du certificat
  ou le keystore de signature manque
- La journalisation des requêtes est désactivée dans les constructions de publication
- Réseau local seulement, par conception

L’impression et l’export STL sont exposés par l’application de gestion et par la
page de gestion de l’ordinateur de la salle, après son NIP
([ADR 0006](docs/decisions/0006-manager-page.md)). Dans un
déploiement sécurisé, ces routes d’export demandent le rôle gestionnaire. La
séparation des applications ne remplace pas ce contrôle. La suppression et le
vidage de la galerie restent protégés par le rôle gestionnaire quand
l’autorisation est activée.

---

## 6. Profil visuel du projecteur

Le mur est dessiné pour la carte graphique d’un portable ou d’un ordinateur de bureau (`laptop-high`) :

- jusqu’à 3840×2160 pixels à l’interne, avec un ratio de pixels jusqu’à 2
- moins de pixels, étape par étape, sur un ordinateur qui ne suit pas. Les mots restent nets
- un corps léger pour chaque planète dans la vue large, et le corps complet avec la peinture en
  relief quand la caméra s’approche
- le soleil éclaire chaque planète, avec des ombres douces en temps réel
- un ciel peint et un soleil vivant, et pour chaque fête ses couleurs, sa météo et ses visiteurs

Le dessin de l’enfant reste toujours reconnaissable. Le mur doit ressembler à une galaxie de
jouets faits avec soin, dans une vraie lumière, plutôt qu’à un modèle exact de l’espace.

---

## 7. CI / portes qualité

Chaque poussée et chaque pull request vers `main` lance les portes applicables :

- **Lint** – Python (ruff), Dockerfile (hadolint), shell (shellcheck), Kotlin (ktlint, tout l’arbre)
- **Architecture** – les couches domaine restent sans framework, les dépendances
  pointent vers l’intérieur, et `static/` ne référence pas l’Internet public
- **Tests unitaires** – domaine, application (avec des doubles), infrastructure
- **Tests d’intégration** – de bout en bout via l’API HTTP
- **WebGL du projecteur** – un vrai Chromium jette un coup d’œil : le mur démarre, des planètes
  arrivent et partent, et les pages d’installation et de gestion marchent. Les longues vérifications
  de chaque forme, thème, visite et image se jouent la nuit et avant une version
  ([ADR 0007](docs/decisions/0007-long-wall-checks-at-night.md))
- **Certificats** – la chaîne générée doit être valide et porter un SAN IP
- **Android** – les applications compilent, leurs tests unitaires JVM s’exécutent, Android lint s’exécute,
  et les APK de publication s’assemblent avec R8 grâce à une signature CI éphémère
- **Audit des dépendances** – les paquets Python épinglés sont vérifiés avec pip-audit
- **Docker** – l’image se construit, le contrôle de santé passe, Three.js fourni est servi
- **Installateur Windows** – `KidsGalaxyServer-Setup.exe` se construit sur `windows-latest`, répond à `/health`, garde `/setup` en boucle locale, survit à une mise à jour et relance le service Houston
- **Image publiée** : les poussées vers `main` publient `ghcr.io/leon-barriault/kids-galaxy-projector`, y compris `latest`. Les pull requests ne publient pas.
- **Numéros de version** – les applications, le serveur et l’installateur Windows portent le numéro de la plus récente version
- **Téléchargement de l’installateur Windows** : une étiquette `vX.Y.Z` publie `KidsGalaxyServer-Setup.exe` et son empreinte SHA-256 sur la page de la version, où mène le [téléchargement](#téléchargement). Une fusion dans `main` publie son installateur essayé dans la préversion `windows-installer`. Les demandes de fusion ne publient rien.

Une pipeline rouge bloque la fusion.

---

## 8. Branches et publications

Le projet suit l’AI-DLC et un flux direct sur `main` :

```text
branche courte depuis main
        │
        ▼
pull request vers main
        │
        ▼
      main
        │
        ▼
     vX.Y.Z
```

- Le travail part d’une branche courte créée depuis `main` et revient par une pull request vers `main`.
- Léon approuve la fusion après une CI verte et la relecture.
- `main` est le code de production prêt pour le terrain, étiqueté pour les publications.
- Une correction urgente suit le même chemin de branche courte vers `main`.
- Les branches courtes sont supprimées après fusion.

Voir [AI-DLC.md](AI-DLC.md) pour le cycle de livraison. [BRANCHING.md](BRANCHING.md) donne le flux complet et les étapes d’une nouvelle version.

---

## Communauté

- [Contribuer](CONTRIBUTING.md) : installation locale, branches, tests et pull requests (en anglais)
- [Code de conduite](CODE_OF_CONDUCT.md) (en anglais)
- [Politique de sécurité](SECURITY.md) : signaler une vulnérabilité en privé (en anglais)

---

## Licence

Projecteur Kids Galaxy utilise une **double licence à source disponible**.

| Usage | Licence |
|-----|---------|
| Usage personnel ou hobby | Permis par la [licence source non commerciale](LICENSE) |
| Éducation et recherche non commerciale | Permis par la [licence source non commerciale](LICENSE) |
| Évaluation d’affaires / preuve de concept | Permis si ce n’est pas un usage de production ni un service payant |
| Usage de production dans une entreprise | **Licence commerciale requise** |
| Produit, installation, événement ou service payant | **Licence commerciale requise** |
| Service commercial hébergé | **Licence commerciale requise** |
| Intégration OEM, redistribution, revente ou changement de marque | **Licence commerciale requise** |

La licence publique est à source disponible plutôt qu’un code ouvert approuvé par l’OSI, parce qu’elle
restreint l’usage commercial. Voir [LICENSE](LICENSE) pour les conditions de la licence publique et
[COMMERCIAL-LICENSE.md](COMMERCIAL-LICENSE.md) pour la licence commerciale.

Les versions déjà distribuées sous la licence MIT restent soumises aux conditions MIT
de ces copies. La nouvelle licence ne révoque pas rétroactivement
ces permissions déjà accordées.

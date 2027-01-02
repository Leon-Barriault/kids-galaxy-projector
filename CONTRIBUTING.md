# Contributing to Kids Galaxy Projector

Kids Galaxy Projector is a family project by Léon Barriault. Children draw a
planet on an Android tablet, and the planet appears on a projected 3D galaxy
served from a computer on the same local network.

Parents, teachers, and daycare staff should start with the plain-language
guides in [README.md](README.md) and [docs/user/en/](docs/user/en/install.md).
This file is for people who change the code or the docs.

Please follow the [Code of Conduct](CODE_OF_CONDUCT.md). Report a security
problem with [SECURITY.md](SECURITY.md), in private.

## Before you write product code

This repository uses [AI-DLC](AI-DLC.md). AI proposes. Léon decides.

A feature starts with Inception: intent, specialist review, stories, units,
and a Bolt plan. Product code for a feature waits until Léon records Gate 1.
A small fix or a documentation change can take the short path: a focused
branch, a pull request to `main`, and green CI.

Ask open questions before implementation. Keep the change to one Bolt or one
grouped documentation update.

## Set up and run locally

You can develop without a projector. Docker Compose is enough for the server
and the galaxy page.

```bash
git clone https://github.com/Leon-Barriault/kids-galaxy-projector.git
cd kids-galaxy-projector
docker compose up --build
```

Then open http://127.0.0.1:8000. The bench stack publishes port 8000 on this
computer only. The Android emulator reaches that loopback at `10.0.2.2:8000`.

A real tablet on Wi-Fi needs the bench published on the LAN:

```bash
HOUSTON_BIND=0.0.0.0 docker compose up --build
```

For a Python bench without Docker:

```bash
cd houston
python3 -m venv venv && source venv/bin/activate
pip install -r requirements.txt
INSECURE_DEV=1 uvicorn main:app --host 127.0.0.1 --port 8000
```

Open `android/` in Android Studio, not the repository root. Use the Gradle
wrapper (`./gradlew`). Details for Studio, the SDK, and kiosk mode are in
[android/ANDROID_STUDIO.md](android/ANDROID_STUDIO.md).

Install the test and lint tools from the repository root:

```bash
make install-dev
```

[DEVELOPMENT.md](DEVELOPMENT.md) has the full local workflow, certificates,
and the Definition of Done. Field rooms use the mTLS gateway on port 8443.
Bench work with `INSECURE_DEV=1` is for development on a trusted machine.

## Branch and commit conventions

`main` is the integration branch and the field-ready branch.

1. Start a short branch from the current `main`.
2. Keep the change focused.
3. Open a pull request into `main`.
4. Wait for green CI.
5. Léon approves the merge, or delegates that approval in writing.

Examples of branch names:

```text
bolt/planet-labels
feature/planet-labels
fix/stl-export-timeout
docs/community-health
```

Cloud Agents may keep `cursor/*` names. The pull request still goes to `main`.

Use small conventional commits, for example:

```text
feat(manager): compare the number on the manager tablet
fix(wall): ask again for a picture that did not load
docs: add community health files
chore(release): version 1.7.0
```

There is no `develop` branch and no separate hotfix branch. An urgent fix uses
the same short branch to `main`. Delete the short-lived branch after merge.
[BRANCHING.md](BRANCHING.md) has the complete flow.

## Tests and lint to run

From the repository root, `make verify` runs the gates CI runs for a normal
change: lint, architecture, English and French catalog parity, version
numbers, Python tests, and Android JVM tests.

Useful targets:

```bash
make lint             # ruff, hadolint, shellcheck, ktlint
make arch             # clean-architecture and offline-asset boundaries
make i18n             # English and Canadian French catalog parity
make version          # apps, server, and Windows setup share one version
make test-unit        # domain, application, infrastructure
make test-integration # HTTP API, end to end
make test-android     # Kotlin JVM tests, no emulator
make verify           # lint + arch + i18n + version + tests
```

`ktlint` must be exactly 1.5.0. A different version reports false diffs.

When you change the projector wall or its pages, run the full browser suite
before you open the pull request, and say so in the pull request:

```bash
make check-projector
```

That takes about ten minutes. Pull request CI takes a quick look at the wall.
The long checks play at night and before a release
([ADR 0007](docs/decisions/0007-long-wall-checks-at-night.md)).

A red pipeline blocks the merge.

## Pull request flow

Open the pull request into `main`. Fill in
[the pull request template](.github/PULL_REQUEST_TEMPLATE.md): what changed,
why, and how you checked it.

Keep English and Canadian French user-facing text in the same pull request.
That includes tablet strings, projector words, manager words, and the parent
guides.

Do not commit certificates, PKCS#12 files, keystore passwords, the app signing
key, or a child's drawing from a real room.

CI on the pull request covers lint, architecture, tests, Android, certificates,
Docker, and a short projector check. After review and green CI, Léon decides
the merge.

## Clean code expectations

The server side lives in `houston/`. Call it the server side, the server-side
application, or the server. The folder name is a path, not a hardware claim.

Dependencies point inwards:

- domain: rules and entities, with no framework imports
- application: use cases through ports
- infrastructure and data: adapters
- API and UI: transport and presentation

`make arch` fails if a domain layer reaches outward, or if an active projector
file points at the public internet. Three.js stays vendored in
`houston/static/vendor/`. Read [ARCHITECTURE.md](ARCHITECTURE.md) before you
add a layer.

On the projector, `galaxy.js` is the composition root. Planet-render stages
are declared in `PLANET_RENDER_STAGES`. Prefer a small, explicit change over
replacing a whole module. Keep asset references in `index.html` quoted and
absolute (`"/static/..."`).

TDD is the default. Name the tests with the change. Keep kid-authored shape
and colour recognizable on the rendered planet.

Touch targets on the tablets stay at least 48dp. Colour swatches keep
localized TalkBack names. Destructive manager actions keep a confirmation
dialog.

## License

Contributions are accepted under the same terms as the rest of the repository.
See [LICENSE](LICENSE) for the public license and
[COMMERCIAL-LICENSE.md](COMMERCIAL-LICENSE.md) for commercial use.

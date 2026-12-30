# Branching and Release Workflow

This repository uses a trunk-based flow on `main`. Day-to-day work, review,
and release tags all meet on `main`. The lifecycle around that flow is
[AI-DLC.md](AI-DLC.md).

## Branch roles

### `main`

`main` is the integration branch and the field-ready branch.

- Start every short-lived branch from the current `main`.
- Open every pull request into `main`.
- Merge to `main` only after green CI, review, and Léon's approval, or an
  explicit written delegation of that approval.
- Tag released versions on `main`, for example `v1.4.0`.
- Keep `main` protected and require successful CI before merge.

A merge to `main` should be safe to deploy. Physical room checks still happen
before a room is updated to a tag. See [docs/release-readiness.md](docs/release-readiness.md).

### Short-lived working branches

Use a short branch from `main` for a feature, fix, documentation change,
experiment, or Bolt.

Examples:

```text
bolt/planet-labels
feature/planet-labels
fix/stl-export-timeout
docs/ai-dlc
cursor/docs-ai-dlc-4058
```

Cloud Agents may keep the existing `cursor/*` names. The branch name does not
change the target: the pull request still goes to `main`.

Rules:

1. Branch from the current `main`.
2. Keep the change focused on one Bolt or one grouped dependency update.
3. Run the relevant local validation.
4. Open a pull request into `main`.
5. Require green CI before merge.
6. Delete the branch after merge.

Experiments do not become product work merely because they compile. An
experiment should be selected, cleaned up, tested, and merged to `main`.
Abandoned alternatives should be deleted.

### Urgent fixes

An urgent defect in the currently released version uses the same path as any
other fix: a short branch from `main`, a pull request to `main`, green CI,
review, and Léon's merge approval. There is no separate hotfix branch and no
back-merge.

### Releases

When Léon decides a version is ready:

1. Confirm the physical checklist in [docs/release-readiness.md](docs/release-readiness.md).
   Léon can decide to tag before it is walked, as he did for 1.3.0 and 1.4.0. Then the notes
   of the version say so, and no room is updated to the tag until it is done.
2. In GitHub Actions, open *Long wall checks* and press **Run workflow** for `main`.
   Wait until it is green.
3. Open a pull request with the new number:
   - Move the matching notes from [UNRELEASED.md](UNRELEASED.md) into
     [CHANGELOG.md](CHANGELOG.md). Say what changed since the last version, not each step on
     the way.
   - Give the number to the two apps, the server and the Windows setup. `make version` names
     every place that still has another one.
   - Read the guides and the README once more, in both languages.
4. After the merge, tag that commit of `main` as `vX.Y.Z`.
5. Write the page of the version on GitHub: what is new, in both languages, and what nobody
   has tried yet.
6. Let `publish-image.yml` publish the GHCR image for that tag, and
   `publish-windows-installer.yml` attach `KidsGalaxyServer-Setup.exe`,
   `KidsGalaxyServer-Setup.exe.sha256` and both tablet apps to that page. Compare the checksum. The download link
   of the README now gives this version.

Between two versions, every merge to `main` publishes the server image as `latest`, and
the installer that passed its test in the pre-release `windows-installer`. The README has a
second link to it, for people who want to try what comes next.

There is no `release/x.y.z` branch.

### The key of the apps

One key signs the kid app and the manager app of every version. Léon keeps it, with a copy
on a USB stick. GitHub has it as the secret `APP_SIGNING_KEY`, on one line: the password, a
colon, and the key file in base64. `android/app-key.sha256` holds the fingerprint of its
certificate, which is public. A build with another key stops. A lost key means that every
tablet must remove its app before it can get a new one.

## Normal lifecycle

```text
short branch from main
        │
        ▼
pull request to main
        │
        ▼
      main
        │
        ▼
     vX.Y.Z
```

`main` holds CI-green work that Léon has approved. A room is updated to a
tag only after the physical validation checklist.

## Pull-request targets

| Work | Branch from | Pull request into |
|---|---|---|
| Feature | `main` | `main` |
| Bug fix | `main` | `main` |
| Documentation | `main` | `main` |
| Experiment | `main` | `main` |
| Grouped Dependabot update | Dependabot branch | `main` |
| Urgent production fix | `main` | `main` |

## Dependabot

Dependabot opens one grouped pull request per ecosystem on each weekly run:
GitHub Actions, pip in `/houston`, Gradle in `/android`, and Docker in
`/houston`. Review those pull requests on their own schedule. Do not block
a Bolt on an unrelated dependency update.

## Quality gates

A branch name does not make code safe. The same automated and manual quality
gates still apply.

At minimum:

- lint and architecture checks must pass;
- server-side unit and integration tests must pass;
- Android builds and JVM tests must pass;
- projector/WebGL checks must pass when projector behavior changes, the long ones
  on your computer before the pull request (`make check-projector`);
- certificate/security checks must pass when transport or deployment changes;
- English and French catalogs and user guides must stay in parity;
- a room update to a tag still needs the physical-device and deployment
  validation in [docs/release-readiness.md](docs/release-readiness.md).

A red pipeline blocks the merge.

## Server-side terminology

The backend is platform-neutral and is referred to in documentation as the
**server side**, **server-side application**, or **server**. It is not a
Raspberry Pi-specific server.

The repository path `houston/` is the server-side directory used by scripts,
CI, Docker configuration, and tooling. Treat it as a path name only; it does
not define the deployment platform or architecture.

# AI-DLC for Kids Galaxy Projector

This repository uses an AI-Driven Development Life Cycle (AI-DLC). AI drafts
plans, stories, code, and tests. Léon decides. Every change is written down in
the repository, reviewed, and merged to `main` only after the usual quality
gates pass.

Read this file with [BRANCHING.md](BRANCHING.md), [DEVELOPMENT.md](DEVELOPMENT.md),
and [AGENTS.md](AGENTS.md). The decision to adopt this lifecycle is recorded in
[docs/decisions/0004-adopt-ai-dlc.md](docs/decisions/0004-adopt-ai-dlc.md).

## Principles

1. AI proposes. Léon decides.
2. Questions come before code. Intent, stories, acceptance criteria, and
   security constraints are agreed before a Cloud Agent writes code.
3. Intent, stories, units, Bolt plans, decisions, and gate results live in
   the repository next to the code.
4. Quality gates stay as they are: lint, architecture boundaries, unit and
   integration tests, Android builds, certificates, projector WebGL, English
   and French parity, pip-audit, and Docker smoke. The long checks of the wall
   play at night and before a release
   ([ADR 0007](docs/decisions/0007-long-wall-checks-at-night.md)).
5. A Bolt lasts hours to a day.
6. Work uses a short branch from `main` and a pull request to `main`.
7. Ceremony matches the change. A feature runs every step. A small fix runs
   a short path.

## The loop

Every activity follows the same loop:

1. **Plan.** Write what will be done, who reviews it, and how it will be
   checked.
2. **Ask.** Put open questions to Léon, or to the specialist reviewers, before
   implementation.
3. **Approve.** Léon approves the plan, or asks for changes.
4. **Build.** Implement only the approved work, with tests and docs.

After build, CI and review check the result against the acceptance criteria.
A failed check is fixed at the cause. The check itself is not weakened.

## Bolts and Units of Work

A **Bolt** is one short work cycle, measured in hours to a day. It replaces a
multi-week sprint. Each Bolt ends with a demo to Léon and a proposal for the
next Bolts.

A **Unit of Work** is a coherent slice of product change that can be built,
tested, and reviewed on its own. Units replace epics. A Bolt may deliver one
unit, or a small set of units whose dependencies are already done.

Units that do not depend on each other may be built in parallel, each on its
own branch and pull request.

## Phases

### Inception

Inception turns Léon's intent into an approved plan. It includes a short
Intent step at the start.

| Step | Who | Output |
|---|---|---|
| Intent capture | Léon states the goal. Dev Team writes it down. | `docs/aidlc/intents/<YYMMDD>-<slug>/intent.md` |
| Parallel specialist review | Product & UX Strategist, Security Reviewer, Architecture & Code Quality Reviewer | Review notes and clarifying questions |
| Stories and units | Dev Team consolidates | `stories.md`, `units.md` |
| Bolt plan | Dev Team with Tech Lead | `bolt-plan.md` |
| Human gate 1 | Léon | Approval recorded in `gates.md` |

Before Construction starts, every acceptance criterion maps to a story, every
story maps to a unit, and every unit maps to a Bolt.

Templates and folder layout are in [docs/aidlc/](docs/aidlc/README.md).
[docs/product/production-setup-story.md](docs/product/production-setup-story.md)
is an example of a story with testable acceptance criteria.

### Construction

Construction delivers one Bolt at a time.

| Step | Who | Output |
|---|---|---|
| Design for the Bolt | Dev Team. Architecture reviewer if layers or projector stages change. | Short design notes. An ADR in `docs/decisions/` when the decision is lasting. |
| Implementation | Cloud Agent on a short branch from `main` | Code, tests, docs, English and French strings together |
| Automated verification | CI, Projector CI, Windows scripts CI | Green checks on the pull request |
| Parallel review | Tech Lead, Security Reviewer, Architecture & Code Quality Reviewer | Review comments. Fixes by the Cloud Agent. |
| Human gate 2 | Léon approves the merge, or delegates that approval in writing | Merge to `main`. Branch deleted. |

Rules inside Construction:

- Name the tests and acceptance checks in the Bolt plan before coding.
- Report results against each acceptance criterion.
- Never block a Bolt on an unrelated dependency bump. Dependabot pull
  requests are reviewed on their own schedule.
- A red pipeline blocks the merge.

### Operations

Operations puts a tagged `main` into a room, watches health, and feeds the
next Inception.

| Step | Who | Output |
|---|---|---|
| Release | Tech Lead tags `vX.Y.Z` on `main` after Léon's release decision | Tag, and changelog moved from `UNRELEASED.md` to `CHANGELOG.md` |
| Room install and update | Room scripts, including `scripts/install_room.sh`, `scripts/update_room.sh`, `scripts/rollback_room.sh`, and `scripts/restore_room.sh` | Updated room, with a known rollback path |
| Health and startup checks | Startup QA Bot, `/health`, room health checks | QA report |
| Physical validation | Léon or room staff, using [docs/release-readiness.md](docs/release-readiness.md) and [DEVELOPMENT.md](DEVELOPMENT.md) | Checklist result before a room is updated to a tag |
| Maintenance | Grouped Dependabot pull requests, pip-audit | Reviewed and merged like any other pull request to `main` |
| Feedback | Startup QA Bot findings, room feedback, Léon's requests | A new `intent.md` in Inception |

The published field image is `ghcr.io/leon-barriault/kids-galaxy-projector:latest`,
which is published from `main`. A room that needs a pinned version can pull a
published `X.Y.Z` image tag, or a `sha-<commit>` tag from a `main` push.
Git release tags stay `vX.Y.Z`. The GHCR semver tag drops the leading `v`.
A pin must name a tag that has already been published.

## Human gates

Léon is the Human-in-the-Loop owner.

| Gate | When | Léon decides |
|---|---|---|
| Gate 1 | End of Inception | Intent, stories, acceptance criteria, and Bolt plan |
| Gate 2 | End of a Construction Bolt | Merge to `main`, or a request for changes |
| Release | Before tagging `vX.Y.Z` | Whether the tagged version may go to a room |

Specialist reviewers advise. They do not replace Léon's approval. Record each
decision in `gates.md` with the date and time in America/Toronto.

## Roles

| Role | Responsibility | Gates |
|---|---|---|
| Léon | Gives intent, answers questions, approves scope and merges, decides releases | Gate 1, Gate 2, release |
| Dev Team | Writes the intent, consolidates specialist review, stories, units, and the Bolt plan. Launches Cloud Agents. Prepares the demo and the next backlog. | Prepares gate material |
| Product & UX Strategist | User value, kid and educator UX, accessibility, English and French wording | Advisory before Gate 1 |
| Security Reviewer | mTLS, roles, local-first rules, secrets, dependency risk | Advisory before Gate 1 and Gate 2 |
| Architecture & Code Quality Reviewer | Clean architecture, projector contracts, tests, duplication | Advisory before Gate 2 |
| Tech Lead | CI health, integration, merge to `main` after approval, release tags | Executes merges |
| Cloud Agents | Implement one Bolt per branch and pull request, with tests and docs | Produce evidence |
| Startup QA Bot | Startup and health checks. Reports regressions as feedback. | Advisory for release |

Assistant bots work for Léon. They do not approve Gate 1, Gate 2, or a
release unless Léon has delegated that decision in writing.

## Profiles

Ceremony scales with the change.

| Profile | Use when | Path |
|---|---|---|
| `feature` | New or changed product behavior | Full Inception, then Construction, then Operations if a room is updated |
| `bugfix` | A defect with a known expected result | Short problem statement, then Construction. Still needs green CI, review, and Gate 2. |
| `docs` | Documentation or process text only | Short intent, Construction, Gate 2. No room update unless the docs change an operating step. |
| `deps` | A grouped Dependabot update | Construction only. Review on its own schedule. Do not attach it to an unrelated Bolt. |

A one-line fix does not need market research. It still needs a green pipeline
and Léon's merge approval.

## Speed and quality rules

1. Every change is a short branch from `main` with a pull request to `main`.
2. Dependabot opens one grouped pull request per ecosystem (GitHub Actions,
   pip, Gradle, Docker) on each weekly run.
3. Specialist validation runs in parallel during Inception, before code.
4. Reviews on a pull request run in parallel.
5. A Bolt is never blocked on an unrelated dependency update.
6. No quality gate is removed to go faster.
7. Any user-facing string or user guide change updates English and French in
   the same pull request. `README.fr.md` follows `README.md`.
8. Security invariants stay in force: local network only, mTLS in secure
   deployments, manager role checks on export and destructive routes, offline
   projector assets, and no secrets in Git or logs.
9. Each Bolt ends with a demo to Léon and the next proposed Bolts.

## Security invariants

The room is local-network only. Tablets reach the server through the mTLS
gateway in secure deployments. Projector assets never depend on public-network
URLs. Secrets and certificate passwords are never printed or committed.
Export, delete, and clear-all routes keep the manager role check. These rules
are part of every Bolt that touches transport, roles, certificates, or the
projector runtime.

## Metrics

Measure these from GitHub. They are simple counts, not a dashboard.

- Lead time per Bolt: from Gate 1 approval to merge on `main`.
- Waiting time at human gates: from "ready for Léon" to his decision.
- CI cycles per merged pull request.
- Number of open dependency pull requests per week.
- Regressions found by Startup QA Bot or in the room after merge.

## Where to go next

- Branch names, pull request rules, and tags: [BRANCHING.md](BRANCHING.md)
- Local tests and Definition of Done: [DEVELOPMENT.md](DEVELOPMENT.md)
- Agent contracts and validation commands: [AGENTS.md](AGENTS.md)
- Intent folders and templates: [docs/aidlc/README.md](docs/aidlc/README.md)

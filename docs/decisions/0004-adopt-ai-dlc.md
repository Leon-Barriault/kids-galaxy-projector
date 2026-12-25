# Adopt AI-DLC with trunk-based flow on main

Status: accepted.
Date: 2026-12-25.
Owner approval: Léon.

## Context

Until this decision, the repository documented a GitFlow-lite lifecycle.
Short-lived work merged to `develop`. A `release/x.y.z` branch stabilized a
version. Only then did the change reach `main`. Urgent fixes used
`hotfix/x.y.z` and a back-merge to `develop`.

That path added waiting between branches. Waves 2 to 5 merged to `develop`
and were later promoted to `main`. Dependabot opened a separate pull request
for each package, which produced a stream of small dependency merges and
duplicate version bumps.

The product still needs the same quality gates, the same security invariants,
and a human owner who decides what ships. The cost was in the branch chain
and in ungrouped dependency updates, not in the tests.

## Decision

1. The project adopts AI-DLC as documented in [AI-DLC.md](../../AI-DLC.md).
   Work moves through Inception, Construction, and Operations. Each activity
   follows plan, ask, approve, build. Léon holds Gate 1, Gate 2, and the
   release decision.
2. Delivery is trunk-based. A short branch starts from `main`. The pull
   request targets `main`. After green CI, review, and Léon's approval, the
   Tech Lead merges to `main` and deletes the branch. Release tags `vX.Y.Z`
   are cut on `main`. An urgent fix is a normal short branch to `main`.
3. Dependabot groups updates by ecosystem. Each weekly run opens one grouped
   pull request for GitHub Actions, one for pip in `/pi-server`, and one for
   Gradle in `/android`.
4. This decision supersedes the branch-model owner decision previously
   recorded in `AGENTS.md` section 2 (GitFlow-lite: short-lived work to
   `develop` to `release/x.y.z` to `main`).
5. Quality gates, clean architecture, projector contracts, English and French
   parity, and the security invariants in `AGENTS.md` stay unchanged.

## Consequences

- `BRANCHING.md` describes the trunk-based flow. `develop`, `release/x.y.z`,
  and `hotfix/x.y.z` are no longer the documented integration path.
- Process docs point to `AI-DLC.md`. Intent folders live under `docs/aidlc/`.
- Field machines pull `ghcr.io/leon-barriault/kids-galaxy-projector:latest`
  from `main`. A room that needs a pin uses a published `X.Y.Z` image tag, or
  a `sha-<commit>` tag from a `main` push. Git release tags stay `vX.Y.Z`.
  The GHCR semver tag drops the leading `v`.
- CI workflows may still list `develop` until that branch is retired. That
  leftover trigger does not restore `develop` as an integration branch.
- A Bolt is never blocked on an unrelated Dependabot pull request.

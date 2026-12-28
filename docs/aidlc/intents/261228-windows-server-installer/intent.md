# Intent: native Windows server and setup wizard

- Date: 2026-12-28
- Profile: feature
- Author: Dev Team, from Léon's request

## Problem

A Windows room PC currently needs WSL2 or Docker Desktop. Volunteers should
install Kids Galaxy Houston, answer a short bilingual wizard, and join the
tablets without a Linux shell.

The server folder is `houston/`. The former path was `pi-server/`. Windows
paths, the service, and the guides say Houston.

## Users

The adult who installs the room on a Windows PC. Manager and kid tablets
join after that. Children still only draw.

## Outcome

Houston runs as a native Windows service. A loopback wizard on `/setup`
walks the adult through language, network, tablets, and a ready screen.
Linux and Docker rooms keep working.

## In scope

- Phase 1: Windows-safe locks, permissions, OpenSSL paths, unit tests, CI.
- Later phases: Inno Setup, WinSW, Private firewall, ProgramData, wizard.
- English and Québec French documentation as each phase lands.
- ADR 0008.

## Out of scope

- Renaming the server folder. That landed separately as `houston/`.
- Weakening mTLS or the manager role check.
- Shipping the installer or the five wizard screens in Phase 1.
- Public-network access.

## Constraints

- Local network only
- mTLS and role checks in secure deployments
- English and French parity for user-facing text
- Existing quality gates stay in force
- `/setup` stays loopback-only

## Open questions

None for Phase 1. Léon approved the architecture on 2026-12-28.

## Specialist notes

### Product and UX

The wizard extends the existing `/setup` page. Five steps, bilingual, with a
typed LAN address when the QR cannot be scanned.

### Security

Private firewall only. Secrets stay owner-only. Home Wi-Fi without mTLS is
an explicit choice. Uninstall removes the firewall rule and the service.

### Architecture and code quality

Cross-platform helpers live in infrastructure. POSIX keeps `flock`,
`umask(0o077)`, and atomic replace. Phase 1 code lives in `houston/`.

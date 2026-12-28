# Bolt plan

Intent: 261228-windows-server-installer
Profile: feature

| Bolt | Units | Size (hours) | Branch | Verification |
|---|---|---|---|---|
| B1 | U1 | 1 | `cursor/windows-server-compat-dc19` | ruff, pytest unit+integration, Windows CI unit job, i18n parity |
| B2 | U2 | 1 | `cursor/windows-native-installer-4702` | Installer dry run on Windows, service start, firewall rule |
| B3 | U3 | 1 | `cursor/setup-wizard-phase2-c78e` | Wizard browser check, EN/FR parity |
| B4 | U4 | 1 | `cursor/windows-phase4-controls-1e0c` | Shortcuts, tray, upgrade, field checklist |

Sizes are building time. They do not include CI, or Léon's checks in the room.

## Bolt B1

### Goal

Make Houston run its unit tests on Windows without weakening POSIX locks
or secret modes.

### Acceptance criteria covered

1. Story 1, all criteria

### Verification commands

```bash
cd houston && ruff check . --config ruff.toml
cd houston && ruff format --check . --config ruff.toml
cd houston && python -m pytest tests/ -q
python3 scripts/check_i18n_parity.py
```

Windows CI runs `pytest tests/unit/` on `windows-latest`.

## Bolt B2

### Goal

Ship the native Windows installer, the WinSW services, the Private firewall
rule, and the Program Files / ProgramData layout.

### Acceptance criteria covered

1. Story 2, all criteria

### Verification commands

```bash
python3 scripts/check_windows_installer.py
```

Windows CI builds `KidsGalaxyServer-Setup.exe` on `windows-latest`, installs
it silently, checks `/health` and the Private firewall rules, then uninstalls.

### Demo for Léon

Run the installer on a Windows PC, open `http://127.0.0.1:8000/setup`, and
show that a tablet still needs the mTLS door.

### Demo for Léon

Show ADR 0008, the stories, a green Linux suite, and the Windows unit job.

## Bolt B3

### Goal

Deliver the bilingual five-step `/setup` wizard. The native installer stays
Bolt B2.

### Acceptance criteria covered

1. Story 3, all criteria

### Verification commands

```bash
cd houston && ruff check . --config ruff.toml
cd houston && ruff format --check . --config ruff.toml
cd houston && python -m pytest tests/unit/ tests/integration/ -q
python3 scripts/check_i18n_parity.py
python3 scripts/check_setup_page.py
```

### Demo for Léon

Open `http://127.0.0.1:8000/setup` on the room computer, walk the five steps
in English and French, and show that a tablet still cannot open the page.

## Bolt B4

### Goal

Give the adult Start Menu and tray controls, keep room data across an
upgrade, and record the field checklist for a real Windows PC.

### Acceptance criteria covered

1. Story 4, all criteria

### Verification commands

```bash
python3 scripts/check_windows_installer.py
python3 scripts/check_i18n_parity.py
```

Windows CI builds `KidsGalaxyServer-Setup.exe`, installs it, upgrades it,
checks the wizard, stops and starts Houston, kills the service process, and
then uninstalls.

### Demo for Léon

On a Windows PC, use the tray to open the wizard, stop Houston, start it
again, and walk the field checklist in
`docs/windows-native-field-checklist.md`.

## Mapping check

- Every unit is assigned to a Bolt.
- Each Bolt names its verification before coding starts.

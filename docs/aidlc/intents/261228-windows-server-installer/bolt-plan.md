# Bolt plan

Intent: 261228-windows-server-installer
Profile: feature

| Bolt | Units | Size (hours) | Branch | Verification |
|---|---|---|---|---|
| B1 | U1 | 1 | `cursor/windows-server-compat-dc19` | ruff, pytest unit+integration, Windows CI unit job, i18n parity |
| B2 | U2 | 1 | later | Installer dry run on Windows, service start, firewall rule |
| B3 | U3 | 1 | later | Wizard browser check, EN/FR parity |
| B4 | U4 | 1 | later | Shortcuts, tray, field checklist |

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

### Demo for Léon

Show ADR 0008, the stories, a green Linux suite, and the Windows unit job.

## Mapping check

- Every unit is assigned to a Bolt.
- Each Bolt names its verification before coding starts.

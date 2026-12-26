# Bolt plan

Intent: 261226-field-room-reliability
Profile: bugfix

| Bolt | Units | Size (hours) | Branch | Verification |
|---|---|---|---|---|
| B1 | Room scripts, signer, discovery, storage, upload, wall | 8 | `fix/field-room-reliability` | See below |

## Bolt B1

### Goal

Remove the defects listed in the intent. One conventional commit for each
subject, with a check that fails on the previous code.

### Acceptance criteria covered

1. The room starts, updates, and is restored in 24 scenarios on a stand-in
   computer.
2. The signer runs on Python 3.10.
3. Eight threads that launch and prune together lose no planet and share no
   orbit.
4. A drawing of 60,000 points is accepted and stays within 2 pixels.
5. No picture of a deleted planet stays in `state/`.
6. Planets are byte for byte the same with the faster surface builder.

### Verification commands

```bash
make verify
bash scripts/check_room_scripts.sh
bash scripts/check_production_certs.sh
make check-render-math
make check-projector
```

### Demo for Léon

On the room PC, turn the internet off and run `bash scripts/setup_room.sh`. Then
run `bash scripts/check_room.sh` and read the new lines.

## Mapping check

- Every unit is assigned to a Bolt.
- Each Bolt names its verification commands before coding starts.

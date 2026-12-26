# The long wall checks play at night

Status: accepted
Date: 2026-12-26

## Context

The long checks play the 3D wall in a real browser. GitHub's computer has no
graphics card, so it draws a few pictures a second. The checks ran on every pull
request and on every push to `main`. They took 3 to 4 minutes before the new wall
and 9 to 10 after it.

On pull request #102 they went red three times. Once the wall had a real fault: a
sentence stayed on an empty wall. Twice the computer was too slow for the check.
By then 190 of the 676 runs of Projector CI had failed. Nobody knows how many of
those were real faults.

On December 26, 2026 at 17:17 Léon asked: "is it worth to have these checks in the
CI? I feel that we are struggling all of the time with those lower power computer
that build the CI, and I don't see the benifit".

One thing speaks against removing them all. A merge to `main` publishes the image
that a new room installs, and publishing waits for no check. The pull request is
the last look before that.

## Decision

Léon approved this at 17:21 on the same day.

1. A pull request and a push to `main` run the short checks and one quick look in a
   browser: the wall starts, planets arrive and leave, the wall comes back after a
   restart, and the setup and manager pages work.
2. The long checks play every night when the server, the wall or the scripts changed
   that day. **Run workflow** plays them at any time, for any branch.
3. They must be green on `main` before a version is tagged.
4. When a night is red, GitHub opens an issue with the link. It is repaired at the
   cause, like any red check. Other pull requests do not wait for it.
5. Whoever changes the wall runs `make check-projector` first and says so in the pull
   request. That plays every check, the long ones too.

## Consequences

- Nobody waits ten minutes for a small change.
- A small fault of the wall, such as a wrong colour or an odd camera move, can be in
  `main` until the next morning. A room that is installed that day has it too. A room
  that is updated to a tag does not.
- No check was removed or made weaker.

# Nobody Gets Stuck Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** When something goes wrong in a room, the wall repairs itself or a person is told what to do.

**Architecture:** Small repairs at the place of each fault, in the existing layers. No new service, no new library, no change to the upload contract. Only task 6 adds a screen part, for routes that exist already.

**Tech Stack:** FastAPI and Pillow (`houston/`), plain JavaScript modules, Kotlin with Compose, PowerShell and Inno Setup.

**Spec:** [intent.md](intent.md)

## Global Constraints

- English and Canadian French in the same change. Guide sentences stay under about 20 words.
- French has a no-break space before `:`, `?` and `!`.
- `joining.py` and `JoinNumber.kt` do the same sum. This plan changes neither sum.
- ktlint is exactly 1.5.0. `.ps1` files for Windows and `KidsGalaxyServer.iss` stay UTF-8 with BOM and CRLF.
- Nothing from a child's name goes to a log. Touch targets are 48 dp or more.
- `galaxy.js` is not rewritten, and nothing is assigned to `PlanetEntity.prototype`.
- One branch and one pull request for each bolt. Merge only after Léon's yes.

## Bolts

| Bolt | Tasks | Branch | Ends as |
|---|---|---|---|
| B1, a way out | 1 to 5 | `fix/nobody-gets-stuck` | version 1.6.1 |
| B2, the number on the manager tablet | 6 | `feat/manager-tablet-number` | version 1.7.0 |
| B3, tidy up | 7 | `chore/visible-warnings` | part of 1.7.0 |

## Review Focus

1. The adult says No to the Windows question for permission: the PIN stays, and the window says so. Task 1.
2. A picture that is broken for good: the wall asks again at each look, and never in a loop. Task 2.
3. A child draws, launches, and the manager deletes that planet: the same drawing may come again. Task 3.
4. A tablet with a wrong date: it must not say "another room". Task 5.
5. Allow is pressed on the computer and on the manager tablet at once: one card is made, not two. Task 6.

---

### Task 1: A forgotten PIN on Windows

**Files:**
- Create: `scripts/windows/kids-galaxy-houston-forget-pin.ps1`
- Modify: `packaging/windows/KidsGalaxyServer.iss` (`[Icons]`, custom messages), `houston/app/api/manager_page_routes.py` (`state`), `houston/static/manager/PinScreen.js`, `houston/static/manager/messages.js`, `docs/user/{en,fr}/troubleshooting.md` (step `page-forgot`), `docs/user/{en,fr}/windows.md`
- Test: `houston/tests/integration/test_manager_page.py`, `scripts/check_manager_page.py`, `scripts/check_windows_installer.py`, `.github/workflows/windows-installer.yml`

**Interfaces:**
- Produces: `GET /api/manager-page/status` gets `"platform": "windows" | "linux"`.
- Produces: `kids-galaxy-houston-forget-pin.ps1 [-Show] [-WhatIf]`, exit code 0 when no PIN is left, 1 when it stays.

- [ ] **Step 1: Write the failing tests**

```python
def test_the_page_knows_which_help_fits(client):
    assert client.get("/api/manager-page/status").json()["platform"] in {"windows", "linux"}
```

In `check_manager_page.py`, answer the status with `"platform": "windows"` and check that the page
shows `Forget the manager PIN` and not `reset_manager_pin.sh`. In the Windows workflow, choose a
PIN over the API, run the script, and check that `pin_chosen` is false and a planet is still there.

- [ ] **Step 2: Run them and see them fail.** `cd houston && python -m pytest tests/integration/test_manager_page.py -q`. Expected: `KeyError: 'platform'`.
- [ ] **Step 3: Write the script.** It asks Windows for administrator rights as `kids-galaxy-houston-enroll.ps1` does, and removes only `state\manager-page.json` of the data root. The service keeps running: open pages lock because their PIN is gone. If the adult says No, it says that the PIN is still the same.
- [ ] **Step 4: Add the Start menu entry and the words.** Entry: "Forget the manager PIN" / "Oublier le NIP de gestion". Page on Windows: "Forgot the PIN? Open the Start menu and choose Forget the manager PIN." / "NIP oublié ? Ouvrez le menu Démarrer et choisissez Oublier le NIP de gestion."
- [ ] **Step 5: Run all of them again.** Expected: pass. `python3 scripts/check_windows_installer.py` and `python3 scripts/check_i18n_parity.py` pass too.
- [ ] **Step 6: Commit** `fix(windows): give a way out of a forgotten manager PIN`

### Task 2: The wall asks again for a picture that failed

**Files:**
- Modify: `houston/static/projector/PlanetLoader.js` (`loadTexture`)
- Test: `scripts/js/check_wall_stays_current.mjs`, `scripts/check_projector.py`

**Interfaces:**
- Consumes: `PlanetLoader.remove(id)`, and `syncGallery` that adds what is missing.
- Produces: `PlanetLoader.retrySoon()`: one `reconcile()` after `RETRY_PICTURE_MS = 10_000`, never more than one waiting.

- [ ] **Step 1: Write the failing test.** In `check_projector.py`, let the first request for one picture fail and let the next ones pass. Assertion: within 30 seconds `[...kidPlanets.values()].every((planet) => planet.isFinished)`. In the `.mjs` check: a picture that always fails is asked for at most once in each 10 seconds, and `newestTimestamp` stays, so that its return is not greeted as news.
- [ ] **Step 2: Run it and see it fail.** `python scripts/check_projector.py`. Expected: the planet is never finished.
- [ ] **Step 3: In the error callback of `loadTexture`,** keep `textureLoadFailed()`, then `this.remove(payload.id)` and `this.retrySoon()`. A failed manifest calls `retrySoon()` as well: today it waits for up to five minutes.
- [ ] **Step 4: Run both checks again.** Expected: pass.
- [ ] **Step 5: Commit** `fix(wall): ask again for a picture that did not load`

### Task 3: The same drawing arrives once

**Files:**
- Create: `houston/app/application/recent_launches.py`
- Modify: `houston/app/application/use_cases.py` (`SubmitPlanetUseCase`), `houston/app/factory.py`
- Test: `houston/tests/unit/application/test_recent_launches.py`, `houston/tests/integration/test_drawing_manifest.py`

**Interfaces:**
- Produces: `RecentLaunches(clock, remember=timedelta(minutes=2), most=64)` with `once(key: str, launch: Callable[[], Planet], still_there: Callable[[str], bool]) -> Planet`. It keeps the planet of each key, and a second call with the same key waits for the first.
- The key is the SHA-256 of client, manifest bytes, name, shape, friends and the four colours.

- [ ] **Step 1: Write the failing tests.** `send_planet(client, **changes)` is a new helper in this file: the upload of `test_manifest_is_stored_and_exposed_with_planet_payload`.

```python
def test_a_launch_that_is_sent_again_is_the_same_planet(client):
    first, second = send_planet(client), send_planet(client)
    assert (first.status_code, second.status_code) == (200, 200)
    assert first.json()["planet_id"] == second.json()["planet_id"]
    assert len(client.get("/api/planets").json()["planets"]) == 1
```

Also: another name gives a second planet; another tablet gives a second planet; after a deletion
the same drawing arrives again; after two minutes it is a new planet; two calls at the same moment
store one; a launch that failed is not remembered.

- [ ] **Step 2: Run them and see them fail.** Expected: 429 for the second upload, or two planets.
- [ ] **Step 3: Write `RecentLaunches`,** and call it in `SubmitPlanetUseCase.execute` before the cooldown is checked. A repeated launch gets its answer without a cooldown, and publishes no second event.
- [ ] **Step 4: Run** `python -m pytest tests -q`. Expected: pass, and `make arch` passes.
- [ ] **Step 5: Commit** `fix(room): keep one planet when a tablet sends it twice`

### Task 4: A power cut leaves no empty planet

**Files:**
- Modify: `houston/app/infrastructure/filesystem_repository.py` (`_atomic_write_bytes`, `_images_newest_first`)
- Test: `houston/tests/unit/infrastructure/test_filesystem_repository.py`

- [ ] **Step 1: Write the failing tests**

```python
@pytest.mark.parametrize("damage", [b"", b"\0" * 400])
def test_a_picture_that_a_power_cut_emptied_is_not_a_planet(repo, tmp_path, damage):
    kept = repo.save("aaaaaaaaaa", "Kept", PNG)
    lost = repo.save("bbbbbbbbbb", "Lost", PNG)
    (tmp_path / lost.filename).write_bytes(damage)
    assert [planet.id for planet in repo.recent(20)] == [kept.id]
```

Also: `os.fsync` is called before `replace` (with `monkeypatch`), and `clear()` removes the damaged files too.

- [ ] **Step 2: Run them and see them fail.** Expected: both planets are listed.
- [ ] **Step 3: Flush and `os.fsync` the temporary file before `replace`.** Leave out a file that does not start with the eight bytes of a PNG, and say so once in the log with its id only.
- [ ] **Step 4: Run the file again.** Expected: pass.
- [ ] **Step 5: Commit** `fix(room): a power cut leaves no empty planet on the wall`

### Task 5: A tablet knows when the room is another one

**Files:**
- Modify: `android/connection/src/main/kotlin/com/kidsgalaxy/connection/{SessionClient,LinkedTablet,EnrollmentScreens}.kt`, both `MainActivity.kt`, `strings.xml` in English and French, `docs/user/{en,fr}/troubleshooting.md`
- Test: `SessionClientTest.kt`, `EnrollmentFlowTest.kt`

**Interfaces:**
- Produces: `enum class LinkCheck { FINE, REFUSED, OTHER_ROOM, NO_ANSWER }` and `SessionClient.check(client, baseUrl, deviceName): LinkCheck`. It replaces `isRemoved`, and `LinkedTablet` takes `check: suspend () -> LinkCheck`.

- [ ] **Step 1: Write the failing tests.** With the HTTPS server of `JoinClientTest`: a room with another certificate gives `OTHER_ROOM`; no server gives `NO_ANSWER`; 403 gives `REFUSED`; an expired certificate of the same room gives `NO_ANSWER`. In the flow test, `OTHER_ROOM` shows the sentence, "Keep this link" and the search for the room.
- [ ] **Step 2: See them fail on GitHub,** because this workspace cannot compile Kotlin. Expected: `Unresolved reference: LinkCheck`.
- [ ] **Step 3: Write it.** `OTHER_ROOM` only for an `SSLHandshakeException` that says the certificate has another issuer. A wrong date is not another room.
- [ ] **Step 4: Words.** "This tablet belongs to another room." "Ask an adult to open Add a tablet on the manager page." / "Cette tablette appartient à une autre salle." "Demandez à un adulte d’ouvrir Ajouter une tablette sur la page de gestion." The former card stays until a new one is there.
- [ ] **Step 5: ktlint here, the tests on GitHub.** Expected: pass.
- [ ] **Step 6: Commit** `fix(tablets): say when the room is another one`

### Task 6: The number on the manager tablet

**Files:**
- Modify: `houston/app/application/joining.py` (`watch`), `android/manager/src/main/kotlin/com/kidsgalaxy/manager/data/ManagerApi.kt`, `TabletsViewModel.kt`, `ui/AddTablet.kt` (`LinkStep`), `strings.xml` in both languages, `docs/decisions/0010-join-with-a-number.md`, `docs/user/{en,fr}/production-setup.md`
- Test: `houston/tests/unit/application/test_joining.py`, `FakeManagerApi.kt`, `TabletsViewModelTest.kt`, `ManagerToolsTest.kt`

**Interfaces:**
- Consumes: `POST /api/admin/join {role}` → `{"requests": [{"id", "number"}]}`, `/api/admin/join/{id}/allow`, `/api/admin/join/{id}/refuse`.
- Produces: `TabletsUiState.asking: List<JoinRequestDto>`, `TabletsViewModel.allow(id: String)` and `refuse(id: String)`.

- [ ] **Step 1: Write the failing server test**

```python
def test_two_adults_can_add_two_kinds_at_once(joining):
    ask(joining, "kid")  # the helper of this file: a tablet that shows its number
    [waiting] = joining.watch("kid")
    joining.watch("manager")
    assert [item.request_id for item in joining.watch("kid")] == [waiting.request_id]
```

- [ ] **Step 2: See it fail.** Expected: `[] == [...]`.
- [ ] **Step 3: In `watch`,** keep the time of the other kind: `self._open_until[role] = now + DOOR_STAYS_OPEN`. Each kind still closes 15 seconds after its own page is left.
- [ ] **Step 4: Write the failing app tests.** A tablet that asks shows "482 913", Allow and "No, refuse". Allow calls the route once, and the list then says that the tablet is linked. An older room answers 404: the step shows the QR code as today.
- [ ] **Step 5: Write the app part.** `look()` posts `watch` only while "Add a tablet" is open. The first thing of the third step is the number. "Show the code" stays under it. The words are those of the manager page.
- [ ] **Step 6: Run the server tests here and the app tests on GitHub.** Expected: pass, with pictures of the step in both languages.
- [ ] **Step 7: Commit** `feat(manager): compare the number on the manager tablet`

### Task 7: Warnings that somebody sees

**Files:**
- Modify: `.github/workflows/ci.yml` (job "Python dependency audit"), `houston/app/infrastructure/image_processor.py`, `packaging/windows/nginx-kids-galaxy.conf`, `AGENTS.md`
- Create: `houston/known-weaknesses.txt`
- Test: `houston/tests/unit/infrastructure/test_image_processor.py`, `scripts/check_windows_installer.py`

- [ ] **Step 1: Write the failing test.** A TIFF raises `ImageValidationError` when `normalize_to_png` is called directly. The upload refuses it already (played: 400).
- [ ] **Step 2: See it fail.** Expected: no error is raised.
- [ ] **Step 3: Open pictures with `formats=("PNG", "JPEG")`.**
- [ ] **Step 4: Let the audit turn red.** Take away `|| true`. `known-weaknesses.txt` has one line for each exception: the id, the reason, and the day to look again. First line: `CVE-2026-137940`, "ImageMath is not used", 2027-03-31. A day that is past turns the job red.
- [ ] **Step 5: `access_log off;` in the Windows gateway.** Errors are still written. `AGENTS.md`: the gallery size is 20.
- [ ] **Step 6: Run** `python -m pytest tests -q` and `python3 scripts/check_windows_installer.py`. Expected: pass.
- [ ] **Step 7: Commit** `chore: show known weaknesses, and keep the gateway log small`

---

## Verification of each bolt

`make verify`, the page checks, the long wall checks before a tag, and for B1 the Windows workflow.

## Demo for Léon

- **B1:** forget the PIN from the Start menu. Turn the Wi-Fi of the phone off during a launch, turn it on and launch again: one planet. Erase the room: the phone says that it belongs to another room.
- **B2:** add a tablet with the manager app and compare the number there.

## Mapping check

Problems 1 to 5 are tasks 1 to 5. Problems 6 and 7 are task 6. Problems 8 to 11 are task 7.

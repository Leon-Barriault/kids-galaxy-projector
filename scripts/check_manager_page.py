#!/usr/bin/env python3
"""The manager page of the room computer, used the way the adult uses it.

A server that checks every role, and a real browser on the same computer. The
tablets are played through the gateway's headers. Nothing here looks inside the
page's own code: only at what a person can see, press and save.
"""

from __future__ import annotations

import hashlib
import os
import re
import subprocess
import sys
import time
from collections.abc import Callable

from _projector_deps import require as _require_projector_dependencies

_require_projector_dependencies()

import httpx
from playwright.sync_api import Browser, Page, Route, expect, sync_playwright

from check_projector import FAILURES, REPO_ROOT, SERVER_DIR, Server, check, chromium_executable

sys.path.append(str(SERVER_DIR))
from app.domain.enrollment import TabletRole
from app.domain.joining import join_number
from tests.helpers_apk import write_apk

PIN = "204713"
OTHER_PIN = "918273"
#: The plan promises that a change made elsewhere shows within five seconds.
SOON_MS = 5_000
#: A child can type this. It must stay a name.
TRICKY_NAME = "<img src=x onerror=alert(1)>"


def through_the_gateway(role: str) -> dict[str, str]:
    return {
        "X-Kids-Galaxy-Proxy": "mtls-gateway",
        "X-Kids-Galaxy-Client-Verified": "SUCCESS",
        "X-Kids-Galaxy-Role": role,
    }


class Room(Server):
    """The server as a room runs it. Uploads come from a kid tablet."""

    headers = through_the_gateway("kid")

    def __init__(self) -> None:
        super().__init__()
        self.certs = self.root / "certs"
        self.apps = self.root / "apps"
        self.state.mkdir(parents=True)
        self.signer: subprocess.Popen | None = None
        self.environment = {
            "INSECURE_DEV": "0",
            "AUTHORIZATION_ENABLED": "1",
            "ENVIRONMENT": "production",
            "CERT_DIR": str(self.certs),
            "APPS_DIR": str(self.apps),
            "ENROLL_SIGNER_SOCKET": str(self.state / "s"),
        }

    def __enter__(self) -> "Room":
        # The cards of a real room, and the program that signs them.
        subprocess.run(
            ["bash", str(REPO_ROOT / "scripts" / "production_certs.sh"), "init"],
            env={**os.environ, "CERTS_DIR": str(self.certs), "SERVER_IP": "10.9.8.7"},
            check=True,
            capture_output=True,
        )
        self.signer = subprocess.Popen(
            [
                *(sys.executable, str(REPO_ROOT / "scripts" / "enroll_signer.py")),
                *("--socket", str(self.state / "s"), "--cert-dir", str(self.certs)),
                *("--state-dir", str(self.state)),
            ]
        )
        return super().__enter__()

    def __exit__(self, *problem: object) -> None:
        if self.signer:
            self.signer.kill()
            self.signer.wait()
        super().__exit__(*problem)

    def prepare(self) -> None:
        """Nobody has to look at a wall here, so nothing is changed beforehand."""

    def link_a_tablet(self, token: str) -> None:
        """What the app does after it has scanned the code."""
        key = self.root / "tablet.key"
        request = subprocess.run(
            [
                *("openssl", "req", "-new", "-newkey", "ec", "-pkeyopt", "ec_paramgen_curve:P-256"),
                *("-nodes", "-keyout", str(key), "-subj", "/CN=tablet"),
            ],
            check=True,
            capture_output=True,
            text=True,
        )
        httpx.post(
            f"{self.base}/api/enroll", json={"token": token, "csr": request.stdout}, timeout=20
        ).raise_for_status()

    def ask_to_join(self, role: str) -> tuple[str, str, str]:
        """What the app does when it has found the room: the number, and how to hear the answer."""
        word = "0f" * 16
        request = subprocess.run(
            [
                *("openssl", "req", "-new", "-newkey", "ec", "-pkeyopt", "ec_paramgen_curve:P-256"),
                *("-nodes", "-keyout", str(self.root / "new.key"), "-subj", "/CN=tablet"),
            ],
            check=True,
            capture_output=True,
            text=True,
        ).stdout
        question = {
            "role": role,
            "csr": request,
            "commitment": hashlib.sha256(word.encode()).hexdigest(),
        }
        asked = httpx.post(f"{self.base}/api/join", json=question, timeout=20)
        asked.raise_for_status()
        path = f"{self.base}/api/join/{asked.json()['id']}"
        self.hear(path, word)
        ca = subprocess.run(
            ["openssl", "x509", "-in", str(self.certs / "ca.crt"), "-outform", "der"],
            check=True,
            capture_output=True,
        ).stdout
        number = join_number(
            role=TabletRole(role),
            fingerprint=hashlib.sha256(ca).hexdigest(),
            csr=request,
            tablet_word=word,
            room_word=asked.json()["word"],
        )
        return number, path, word

    def hear(self, path: str, word: str) -> str:
        answer = httpx.post(path, json={"word": word}, timeout=20)
        answer.raise_for_status()
        return answer.json()["state"]

    def settings(self) -> dict:
        return httpx.get(f"{self.base}/api/behavior", timeout=10).json()["settings"]

    def change_from_the_tablet(self, **changes: object) -> None:
        httpx.put(
            f"{self.base}/api/behavior",
            json={**self.settings(), **changes},
            headers=through_the_gateway("manager"),
            timeout=10,
        ).raise_for_status()

    def remove_from_the_tablet(self, planet_id: str) -> None:
        httpx.delete(
            f"{self.base}/api/planets/{planet_id}",
            headers=through_the_gateway("manager"),
            timeout=10,
        ).raise_for_status()

    def names(self) -> list[str]:
        planets = httpx.get(f"{self.base}/api/planets", timeout=10).json()["planets"]
        return [planet["name"] for planet in planets]


class Desk:
    """One browser window on the room computer."""

    def __init__(self, browser: Browser, room: Room, *, two_screens: bool = True, **options):
        self.context = browser.new_context(
            viewport={"width": 1280, "height": 800},
            locale="en-CA",
            accept_downloads=True,
            **options,
        )
        # Headless Chromium has one screen. The room has the wall as a second one.
        self.context.add_init_script(
            f"""
            window.kgTwoScreens = {str(two_screens).lower()};
            Object.defineProperty(Object.getPrototypeOf(window.screen), 'isExtended', {{
              configurable: true, get: () => window.kgTwoScreens }});
            window.print = () => {{
              const card = document.querySelector('.card-to-print img');
              window.kgPrinted = {{ width: card?.naturalWidth ?? 0, title: document.title }};
              window.dispatchEvent(new Event('afterprint'));
            }};
            """
        )
        self.page: Page = self.context.new_page()
        self.problems: list[str] = []
        self.page.on("pageerror", lambda error: self.problems.append(f"error: {error}"))
        self.page.on("console", self._note_console)
        self.page.on("request", lambda request: self._note_request(request.url, room.base))
        self.url = f"{room.base}/manager"

    def _note_console(self, message) -> None:
        # The browser reports refused PINs by itself. Everything else is ours.
        if message.type == "error" and "status of 4" not in message.text:
            self.problems.append(f"console: {message.text}")

    def _note_request(self, url: str, base: str) -> None:
        if not url.startswith((base, "data:", "blob:")):
            self.problems.append(f"left the room: {url}")

    def open(self) -> Page:
        self.page.goto(self.url)
        return self.page

    def close(self, name: str) -> None:
        check(not self.problems, f"{name}: nothing went wrong in the browser ({self.problems[:3]})")
        self.context.close()


def button(page: Page, name: str):
    return page.get_by_role("button", name=name, exact=True)


def card(page: Page, holiday: str):
    """A holiday of the Sky tab. Its button also says its dates, and whether it is on."""
    return page.locator(".theme").filter(has_text=holiday)


def type_pin(page: Page, pin: str) -> None:
    page.keyboard.type(pin)
    page.keyboard.press("Enter")


def shows(page: Page, text: str, timeout: int = SOON_MS) -> bool:
    try:
        expect(page.get_by_text(text, exact=True).first).to_be_visible(timeout=timeout)
    except AssertionError:
        return False
    return True


def until(page: Page, expression: str, seconds: float) -> object:
    """Ask again until it is true. The page forbids the way Playwright waits."""
    deadline = time.monotonic() + seconds
    while not (value := page.evaluate(expression)) and time.monotonic() < deadline:
        page.wait_for_timeout(50)
    return value


def private_things(page: Page, names: list[str]) -> list[str]:
    """What a stranger could read: names anywhere in the page, and planet pictures."""
    html = page.content()
    found = [name for name in names if name in html]
    pictures = page.locator("img[src^='blob:'], img[src*='uploads']").count()
    return found + [f"{pictures} pictures"] * bool(pictures)


def first_use(browser: Browser, room: Room) -> None:
    print("\nfirst use")
    desk = Desk(browser, room)
    page = desk.open()
    check(shows(page, "Choose a PIN"), "a new computer asks for a PIN")

    type_pin(page, "123456")
    check(shows(page, "Type it again"), "the PIN is asked twice")
    type_pin(page, "123456")
    check(
        shows(page, "This PIN is too easy to guess. Choose another one."),
        "an easy PIN is refused with a reason",
    )
    type_pin(page, PIN)
    type_pin(page, OTHER_PIN)
    check(shows(page, "The two PINs are different. Start again."), "a slip is noticed")

    for digit in PIN:
        button(page, digit).click()
    button(page, "Open").click()
    type_pin(page, PIN)
    check(
        shows(page, "No planets yet — kids can start drawing!"),
        "the right PIN opens the page, by mouse and by keyboard",
    )
    desk.close("first use")


def planets(browser: Browser, room: Room) -> None:
    print("\nplanets")
    desk = Desk(browser, room)
    page = desk.open()
    check(shows(page, "Type your PIN"), "a new window asks for the PIN")
    type_pin(page, PIN)
    expect(page.get_by_role("heading", name="No planets yet")).to_be_visible()

    oceana = room.upload("Océana", colour=(30, 111, 217))
    check(shows(page, "Océana"), "a planet from a tablet appears within five seconds")
    lava = room.upload("Lave", colour=(62, 39, 35), style="cratered")
    room.upload(TRICKY_NAME, colour=(255, 214, 0))
    check(shows(page, TRICKY_NAME), "a name made of code is shown as a name")
    check(shows(page, "3 planets on the wall"), "the planets are counted")

    page.get_by_role("button", name="Océana Classic").click()
    check(
        page.get_by_role("heading", name="Océana").is_visible(), "the picked planet is shown large"
    )
    finished = "document.querySelector('.chosen img[src^=\"blob:\"]')?.naturalWidth > 0"
    check(bool(until(page, finished, 15)), "its picture is there")

    button(page, "Print the card").click()
    printed = until(page, "window.kgPrinted", 20) or {}
    check(printed.get("width") == 1600, f"printing opens with the finished card ({printed})")
    check("Océana" in printed.get("title", ""), "the print job has the planet's name")
    check(page.locator(".card-to-print img").count() == 0, "the card is gone after printing")

    with page.expect_download(timeout=60_000) as saved:
        button(page, "Save for 3D printing").click()
    download = saved.value
    size = download.path().stat().st_size
    check(size > 100_000, f"the 3D file is complete ({size // 1024} KB)")
    check(
        download.suggested_filename == f"Oc_ana_{oceana}.stl"
        or re.fullmatch(rf"Oc.ana_{oceana}\.stl", download.suggested_filename) is not None,
        f"the 3D file is named after the planet ({download.suggested_filename})",
    )

    button(page, "Remove this planet").click()
    question = page.get_by_role("dialog")
    check(
        "“Océana” will leave" in question.inner_text(),
        "removing a planet asks first, with its name",
    )
    page.keyboard.press("Escape")
    check("Océana" in room.names(), "Escape keeps the planet")
    button(page, "Remove this planet").click()
    question.get_by_role("button", name="Remove", exact=True).click()
    check(shows(page, "Removed “Océana”"), "removing says what was removed")
    check("Océana" not in room.names(), "the planet left the room")

    room.remove_from_the_tablet(lava)
    try:
        expect(page.get_by_role("button", name="Lave")).to_have_count(0, timeout=SOON_MS)
        gone = True
    except AssertionError:
        gone = False
    check(gone, "a planet removed on the tablet disappears within five seconds")

    room.upload("Jungle", colour=(0, 105, 92))
    shows(page, "Jungle")
    button(page, "Erase the names").click()
    question.get_by_role("button", name="Erase the names", exact=True).click()
    check(shows(page, "Planet names cleared"), "erasing the names is confirmed")
    check(room.names() == ["", ""], f"the planets stay without a name ({room.names()})")
    check("Jungle" not in page.content(), "no name is left on the page")

    button(page, "Clear all").click()
    check("This deletes all 2 planet(s)" in question.inner_text(), "clearing the wall asks first")
    button(page, "Keep them").click()
    check(len(room.names()) == 2, "“Keep them” keeps them")
    button(page, "Clear all").click()
    question.get_by_role("button", name="Clear all", exact=True).click()
    check(shows(page, "No planets yet — kids can start drawing!"), "the wall can be emptied")
    desk.close("planets")


def eventually(true: Callable[[], object], seconds: float = 5) -> bool:
    deadline = time.monotonic() + seconds
    while not true() and time.monotonic() < deadline:
        time.sleep(0.05)
    return bool(true())


def sky(browser: Browser, room: Room) -> None:
    print("\nsky")
    desk = Desk(browser, room)
    page = desk.open()
    shows(page, "Type your PIN")
    type_pin(page, PIN)
    button(page, "Sky").click()
    check(shows(page, "Theme"), "the sky tab opens")
    broken = until(
        page,
        "[...document.querySelectorAll('.sky img')].every((image) => image.complete) && "
        "[[...document.querySelectorAll('.sky img')].filter((image) => !image.naturalWidth).length]",
        10,
    )
    check(broken == [0], f"every theme and look has its picture ({broken})")

    check(
        "Oct 15 – Nov 1" in card(page, "Halloween").inner_text(),
        "a holiday says when it is on the wall",
    )
    card(page, "Halloween").click()
    check(
        eventually(lambda: "halloween" not in room.settings()["enabled_themes"]),
        "in automatic mode, pressing a holiday turns it off",
    )
    check(card(page, "Halloween").inner_text().startswith("Off"), "and it says so")
    card(page, "Halloween").click()
    check(
        eventually(lambda: "halloween" in room.settings()["enabled_themes"]),
        "pressing it again brings it back",
    )
    check(card(page, "Birthday").is_hidden(), "a birthday is not in the calendar")
    button(page, "Manual").click()
    button(page, "Night sky").click()
    check(
        eventually(
            lambda: (
                (room.settings()["mode"], room.settings()["manual_theme"])
                == ("manual", "night-sky")
            )
        ),
        "in manual mode, pressing a sky chooses it",
    )
    button(page, "Like the drawing").click()
    check(
        eventually(lambda: room.settings()["planet_rendering"] == "front-view"),
        "the look of the planets changes",
    )
    comets = page.get_by_role("switch", name=re.compile("^Comets"))
    before = room.settings()["comets_enabled"]
    comets.click()
    check(
        eventually(lambda: room.settings()["comets_enabled"] is not before),
        "a switch changes one thing on the wall",
    )
    often = page.get_by_role("group", name="How often: Comets")
    often.get_by_role("button", name="Rare", exact=True).click()
    check(
        eventually(lambda: room.settings()["comet_frequency"] == "rare"),
        "how often comets come can be chosen",
    )
    named = page.get_by_role("group", name="Name of the newest planet")
    named.get_by_role("button", name="1 min", exact=True).click()
    check(
        eventually(lambda: room.settings()["newest_name_seconds"] == 60),
        "how long the newest planet is named can be chosen",
    )
    kept = room.settings()
    check(
        (kept["manual_theme"], kept["planet_rendering"]) == ("night-sky", "front-view"),
        "one change does not undo another",
    )
    for name in (
        "Calm sky",
        "Clean wall",
        "Visit each planet",
        "Asteroid belt",
        "Asteroid fly-bys",
    ):
        page.get_by_role("switch", name=re.compile(f"^{name}")).click()
    after = {**kept, "calm_mode": False, "clean_wall": True, "planet_visits": False}
    after |= {"asteroid_belt_enabled": True, "flyby_asteroids_enabled": True}
    check(eventually(lambda: room.settings() == after), "quick presses all arrive")
    check(named.is_hidden(), "a clean wall names nobody, so there is nothing to choose")

    room.change_from_the_tablet(clean_wall=False)
    switch = page.get_by_role("switch", name=re.compile("^Clean wall"))
    check(
        eventually(lambda: switch.get_attribute("aria-checked") == "false"),
        "a change made on the tablet shows within five seconds",
    )
    room.change_from_the_tablet(
        mode="auto", planet_rendering="classic", calm_mode=True, comets_enabled=False
    )
    page.get_by_label("Province").select_option(label="Alberta")
    check(eventually(lambda: room.settings()["region"] == "ca-ab"), "the province can be chosen")
    check(
        eventually(lambda: card(page, "Family Day").is_visible())
        and card(page, "Fête nationale").is_hidden(),
        "the page shows the holidays of that province",
    )
    desk.close("sky")


def calendar(browser: Browser, room: Room) -> None:
    """What is on the wall now and what comes, whatever day this check runs."""
    print("\ncalendar")
    desk = Desk(browser, room)
    today: dict = {}

    def on_another_day(route: Route) -> None:
        answer = route.fetch()
        state = answer.json()
        state["calendar"].update(today)
        route.fulfill(response=answer, json=state)

    desk.page.route("**/api/behavior", on_another_day)
    today.update(
        now={"theme": "christmas", "until": "2026-12-26"},
        next={"theme": "new-year", "from": "2026-12-27"},
    )
    page = desk.open()
    shows(page, "Type your PIN")
    type_pin(page, PIN)
    button(page, "Sky").click()
    check(
        shows(page, "Now: Christmas, until December 26. Next: New Year, from December 27."),
        "the page says what is on the wall and what comes",
    )
    check(card(page, "Christmas").inner_text().startswith("Now"), "the holiday of today stands out")
    today.update(now=None, next={"theme": "canada-day", "from": "2027-07-01"})
    check(
        shows(page, "Now: an everyday sky. Next: Canada Day, from July 1.", 10_000),
        "it also says when no holiday is on",
    )
    button(page, "Switch between English and French").click()
    check(
        shows(
            page,
            "En ce moment\u00a0: le ciel de tous les jours. Ensuite\u00a0: Fête du Canada, dès le 1er juillet.",
        )
        and "15 oct. – 1er nov." in card(page, "Halloween").inner_text(),
        "and in French",
    )
    desk.close("calendar")


def today_only(browser: Browser, room: Room) -> None:
    print("\ntoday only")
    room.change_from_the_tablet(mode="manual", manual_theme="night-sky")
    desk = Desk(browser, room)
    page = desk.open()
    shows(page, "Type your PIN")
    type_pin(page, PIN)
    button(page, "Sky").click()
    button(page, "Today only").click()
    check(
        shows(page, "Choose the sky for today. At midnight the wall goes on as before."),
        "a sky for one day can be chosen",
    )
    page.wait_for_timeout(300)
    check(room.settings()["today_only"] is None, "the wall waits until one is chosen")

    words = page.get_by_label("Words on the wall")
    words.press_sequentially("Happy birthday, Léa! " * 3)
    check(len(words.input_value()) == 40, "forty letters are the most")
    words.fill("Happy birthday, Léa!")
    button(page, "Birthday").click()

    def chosen() -> tuple | None:
        sky = room.settings()["today_only"]
        return sky and (sky["theme"], sky["words"])

    check(
        eventually(lambda: chosen() == ("birthday", "Happy birthday, Léa!")),
        "one press sends the sky and the words to the wall",
    )
    check(
        shows(page, "Birthday stays until midnight. Then the wall goes on as before."),
        "the page says how long it stays",
    )
    words.fill("Bonne fête, Léa\u00a0!")
    words.press("Enter")
    check(
        eventually(lambda: chosen() == ("birthday", "Bonne fête, Léa\u00a0!")),
        "other words need no second choice of the sky",
    )
    page.get_by_role("switch", name=re.compile("^Clean wall")).click()
    check(
        shows(page, "The clean wall is on, so nobody sees these words."),
        "the page says when a clean wall hides them",
    )
    page.get_by_role("switch", name=re.compile("^Clean wall")).click()

    room.change_from_the_tablet(today_only={"theme": "easter", "words": "Bravo"})
    words.blur()
    check(
        eventually(lambda: words.input_value() == "Bravo", 10),
        "words from the tablet show here too",
    )
    button(page, "Manual").click()
    check(eventually(lambda: chosen() is None), "another choice ends it at once")
    kept = room.settings()
    check(
        (kept["mode"], kept["manual_theme"]) == ("manual", "night-sky"),
        "and the wall goes on as before",
    )
    desk.close("today only")


def health(browser: Browser, room: Room) -> None:
    print("\nhealth")
    desk = Desk(browser, room)
    page = desk.open()
    shows(page, "Type your PIN")
    type_pin(page, PIN)
    button(page, "Health").click()
    check(shows(page, "System server is reachable"), "the health tab opens")
    check(
        page.get_by_role("listitem").filter(has_text="The wall is not connected").count() == 1,
        "it says that no wall is connected",
    )
    check(shows(page, "Kid tablets seen recently: 1"), "it counts the tablets")
    desk.close("health")


class Phone:
    """A phone on the Wi-Fi of the room. It has no card, so it has only the link."""

    def __init__(self, browser: Browser, room: Room, link: str, language: str = "en-CA"):
        self.room = room
        # The link names the port of the tablets. This room has no gateway in front of it.
        self.link = room.base + link[link.index("/get/") :]
        self.context = browser.new_context(
            viewport={"width": 390, "height": 844},
            locale=language,
            is_mobile=True,
            has_touch=True,
            accept_downloads=True,
        )
        self.page = self.context.new_page()
        self.problems: list[str] = []
        self.page.on("pageerror", lambda error: self.problems.append(f"error: {error}"))
        self.page.on(
            "console",
            lambda message: (
                message.type == "error"
                and "status of 404" not in message.text
                and self.problems.append(message.text)
            ),
        )
        self.page.goto(self.link)

    def download(self) -> tuple[str, bytes]:
        with self.page.expect_download() as started:
            self.page.get_by_role("link", name="Download the app").tap()
        return started.value.suggested_filename, started.value.path().read_bytes()

    def close(self) -> None:
        wide = self.page.evaluate("document.documentElement.scrollWidth > window.innerWidth")
        check(not wide, "the phone's page fits its screen")
        check(not self.problems, f"the phone's page runs cleanly ({self.problems[:3]})")
        self.context.close()


def new_tablet(browser: Browser, room: Room) -> None:
    """No cable: the Wi-Fi, the app and the link, each with its own code."""
    print("\na new tablet")
    desk = Desk(browser, room)
    page = desk.open()
    shows(page, "Type your PIN")
    type_pin(page, PIN)
    button(page, "Tablets").click()
    button(page, "Add a tablet").click()
    steps = page.get_by_role("heading", level=2)
    expect(steps).to_have_count(3, timeout=SOON_MS)
    check(
        [step.inner_text().split("\n")[-1] for step in steps.all()]
        == ["Join the Wi-Fi", "Get the app", "Link it to the room"],
        "the three steps for a new tablet are shown",
    )
    golden = page.locator(".steps .main")
    check(golden.inner_text() == "Show the code", "only the first step has a golden button")
    missing = page.get_by_text(re.compile(r"The app file is not on this computer yet\..*apps"))
    expect(missing).to_be_visible(timeout=SOON_MS)
    check(missing.is_visible(), "a missing app file is explained, with its folder")
    app = write_apk(room.apps / "app-release.apk", version_name="9.8.7")
    write_apk(room.apps / "manager-release.apk", "com.kidsgalaxy.manager", version_name="9.8.7")
    check(shows(page, "Version 9.8.7 · 1 MB", 2 * SOON_MS), "a new file is noticed by itself")

    page.get_by_label("Wi-Fi password, if it has one").fill("short")
    form = page.locator("form")
    form.get_by_role("button", name="Show the code").click()
    check(
        shows(page, "A Wi-Fi password has 8 to 63 letters, digits or signs, without accents."),
        "a Wi-Fi password that cannot exist is explained",
    )
    page.get_by_label("Wi-Fi password, if it has one").fill("planets4ever")
    form.get_by_role("button", name="Show the code").click()
    wifi = page.get_by_alt_text("QR code that joins the Wi-Fi")
    expect(wifi).to_be_visible(timeout=SOON_MS)
    check("planets4ever" not in page.content(), "the password is only in the code")
    check(golden.inner_text() == "Share the app", "then the golden button is the one of the app")

    with page.expect_response("**/api/admin/apps/kid/link") as shared:
        button(page, "Share the app").click()
    square = page.get_by_alt_text("QR code that gets the app")
    expect(square).to_be_visible(timeout=SOON_MS)
    check(square.bounding_box()["width"] >= 230, "the code is large enough to scan")
    check(golden.inner_text() == "Show the code", "and then the one that links the tablet")
    check(page.get_by_text(re.compile(r"Closes in (10:00|9:5\d)")).count() == 1, "it counts down")

    phone = Phone(browser, room, shared.value.json()["url"])
    check(
        shows(phone.page, "Kids Galaxy for this tablet or phone"), "the phone knows which app it is"
    )
    name, content = phone.download()
    check(name == "kids-galaxy.apk", f"the file has a clear name ({name})")
    check(content == app.read_bytes(), "the phone gets exactly the file of the computer")
    check(shows(page, "Downloads started: 1", 2 * SOON_MS), "the computer sees the download")

    button(page, "Stop sharing").click()
    check(shows(page, "The link is closed."), "the adult can close the link")
    phone.page.reload()
    check(shows(phone.page, "This link is closed"), "the phone then finds a closed door")
    phone.close()

    with page.expect_response("**/api/admin/apps/kid/link") as again:
        button(page, "Share the app").click()
    with page.expect_response("**/api/admin/apps/kid/link") as closed:
        button(page, "Manager tablet or phone").click()
    check(closed.value.request.method == "DELETE", "choosing the other app closes the first link")
    with page.expect_response("**/api/admin/apps/manager/link") as shared:
        button(page, "Share the app").click()
    french = Phone(browser, room, shared.value.json()["url"], "fr-CA")
    check(
        shows(french.page, "Gestionnaire Kids Galaxy pour cette tablette ou ce téléphone"),
        "a French phone reads French",
    )
    french.close()
    old = Phone(browser, room, again.value.json()["url"])
    check(shows(old.page, "This link is closed"), "the first link stays closed")
    old.close()
    with page.expect_response("**/api/admin/apps/manager/link") as closed:
        button(page, "Back to the tablets").click()
    check(closed.value.request.method == "DELETE", "leaving the steps closes the link")
    check(shows(page, "Room tablets"), "and shows the list again")
    desk.close("a new tablet")


def joins_by_itself(browser: Browser, room: Room) -> None:
    """The app finds the room, and the adult compares one number."""
    print("\na tablet that joins by itself")
    desk = Desk(browser, room)
    page = desk.open()
    shows(page, "Type your PIN")
    type_pin(page, PIN)
    button(page, "Tablets").click()
    button(page, "Add a tablet").click()
    check(shows(page, "Waiting for the tablet…"), "the page waits for a tablet")
    refused = httpx.post(
        f"{room.base}/api/join",
        json={"role": "manager", "csr": "x" * 40, "commitment": "0" * 64},
        timeout=10,
    )
    check(refused.status_code == 409, "the other kind of tablet cannot ask meanwhile")
    # Somebody links a manager tablet elsewhere.
    minted = httpx.post(
        f"{room.base}/api/admin/tablets/enroll-tokens",
        json={"role": "manager"},
        headers=through_the_gateway("manager"),
        timeout=10,
    )
    with page.expect_response("**/api/admin/tablets"):
        room.link_a_tablet(minted.json()["token"])
    page.wait_for_timeout(5_000)
    check(
        page.get_by_text("Waiting for the tablet…").count() == 1,
        "a tablet of the other kind does not end the wait",
    )

    number, path, word = room.ask_to_join("kid")
    on_screen = f"{number[:3]} {number[3:]}"
    check(shows(page, on_screen), "the page shows the number of the tablet")
    page.screenshot(path=str(REPO_ROOT / "artifacts" / "join-asks.png"), full_page=True)
    button(page, "No, refuse").click()
    check(shows(page, "Waiting for the tablet…"), "a refused tablet is gone")
    check(room.hear(path, word) == "refused", "and hears it")

    number, path, word = room.ask_to_join("kid")
    check(shows(page, f"{number[:3]} {number[3:]}"), "it can ask again")
    check(room.hear(path, word) == "waiting", "nothing happens before the adult decides")
    button(page, "Allow").click()
    check(shows(page, re.compile(r"Kid tablet \d+ is linked")), "one press links the tablet")
    check(room.hear(path, word) == "allowed", "and the tablet gets its card")
    desk.close("a tablet that joins by itself")


def tablets(browser: Browser, room: Room) -> None:
    print("\ntablets")
    desk = Desk(browser, room)
    page = desk.open()
    shows(page, "Type your PIN")
    type_pin(page, PIN)
    button(page, "Tablets").click()
    # The certificate script makes one card of each kind for a new room.
    check(shows(page, "Manager tablet 1"), "the tablets of the room are listed")
    button(page, "Add a tablet").click()
    with page.expect_response("**/enroll-tokens") as answer:
        page.get_by_role("button", name="Show the code").last.click()
    code = page.get_by_alt_text("QR code that links one tablet")
    expect(code).to_be_visible(timeout=SOON_MS)
    check(True, "a tablet can be linked without a manager tablet")
    check(code.evaluate("image => image.naturalWidth") > 100, "its QR code is shown")
    check(
        page.get_by_text(re.compile(r"This code expires in (5:00|4:5\d)")).count() == 1,
        "the page counts down",
    )
    room.link_a_tablet(answer.value.json()["token"])
    check(shows(page, "Kid tablet 2 is linked"), "the page notices the new tablet by itself")

    row = page.get_by_role("listitem").filter(has_text="Kid tablet 2")
    row.get_by_role("button", name="Remove", exact=True).click()
    question = page.get_by_role("dialog")
    check("Kid tablet 2 will no longer" in question.inner_text(), "removing a tablet asks first")
    question.get_by_role("button", name="Remove", exact=True).click()
    check(shows(page, "Removed"), "a tablet can be removed")
    with page.expect_response("**/relink") as answer:
        button(page, "Link again").click()
    room.link_a_tablet(answer.value.json()["token"])
    check(shows(page, "Kid tablet 2 is linked"), "and linked again")
    check("Linked. Last opened" in row.inner_text(), "the list says when a tablet was last opened")

    group = page.locator(".tablet-group")
    managers = group.filter(has=page.get_by_role("heading", name="Manager tablets"))
    kids = group.filter(has=page.get_by_role("heading", name="Kid tablets"))
    check(
        managers.get_by_role("listitem").count() == 1
        and kids.get_by_role("listitem").filter(has_text="Kid tablet 2").count() == 1,
        "manager tablets and kid tablets stand apart",
    )
    page.screenshot(path=str(REPO_ROOT / "artifacts" / "tablets.png"), full_page=True)
    row.get_by_role("button", name="Remove", exact=True).click()
    question.get_by_role("button", name="Remove", exact=True).click()
    button(page, "Clear this list").click()
    expect(row).to_have_count(0, timeout=SOON_MS)
    check(True, "the removed tablets can be cleared from the list")
    managers.get_by_role("button", name="Remove", exact=True).click()
    check("is the only manager tablet" in question.inner_text(), "the last manager tablet warns")
    question.get_by_role("button", name="Remove", exact=True).click()
    check(shows(page, "Removed tablets"), "this computer can remove the last manager tablet")

    button(page, "Add a tablet").click()
    button(page, "Manager tablet or phone").click()
    with page.expect_response("**/enroll-tokens"):
        page.get_by_role("button", name="Show the code").last.click()
    expect(code).to_be_visible(timeout=SOON_MS)
    with page.expect_response("**/enroll-tokens?role=manager") as cancelled:
        button(page, "Planets").click()
    check(cancelled.value.json()["cancelled"] == 1, "leaving the code cancels it")
    desk.close("tablets")


def language(browser: Browser, room: Room) -> None:
    print("\nlanguage")
    desk = Desk(browser, room)
    page = desk.open()
    button(page, "Switch between English and French").click()
    check(shows(page, "Tapez votre NIP"), "the PIN screen speaks French")
    type_pin(page, PIN)
    check(
        shows(
            page, "Aucune planète pour le moment — les enfants peuvent commencer à dessiner\u00a0!"
        ),
        "the page speaks French",
    )
    check(page.locator("html").get_attribute("lang") == "fr", "the browser knows the language")
    page.reload()
    check(shows(page, "Planètes"), "the choice is remembered")
    desk.close("language")


def keyboard_only(browser: Browser, room: Room) -> None:
    print("\nkeyboard only")
    room.upload("Tourbillon", colour=(26, 35, 126))
    room.upload("Pois-Pois", colour=(250, 250, 250))
    desk = Desk(browser, room)
    page = desk.open()
    shows(page, "Type your PIN")
    type_pin(page, PIN)
    shows(page, "Tourbillon")

    def reach(name: str, limit: int = 40) -> bool:
        for _ in range(limit):
            page.keyboard.press("Tab")
            focused = page.evaluate(
                "document.activeElement?.getAttribute('aria-label') || document.activeElement?.innerText || ''"
            )
            if focused.strip().split("\n")[0] == name:
                return True
        return False

    check(reach("Tourbillon"), "Tab reaches a planet")
    outline = page.evaluate("getComputedStyle(document.activeElement).outlineStyle")
    check(outline not in ("none", ""), "the focus is visible")
    page.keyboard.press("Enter")
    check(reach("Remove this planet", limit=4), "picking a planet leads straight to its tools")
    page.keyboard.press("Enter")
    first = page.evaluate("document.activeElement?.innerText")
    check(first == "Cancel", f"the question starts on the safe answer ({first})")
    page.keyboard.press("Tab")
    page.keyboard.press("Enter")
    check(shows(page, "Removed “Tourbillon”"), "a planet can be removed without a mouse")
    desk.close("keyboard")


def zoomed(browser: Browser, room: Room) -> None:
    print("\n200 % zoom")
    desk = Desk(browser, room)
    # A browser at 200 % on a 1280 x 800 screen lays the page out in half of it.
    desk.page.set_viewport_size({"width": 640, "height": 400})
    page = desk.open()

    def fits(where: str) -> None:
        wide = page.evaluate(
            """() => [...document.querySelectorAll('button, h1, h2, p, img')]
                .filter((item) => item.checkVisibility())
                .filter((item) => { const box = item.getBoundingClientRect();
                  return box.left < -1 || box.right > innerWidth + 1; })
                .map((item) => item.innerText || item.alt || item.className)"""
        )
        sideways = page.evaluate("document.documentElement.scrollWidth > innerWidth + 1")
        check(not wide and not sideways, f"{where}: nothing is cut off sideways ({wide[:3]})")

    shows(page, "Type your PIN")
    fits("the PIN screen")
    type_pin(page, PIN)
    shows(page, "Pois-Pois")
    fits("the planets")
    page.get_by_role("button", name="Pois-Pois").click()
    check(
        page.get_by_role("heading", name="Pois-Pois").is_visible()
        and page.evaluate("document.querySelector('.chosen').getBoundingClientRect().top < 40"),
        "picking a planet brings its tools into view",
    )
    button(page, "Remove this planet").click()
    fits("the question")
    page.keyboard.press("Escape")
    small = page.evaluate(
        """() => [...document.querySelectorAll('button')]
            .filter((item) => item.checkVisibility())
            .filter((item) => item.getBoundingClientRect().height < 47.5)
            .map((item) => item.innerText || item.getAttribute('aria-label'))"""
    )
    check(not small, f"every button is at least 48 pixels high ({small})")
    for tab, there in (("Sky", "Theme"), ("Health", "Room health"), ("Tablets", "Room tablets")):
        button(page, tab).click()
        shows(page, there)
        page.wait_for_timeout(300)
        fits(f"the {tab.lower()} tab")
    desk.close("zoom")


def one_picture_on_both_screens(browser: Browser, room: Room) -> None:
    print("\nthe wall shows this screen too")
    desk = Desk(browser, room, two_screens=False)
    page = desk.open()
    warning = "The wall may be showing this screen too"
    check(shows(page, warning), "one picture for both screens is noticed")
    check(not private_things(page, ["Pois-Pois"]), "nothing private is shown meanwhile")

    page.evaluate("window.kgTwoScreens = true")
    check(shows(page, "Type your PIN"), "the page goes on once the screens are extended")
    type_pin(page, PIN)
    shows(page, "Pois-Pois")
    page.evaluate("window.kgTwoScreens = false")
    check(shows(page, warning), "going back to one picture is noticed on an open page")
    check(not private_things(page, ["Pois-Pois"]), "the names and pictures are gone at once")

    button(page, "No projector is connected").click()
    check(shows(page, "Pois-Pois"), "without a projector the page can be used on one screen")
    desk.close("one picture")

    skip = Desk(browser, room, two_screens=False)
    page = skip.open()
    check(shows(page, warning), "the notice is there for Skip as well")
    button(page, "Skip").click()
    check(shows(page, "Type your PIN"), "Skip opens the manager page on one screen")
    skip.close("skip")


def locking(browser: Browser, room: Room) -> None:
    print("\nlock")
    desk = Desk(browser, room)
    desk.page.clock.install()
    page = desk.open()
    shows(page, "Type your PIN")
    type_pin(page, PIN)
    shows(page, "Pois-Pois")

    button(page, "Lock").click()
    check(shows(page, "Type your PIN"), "the lock button locks")
    check(not private_things(page, ["Pois-Pois"]), "a locked page holds no name and no picture")
    page.reload()
    check(shows(page, "Type your PIN"), "a reload does not open it")

    type_pin(page, PIN)
    shows(page, "Pois-Pois")
    page.clock.run_for(9 * 60 * 1000)
    check(page.get_by_text("Pois-Pois").first.is_visible(), "after nine minutes it is still open")
    # The clock below jumps, so the server's answer has to come first.
    with page.expect_response("**/api/manager-page/activity"):
        page.mouse.click(600, 20)
    page.wait_for_timeout(200)
    page.clock.run_for(9 * 60 * 1000)
    check(page.get_by_text("Pois-Pois").first.is_visible(), "using it starts the ten minutes again")
    page.clock.run_for(61 * 1000)
    check(shows(page, "Type your PIN"), "after ten minutes without use it locks by itself")
    check(not private_things(page, ["Pois-Pois"]), "and shows no name and no picture")
    refused = page.evaluate("fetch('/api/admin/room-health').then((answer) => answer.status)")
    check(refused == 403, f"the server locked it too ({refused})")

    type_pin(page, PIN)
    shows(page, "Pois-Pois")
    page.goto(f"{room.base}/static/favicon.svg")
    page.go_back(wait_until="commit")
    first_look = page.evaluate("document.body?.innerText ?? ''")
    check("Pois-Pois" not in first_look, "the Back button does not bring the names back by itself")

    # A computer that slept: the time of day moved on, the page's timers did not.
    shows(page, "Pois-Pois")
    page.evaluate("Date.now = ((now) => () => now + 11 * 60 * 1000)(Date.now())")
    page.clock.run_for(5_000)
    check(shows(page, "Type your PIN"), "a computer that slept too long wakes up locked")
    desk.close("lock")


def wrong_pins(browser: Browser, room: Room) -> None:
    print("\nwrong PINs")
    desk = Desk(browser, room)
    platform = "linux"

    def on_that_computer(route: Route) -> None:
        answer = route.fetch()
        route.fulfill(response=answer, json={**answer.json(), "platform": platform})

    desk.page.route("**/api/manager-page/status", on_that_computer)
    page = desk.open()
    shows(page, "Type your PIN")
    type_pin(page, OTHER_PIN)
    check(shows(page, "This is not the right PIN. Tries left: 4."), "a wrong PIN says what is left")
    for left in (3, 2, 1):
        type_pin(page, OTHER_PIN)
        shows(page, f"This is not the right PIN. Tries left: {left}.")
    type_pin(page, OTHER_PIN)
    check(shows(page, "Wait a little"), "the fifth wrong PIN makes the page wait")
    left = page.get_by_text(re.compile(r"Try again in \d:\d\d")).first
    check(left.is_visible(), "the page says how long")
    page.reload()
    check(shows(page, "Wait a little"), "a reload does not end the wait")
    check(button(page, "1").count() == 0, "nobody can type meanwhile")
    check(
        page.get_by_text("scripts/reset_manager_pin.sh").is_visible(),
        "the page says what to do about a forgotten PIN",
    )
    platform = "windows"
    page.reload()
    sentence = "Forgot the PIN? Open the Start menu and choose Forget the manager PIN."
    check(shows(page, sentence), "on Windows it names the entry of the Start menu")
    check(
        page.get_by_text("scripts/reset_manager_pin.sh").count() == 0,
        "and no line for Ubuntu",
    )
    desk.close("wrong PINs")


def main() -> int:
    with Room() as room, sync_playwright() as playwright:
        browser = playwright.chromium.launch(executable_path=chromium_executable())
        for scenario in (
            first_use,
            planets,
            sky,
            calendar,
            today_only,
            health,
            new_tablet,
            tablets,
            joins_by_itself,
            language,
            keyboard_only,
            zoomed,
            one_picture_on_both_screens,
            locking,
            wrong_pins,
        ):
            scenario(browser, room)
        browser.close()
    if FAILURES:
        print(f"\n{len(FAILURES)} check(s) failed:")
        for failure in FAILURES:
            print(f"  - {failure}")
        return 1
    print("\nThe manager page works.")
    return 0


if __name__ == "__main__":
    sys.exit(main())

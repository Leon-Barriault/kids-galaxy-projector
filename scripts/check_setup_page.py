#!/usr/bin/env python3
"""The setup page of the room computer, used by the adult who links the first tablet.

The room is the one of check_manager_page.py: a server that checks every role, the
program that signs the cards, and a real browser on the same computer.
"""

from __future__ import annotations

import json
import os
import re
import subprocess

from _projector_deps import require as _require_projector_dependencies

_require_projector_dependencies()

import httpx
from playwright.sync_api import Browser, Page, expect, sync_playwright

from check_manager_page import Desk, Phone, Room, button, shows, write_apk
from check_projector import FAILURES, REPO_ROOT, check, chromium_executable

TITLE = "Set up this Kids Galaxy room"


def run_the_setup_command(room: Room) -> str:
    """What the adult types in Ubuntu. It answers with the setup code."""
    answer = subprocess.run(
        ["bash", str(REPO_ROOT / "scripts" / "enroll_tablet.sh"), "--role", "manager"],
        env={**os.environ, "STATE_DIR": str(room.state)},
        check=True,
        capture_output=True,
        text=True,
    ).stdout
    return re.search(r"setup code on that page: (\w+)", answer)[1]


def open_the_steps(page: Page, choice: str) -> bool:
    """Press one of the large buttons. The server looks at the setup code first."""
    with page.expect_response("**/api/setup/apps") as answer:
        page.get_by_role("button", name=choice).click()
    if answer.value.ok:
        # The card underneath has a button Back too.
        expect(page.locator(".steps")).to_be_visible(timeout=5_000)
    return answer.value.ok


def ask_for_a_code(page: Page) -> str:
    """The last step: what the app itself scans."""
    with page.expect_response("**/api/setup/enroll-tokens") as answer:
        page.get_by_role("button", name="Show the code").last.click()
    return answer.value.json()["token"]


def square(page: Page):
    return page.get_by_role("img", name="QR code that links one tablet")


def card(page: Page, name: str) -> bool:
    """Which of the five cards is open."""
    try:
        expect(page.get_by_role("heading", name=name, exact=True)).to_be_visible(timeout=5_000)
    except AssertionError:
        return False
    return True


def go_on(page: Page, name: str) -> None:
    button(page, "Continue").click()
    check(card(page, name), f"then comes {name}")


def language_and_room(browser: Browser, room: Room) -> None:
    print("\nlanguage and room")
    desk = Desk(browser, room)
    desk.url = f"{room.base}/setup"
    page = desk.open()
    check(shows(page, TITLE), "the page says what it is for")
    check(card(page, "Language and room"), "it starts with the language and the room")

    zone = page.get_by_label("Time zone")
    zone.focus()
    page.evaluate(
        """
        () => {
          const list = document.getElementById('setup-timezone');
          window.kgListClosed = 0;
          new MutationObserver((changes) => {
            for (const { removedNodes } of changes) {
              if ([...removedNodes].some((node) => node.contains(list))) window.kgListClosed += 1;
            }
          }).observe(document.getElementById('page'), { childList: true, subtree: true });
        }
        """
    )
    page.wait_for_timeout(4_500)
    check(
        page.evaluate("window.kgListClosed") == 0
        and page.evaluate("document.activeElement.id") == "setup-timezone",
        "an open list stays open while the page asks the server again",
    )

    page.get_by_role("button", name="Français").click()
    expect(page.locator("html")).to_have_attribute("lang", "fr")
    page.wait_for_timeout(2_500)
    check(
        page.locator("html").get_attribute("lang") == "fr",
        "an unsaved French choice stays after the page asks the server again",
    )
    page.get_by_role("button", name="English").click()
    expect(page.locator("html")).to_have_attribute("lang", "en")

    page.get_by_label("Name of the room").fill("Salle des Lucioles")
    province = page.get_by_label("Province")
    zone.select_option("America/Edmonton")
    check(province.input_value() == "ca-ab", "the province goes along with the time zone")
    province.select_option(label="Ontario")
    zone.select_option("America/Halifax")
    check(province.input_value() == "ca-on", "a province chosen by hand stays")
    page.route(
        "**/api/setup/wizard",
        lambda route: (
            route.fulfill(status=503, body="{}")
            if route.request.method == "POST"
            else route.continue_()
        ),
    )
    button(page, "Continue").click()
    check(
        shows(page, "The choices could not be saved. Try again."), "a failed save is explained"
    )
    page.wait_for_timeout(2_500)
    check(
        page.get_by_label("Name of the room").input_value() == "Salle des Lucioles"
        and (zone.input_value(), province.input_value()) == ("America/Halifax", "ca-on"),
        "and what was typed is still there",
    )
    page.unroute("**/api/setup/wizard")
    # The browser itself reports the answer that this check refused on purpose.
    desk.problems = [problem for problem in desk.problems if "503" not in problem]

    go_on(page, "Network and safety")
    name = httpx.get(f"{room.base}/api/galaxy", timeout=10).json()["name"]
    check(name == "Salle des Lucioles", f"a tablet sees the new name of the room ({name})")
    check(room.settings()["region"] == "ca-on", "the wall shows the holidays of that province")
    desk.close("language and room")


def network_and_safety(browser: Browser, room: Room) -> None:
    print("\nnetwork and safety")
    desk = Desk(browser, room)
    desk.url = f"{room.base}/setup"
    page = desk.open()
    check(card(page, "Network and safety"), "the page opens where the adult left it")
    check(
        page.get_by_text(re.compile(r"The room cards are in date until \w+ \d+, 20\d\d\.")).is_visible(),
        "a date is written as people say it",
    )
    home = page.locator("button.kind", has_text="Home Wi-Fi")
    home.click()
    page.wait_for_timeout(2_500)
    check(
        home.get_attribute("aria-pressed") == "true",
        "Home Wi-Fi stays chosen after the page asks the server again",
    )
    go_on(page, "Manager tablet")
    page.locator(".setup-steps button", has_text="Language and room").click()
    check(card(page, "Language and room"), "a step that was passed can be opened again")
    go_on(page, "Network and safety")
    check(home.get_attribute("aria-pressed") == "true", "and nothing was forgotten")
    go_on(page, "Manager tablet")
    desk.close("network and safety")


def first_tablet(browser: Browser, room: Room) -> None:
    print("\nthe first tablet")
    desk = Desk(browser, room)
    desk.url = f"{room.base}/setup"
    page = desk.open()
    check(card(page, "Manager tablet"), "the manager tablet comes before the others")
    check(open_the_steps(page, "Link the manager tablet"), "one press opens the three steps")
    check(
        page.get_by_label("Wi-Fi name").input_value() == "",
        "a home is not asked to join the Wi-Fi of a travel router",
    )
    write_apk(room.apps / "manager-release.apk", "com.kidsgalaxy.manager")
    check(shows(page, "Version 1.2.0 · 1 MB"), "the app can be shared before any tablet is linked")
    with page.expect_response("**/api/setup/apps/manager/link") as shared:
        button(page, "Share the app").click()
    phone = Phone(browser, room, shared.value.json()["url"])
    check(phone.download()[0] == "kids-galaxy-manager.apk", "the first tablet gets its app")
    phone.close()
    tops = {round(step.bounding_box()["y"]) for step in page.locator(".steps .step").all()}
    check(len(tops) == 1, "the three steps stand side by side")

    token = ask_for_a_code(page)
    expect(square(page)).to_be_visible()
    check(square(page).bounding_box()["width"] >= 230, "the square is large enough to scan")
    minutes = page.get_by_text(re.compile(r"This code expires in \d+:\d\d"))
    check(minutes.is_visible(), "the time left is counted down")
    button(page, "Switch between English and French").click()
    check(
        page.get_by_role("img", name="Code QR qui associe une tablette").is_visible(),
        "the square stays when the language changes",
    )
    button(page, "Basculer entre l’anglais et le français").click()

    room.link_a_tablet(token)
    check(shows(page, "The tablet is linked."), "the page notices the new tablet")
    check(square(page).count() == 0, "the used square is gone")
    check(
        button(page, "Link the manager tablet").count() == 0,
        "a second manager is added by the first one",
    )
    page.reload()
    go_on(page, "Kid tablets")
    check(
        open_the_steps(page, "Link a kid tablet"),
        "a page that is loaded again still knows its setup code",
    )
    button(page, "Back").click()
    go_on(page, "Almost ready")
    with page.expect_popup() as wall:
        page.get_by_role("link", name="Open the projector wall").click()
    check(wall.value.url == f"{room.base}/", "the wall opens beside this page")
    check(
        shows(page, "The wall is connected", timeout=15_000), "and the page sees that it is open"
    )
    wall.value.close()
    page.get_by_role("link", name="Open the manager page").click()
    check(shows(page, "Choose a PIN"), "the manager page is one press away")
    desk.close("the first tablet")


def a_later_tablet(browser: Browser, room: Room) -> None:
    """Months later, in another tab. Pairing has closed, and a manager tablet is linked."""
    print("\na later tablet")
    close_pairing(room)
    desk = Desk(browser, room)
    desk.url = f"{room.base}/setup"
    page = desk.open()
    check(page.get_by_role("textbox").count() == 0, "a closed page offers nothing to type")
    page.locator(".setup-steps button", has_text="Kid tablets").click()
    check(
        shows(page, "bash scripts/enroll_tablet.sh --role manager"),
        "it shows the manager page and the line to run",
    )
    page.locator(".setup-steps button", has_text="Ready").click()

    code = run_the_setup_command(room)
    field = page.get_by_label("Type the setup code that Ubuntu shows")
    expect(field).to_be_visible(timeout=5_000)
    check(field.is_visible(), "it asks for the code by itself after the command")
    field.fill("WRONGCOD")
    check(not open_the_steps(page, "For children who draw planets"), "a wrong code opens nothing")
    check(
        shows(page, "This is not the setup code. Look at the last lines in Ubuntu."),
        "a wrong code is explained",
    )
    check(square(page).count() == 0, "and shows no square")
    field.fill(code.lower())
    check(open_the_steps(page, "For children who draw planets"), "the right one opens the steps")
    close_pairing(room)
    check(
        shows(page, "Pairing closed after 15 minutes. Open it again to link another tablet."),
        "a page that was left open says why its codes are gone",
    )
    desk.close("a later tablet")


def close_pairing(room: Room) -> None:
    """Fifteen minutes later."""
    state = room.state / "enrollment.json"
    stored = json.loads(state.read_text(encoding="utf-8"))
    state.write_text(json.dumps({**stored, "setup_unlocked_until": 0}), encoding="utf-8")


def wide_layout(browser: Browser, room: Room) -> None:
    print("\nwide setup layout")
    artifacts = REPO_ROOT / "artifacts"
    artifacts.mkdir(exist_ok=True)
    # The first is the window that Windows opens for this page.
    for width, height in ((964, 721), (1366, 900), (1920, 900), (2560, 900)):
        context = browser.new_context(
            viewport={"width": width, "height": height}, locale="en-CA"
        )
        context.add_init_script(
            """
            Object.defineProperty(Object.getPrototypeOf(window.screen), 'isExtended', {
              configurable: true, get: () => true });
            """
        )
        page = context.new_page()
        page.goto(f"{room.base}/setup")
        expect(page.get_by_text(TITLE, exact=True)).to_be_visible(timeout=8_000)
        steps = page.locator(".setup-side").bounding_box()
        card = page.locator(".setup-card").bounding_box()
        check(steps is not None and card is not None, f"{width}: the steps and the card are there")
        if steps and card:
            check(
                steps["x"] + steps["width"] < card["x"] and abs(steps["y"] - card["y"]) < 48,
                f"{width}: the steps stand beside the card",
            )
            middle = abs((steps["x"] + card["x"] + card["width"]) / 2 - width / 2)
            check(middle < width * 0.12, f"{width}: the two are centred ({middle:.0f}px off)")
        on = page.locator(".setup-nav .main").bounding_box()
        check(
            on is not None and on["y"] + on["height"] <= height,
            f"{width}: the button that goes on is in sight",
        )
        page.screenshot(path=str(artifacts / f"setup-after-{width}.png"), full_page=True)
        context.close()
    print("wrote setup layout screenshots")


def french_room(browser: Browser) -> None:
    print("\nfrench room language")
    room = Room()
    config = room.root / "config"
    config.mkdir()
    (config / "ui-language.txt").write_text("french", encoding="utf-8")
    with room:
        desk = Desk(browser, room)
        desk.url = f"{room.base}/setup"
        page = desk.open()
        check(
            shows(page, "Préparer cette salle Kids Galaxy"),
            "a French room opens the wizard in French even when the browser is English",
        )
        desk.close("french room")


def skip_one_screen(browser: Browser, room: Room) -> None:
    print("\nskip the one-screen notice")
    desk = Desk(browser, room, two_screens=False)
    desk.url = f"{room.base}/setup"
    page = desk.open()
    check(shows(page, "The wall may be showing this screen too"), "the notice is there")
    button(page, "Skip").click()
    check(shows(page, TITLE), "Skip opens the setup page")
    desk.close("skip")


def one_screen(browser: Browser, room: Room) -> None:
    print("\none screen for everything")
    desk = Desk(browser, room, two_screens=False)
    desk.url = f"{room.base}/setup"
    page = desk.open()
    check(
        shows(page, "The wall may be showing this screen too"),
        "nothing to scan while the wall may show the same picture",
    )
    check(not page.get_by_text(TITLE, exact=True).is_visible(), "the page itself is not there")
    button(page, "No projector is connected").click()
    check(shows(page, TITLE), "it opens once the adult says that no projector is connected")
    desk.close("one screen")


def main() -> int:
    with Room() as room, sync_playwright() as playwright:
        browser = playwright.chromium.launch(executable_path=chromium_executable())
        wide_layout(browser, room)
        language_and_room(browser, room)
        network_and_safety(browser, room)
        first_tablet(browser, room)
        a_later_tablet(browser, room)
        one_screen(browser, room)
        skip_one_screen(browser, room)
        french_room(browser)
        browser.close()

    if FAILURES:
        print(f"\n{len(FAILURES)} setup page check(s) FAILED")
        return 1
    print("\nThe first tablet can be linked.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

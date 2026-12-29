#!/usr/bin/env python3
"""The setup page of the room computer, used by the adult who links the first tablet.

The room is the one of check_manager_page.py: a server that checks every role, the
program that signs the cards, and a real browser on the same computer.
"""

from __future__ import annotations

import os
import re
import subprocess

from _projector_deps import require as _require_projector_dependencies

_require_projector_dependencies()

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


def open_the_steps(page: Page, tablet: str) -> bool:
    """Press one of the large buttons. The server looks at the setup code first."""
    with page.expect_response("**/api/setup/apps") as answer:
        page.get_by_role("button", name=tablet).click()
    return answer.value.ok


def ask_for_a_code(page: Page) -> str:
    """The last step: what the app itself scans."""
    with page.expect_response("**/api/setup/enroll-tokens") as answer:
        page.get_by_role("button", name="Show the code").last.click()
    return answer.value.json()["token"]


def square(page: Page):
    return page.get_by_role("img", name="QR code that links one tablet")


def walk_to_manager_step(page: Page) -> None:
    check(shows(page, TITLE), "the page says what it is for")
    check(shows(page, "Name of the system"), "the wizard starts with language and the room")
    button(page, "Continue").click()
    expect(
        page.get_by_text("Check that tablets can find this computer on the room network.")
    ).to_be_visible(timeout=5_000)
    check(
        shows(page, "Check that tablets can find this computer on the room network."),
        "the network step follows",
    )
    button(page, "Continue").click()
    expect(
        page.get_by_text(
            "Link the manager tablet with the square, or type the address on that tablet."
        )
    ).to_be_visible(timeout=5_000)
    check(
        shows(page, "Link the manager tablet with the square, or type the address on that tablet."),
        "the manager tablet step follows",
    )


def first_tablet(browser: Browser, room: Room) -> None:
    print("\nthe first tablet")
    desk = Desk(browser, room)
    desk.url = f"{room.base}/setup"
    page = desk.open()
    walk_to_manager_step(page)
    check(
        shows(page, "bash scripts/enroll_tablet.sh --role manager"),
        "a closed page shows the line to run",
    )
    check(page.get_by_role("textbox").count() == 0, "and offers nothing else")

    code = run_the_setup_command(room)
    field = page.get_by_label("Type the setup code that Ubuntu shows")
    expect(field).to_be_visible(timeout=5_000)
    check(field.is_visible(), "it opens by itself after the command")
    field.fill("WRONGCOD")
    check(not open_the_steps(page, "Manager tablet"), "a wrong code opens nothing")
    check(
        shows(page, "This is not the setup code. Look at the last lines in Ubuntu."),
        "a wrong code is explained",
    )
    check(square(page).count() == 0, "and shows no square")

    field.fill(code.lower())
    check(open_the_steps(page, "Manager tablet"), "the right one opens the steps")
    write_apk(room.apps / "manager-release.apk", "com.kidsgalaxy.manager")
    check(shows(page, "Version 1.2.0 · 1 MB"), "the app can be shared before any tablet is linked")
    with page.expect_response("**/api/setup/apps/manager/link") as shared:
        button(page, "Share the app").click()
    phone = Phone(browser, room, shared.value.json()["url"])
    check(phone.download()[0] == "kids-galaxy-manager.apk", "the first tablet gets its app")
    phone.close()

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
        page.get_by_role("button", name="Manager tablet").count() == 0,
        "a second manager is added by the first one",
    )
    page.get_by_role("link", name="Open the manager page").click()
    check(shows(page, "Choose a PIN"), "the manager page is one press away")
    desk.close("the first tablet")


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
        first_tablet(browser, room)
        one_screen(browser, room)
        browser.close()

    if FAILURES:
        print(f"\n{len(FAILURES)} setup page check(s) FAILED")
        return 1
    print("\nThe first tablet can be linked.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

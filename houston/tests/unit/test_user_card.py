"""The printed day card shows what its guide says, and nothing of how the guide is written."""

import importlib.util
import re
from pathlib import Path

import pytest

SCRIPT = Path(__file__).resolve().parents[3] / "scripts" / "build_user_card.py"
_spec = importlib.util.spec_from_file_location("build_user_card", SCRIPT)
card = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(card)

GUIDE = """# Day card

Keep this page.

<!-- section: arrive -->

## Arrive

<!-- step: arrive-wifi -->

1. Join `Kids<Galaxy>`. You should see that name.

2. Wait.

<!-- fix: arrive -->

> **If this does not work**
>
> Paste `bash scripts/setup_room.sh`.

<!-- section: first-checks -->

## First time

- [ ] Restart the tablet. You should see the app.
"""


def test_a_step_keeps_its_number_and_shows_its_result_apart():
    body = card.markdown_to_html(GUIDE)
    assert (
        "<ol>\n<li>Join <code>Kids&lt;Galaxy&gt;</code>."
        '<span class="result">You should see that name.</span></li>\n<li>Wait.</li>\n</ol>'
    ) in body


def test_a_result_is_known_in_french_too():
    step = card.step_to_html("Collez la ligne. Vous ne devriez voir aucune erreur.")
    assert step.endswith('<span class="result">Vous ne devriez voir aucune erreur.</span>')


def test_a_check_has_a_box_to_tick():
    body = card.markdown_to_html(GUIDE)
    assert '<ul class="checks">\n<li>Restart the tablet.' in body
    assert "[ ]" not in body


def test_the_help_after_the_steps_is_on_the_card():
    body = card.markdown_to_html(GUIDE)
    assert (
        "<aside><p><strong>If this does not work</strong></p>"
        "<p>Paste <code>bash scripts/setup_room.sh</code>.</p></aside>"
    ) in body


@pytest.mark.parametrize("locale", card.LOCALES)
def test_the_cards_in_the_guides_are_made_from_their_text(locale):
    folder = card.ROOT / "docs" / "user" / locale
    made = (folder / "quick-start.html").read_text(encoding="utf-8")
    assert made == card.document(locale), "run python3 scripts/build_user_card.py"
    text = re.sub(r"<style>.*?</style>", "", made, flags=re.DOTALL)
    assert not re.search(r"`|\*\*|\[ \]|&gt;", text)
    pdf = (folder / "quick-start.pdf").read_bytes()
    assert len(re.findall(rb"/Type\s*/Page\b", pdf)) == 1, "the card is one page"

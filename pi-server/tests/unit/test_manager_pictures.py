"""The Sky tab of the manager tablet shows the pictures of the manager page."""

from __future__ import annotations

from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[3]
PAGE = ROOT / "pi-server" / "static" / "manager"
TABLET = ROOT / "android" / "manager" / "src" / "main" / "res" / "drawable-nodpi"


@pytest.mark.parametrize("kind", ["theme", "look"])
def test_the_page_and_the_tablet_show_the_same_pictures(kind: str) -> None:
    on_page = {
        f"{kind}_{picture.stem.replace('-', '_')}": picture.read_bytes()
        for picture in (PAGE / f"{kind}s").glob("*.webp")
    }
    on_tablet = {picture.stem: picture.read_bytes() for picture in TABLET.glob(f"{kind}_*.webp")}

    assert on_page
    assert on_page == on_tablet, "run scripts/capture_manager_pictures.py and commit both"

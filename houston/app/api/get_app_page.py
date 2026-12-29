"""The page that a phone or a tablet opens to get its app.

Everything is in one answer: letters, pictures, look and script. The plain door of
the room lets nothing else through, and a phone without Internet has nothing else.
"""

from __future__ import annotations

import base64
import hashlib
from functools import lru_cache
from html import escape
from pathlib import Path
from string import Template

from fastapi.responses import HTMLResponse

from app.domain.app_sharing import DownloadLink, download_name
from app.i18n.catalog import render

STATIC = Path(__file__).resolve().parents[2] / "static"
PARTS = STATIC / "get"
MEGABYTE = 1_000_000


def app_page(link: DownloadLink, seconds_left: int, code: str, language: str) -> HTMLResponse:
    """The download button, the next steps, and the time the link has left."""

    def say(key: str, **facts: object) -> str:
        return escape(render(language, f"get_app_{key}", **facts))

    minutes = -(-seconds_left // 60)
    megabytes = max(1, round(link.app.size / MEGABYTE))
    name = download_name(link.role)
    title = say(f"title_{link.role}")
    content = _part("open.html").substitute(
        seconds=seconds_left,
        minutes=say("minutes", minutes="{minutes}"),
        last_minute=say("last_minute"),
        planet=_picture(PARTS / "planet.webp"),
        title=title,
        link=f"/get/{escape(code)}/{name}",
        file_name=name,
        button=say("button"),
        facts=say("facts", version=link.app.version_name, size=megabytes),
        step_open=say("step_open"),
        step_allow=say("step_allow"),
        step_link=say(f"step_link_{link.role}"),
        closing=say("minutes", minutes=minutes) if minutes > 1 else say("last_minute"),
    )
    notes = _note("closed", language, hidden=True) + _note("apple", language, hidden=True)
    return _page(language, title, content + notes)


def note_page(name: str, language: str, status_code: int = 200) -> HTMLResponse:
    """One sentence instead of the app: ``closed`` or ``apple``."""
    title = escape(render(language, f"get_app_{name}_title"))
    return _page(language, title, _note(name, language), status_code)


def _note(name: str, language: str, *, hidden: bool = False) -> str:
    return _part("note.html").substitute(
        name=name,
        hidden=" hidden" if hidden else "",
        moon=_picture(PARTS / "moon.webp"),
        title=escape(render(language, f"get_app_{name}_title")),
        why=escape(render(language, f"get_app_{name}_why")),
    )


def _page(language: str, title: str, content: str, status_code: int = 200) -> HTMLResponse:
    style, script = _style(), (PARTS / "page.js").read_text(encoding="utf-8")
    policy = "; ".join(
        [
            "default-src 'none'",
            f"style-src '{_fingerprint(style)}'",
            f"script-src '{_fingerprint(script)}'",
            "img-src data:",
            "font-src data:",
            "base-uri 'none'",
            "form-action 'none'",
            "frame-ancestors 'none'",
        ]
    )
    return HTMLResponse(
        _part("page.html").substitute(
            language=language, title=title, style=style, content=content, script=script
        ),
        status_code=status_code,
        headers={"Cache-Control": "no-store", "Content-Security-Policy": policy},
    )


@lru_cache(maxsize=1)
def _style() -> str:
    return _part("page.css").substitute(
        baloo=_data(STATIC / "fonts" / "baloo-2.woff2", "font/woff2"),
        nunito=_data(STATIC / "fonts" / "nunito.woff2", "font/woff2"),
        sky=_picture(PARTS / "sky.webp"),
    )


@lru_cache(maxsize=8)
def _part(name: str) -> Template:
    return Template((PARTS / name).read_text(encoding="utf-8"))


def _picture(path: Path) -> str:
    return _data(path, "image/webp")


@lru_cache(maxsize=8)
def _data(path: Path, kind: str) -> str:
    return f"data:{kind};base64,{base64.b64encode(path.read_bytes()).decode('ascii')}"


def _fingerprint(text: str) -> str:
    """The browser runs this text and no other."""
    return f"sha256-{base64.b64encode(hashlib.sha256(text.encode()).digest()).decode('ascii')}"

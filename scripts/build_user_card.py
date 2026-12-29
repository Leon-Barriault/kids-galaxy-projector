#!/usr/bin/env python3
"""Build a one-page printable quick-start card from the parent guide.

Run from the repository root:

    python3 scripts/build_user_card.py

The Markdown stays the source. This writes an HTML file beside it and, when
Chrome is installed, a PDF of that same page.
"""

from __future__ import annotations

import html
import re
import shutil
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
STYLE = Path(__file__).with_name("user_card.css")
LOCALES = ("en", "fr")
TITLES = {"en": "Kids Galaxy quick start", "fr": "Démarrage rapide Kids Galaxy"}
LANGUAGES = {"en": "en", "fr": "fr-CA"}

MARKER = re.compile(r"<!--.*?-->\n?", re.DOTALL)
HEADING = re.compile(r"#{1,3} (.+)")
NUMBERED = re.compile(r"\d+\. (.+)")
TO_TICK = re.compile(r"- \[ \] (.+)")
#: Every step of the guides ends with what the adult sees when it worked.
RESULT = re.compile(r" (?=You should (?:\w+ )?see |Vous (?:ne )?devriez )")

CHROME_CANDIDATES = (
    "google-chrome",
    "google-chrome-stable",
    "chromium",
    "chromium-browser",
)

PLANET = (
    '<svg viewBox="0 0 32 32" aria-hidden="true"><circle cx="16" cy="16" r="10.5" fill="#ffb93f"/>'
    '<ellipse cx="16" cy="16" rx="15" ry="4.6" fill="none" stroke="#17214f" stroke-width="2" '
    'transform="rotate(-20 16 16)"/></svg>'
)


def inline(text: str) -> str:
    """Bold words and things to type, as the guide marks them."""
    escaped = html.escape(text, quote=False)
    escaped = escaped.replace("Wi-Fi", '<span class="whole">Wi-Fi</span>')
    escaped = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", escaped)
    return re.sub(r"`(.+?)`", r"<code>\1</code>", escaped)


def step_to_html(text: str) -> str:
    """What to do, and under it what one should see."""
    action, *result = RESULT.split(text, maxsplit=1)
    seen = "".join(f'<span class="result">{inline(line)}</span>' for line in result)
    return inline(action) + seen


def _list(tag: str, items: list[str]) -> str:
    rows = "\n".join(f"<li>{step_to_html(item)}</li>" for item in items)
    return f"<{tag}>\n{rows}\n</{tag.split()[0]}>"


def _blocks(lines: list[str]) -> list[str]:
    """The paragraphs, lists and the help of one section, in their order."""
    blocks: list[str] = []
    kinds = ((NUMBERED, "ol"), (TO_TICK, 'ul class="checks"'))
    open_list: tuple[str, list[str]] | None = None
    help_lines: list[str] = []

    def close_list() -> None:
        nonlocal open_list
        if open_list:
            blocks.append(_list(*open_list))
        open_list = None

    for line in lines:
        if line.startswith(">"):
            help_lines.append(line.lstrip("> "))
            continue
        for pattern, tag in kinds:
            if item := pattern.fullmatch(line):
                if not open_list or open_list[0] != tag:
                    close_list()
                    open_list = (tag, [])
                open_list[1].append(item[1])
                break
        else:
            close_list()
            blocks.append(f"<p>{inline(line)}</p>")
    close_list()
    if help_lines:
        words = "".join(f"<p>{inline(line)}</p>" for line in help_lines if line)
        blocks.append(f"<aside>{words}</aside>")
    return blocks


def markdown_to_html(source: str) -> str:
    """The title and its sentence on top, then one block for each section."""
    lines = [line.rstrip() for line in MARKER.sub("", source).splitlines() if line.strip()]
    sections: list[tuple[str, list[str]]] = []
    for line in lines:
        if heading := HEADING.fullmatch(line):
            sections.append((heading[1], []))
        else:
            sections[-1][1].append(line)
    (title, intro), *rest = sections
    parts = [
        f"<header>{PLANET}<div><h1>{inline(title)}</h1>",
        *_blocks(intro),
        "</div></header>",
        "<main>",
    ]
    for name, content in rest:
        blocks = _blocks(content)
        has_boxes = any('class="checks"' in block for block in blocks)
        parts += [
            '<section class="wide">' if has_boxes else "<section>",
            f"<h2>{inline(name)}</h2>",
            *blocks,
            "</section>",
        ]
    return "\n".join([*parts, "</main>"])


def document(locale: str) -> str:
    source = (ROOT / "docs" / "user" / locale / "quick-start.md").read_text(encoding="utf-8")
    return f"""<!DOCTYPE html>
<html lang="{LANGUAGES[locale]}">
<head>
<meta charset="utf-8" />
<title>{html.escape(TITLES[locale])}</title>
<style>
{STYLE.read_text(encoding="utf-8")}</style>
</head>
<body>
{markdown_to_html(source)}
</body>
</html>
"""


def chrome_bin() -> str | None:
    for name in CHROME_CANDIDATES:
        found = shutil.which(name)
        if found:
            return found
    bundled = Path("/opt/google/chrome/chrome")
    if bundled.is_file():
        return str(bundled)
    return None


def write_locale(locale: str) -> None:
    folder = ROOT / "docs" / "user" / locale
    html_path = folder / "quick-start.html"
    pdf_path = folder / "quick-start.pdf"
    html_path.write_text(document(locale), encoding="utf-8")
    browser = chrome_bin()
    if browser is None:
        print(f"Wrote {html_path}. Chrome is not installed, so no PDF was made.")
        return
    process = subprocess.Popen(
        [
            browser,
            "--headless=new",
            "--disable-gpu",
            "--no-sandbox",
            "--disable-dev-shm-usage",
            "--no-pdf-header-footer",
            f"--print-to-pdf={pdf_path}",
            html_path.as_uri(),
        ],
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )
    try:
        process.wait(timeout=20)
    except subprocess.TimeoutExpired:
        process.kill()
        process.wait(timeout=5)
    if not pdf_path.is_file() or not pdf_path.read_bytes().rstrip().endswith(b"%%EOF"):
        raise SystemExit(f"Chrome did not write a finished PDF at {pdf_path}")
    print(f"Wrote {pdf_path}")


def main() -> None:
    for locale in LOCALES:
        write_locale(locale)


if __name__ == "__main__":
    main()

"""The language chosen when the room was installed."""

from __future__ import annotations

from pathlib import Path

FILE_NAME = "ui-language.txt"


def read_ui_language(config_dir: Path) -> str | None:
    """Return ``en`` or ``fr`` from the installer's language file, if it is there."""
    path = Path(config_dir) / FILE_NAME
    try:
        raw = path.read_text(encoding="utf-8-sig").strip().lower()
    except OSError:
        return None
    if raw.startswith("fr"):
        return "fr"
    if raw.startswith("en"):
        return "en"
    return None


def write_ui_language(config_dir: Path, language: str) -> None:
    """Keep the installer's language file in step with the wizard."""
    folder = Path(config_dir)
    folder.mkdir(parents=True, exist_ok=True)
    value = "french" if str(language).strip().lower().startswith("fr") else "english"
    (folder / FILE_NAME).write_text(value, encoding="utf-8")


def page_language(saved: str | None, projector_language: str) -> str:
    """First-load language for the setup and manager pages."""
    if saved in {"en", "fr"}:
        return saved
    return "fr" if str(projector_language).strip().lower().startswith("fr") else "en"

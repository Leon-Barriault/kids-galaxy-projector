"""The installer language file decides the first page language."""

from app.infrastructure.ui_language import page_language, read_ui_language, write_ui_language


def test_french_and_english_files_are_read(tmp_path):
    write_ui_language(tmp_path, "fr")
    assert read_ui_language(tmp_path) == "fr"
    (tmp_path / "ui-language.txt").write_text("french", encoding="utf-8")
    assert read_ui_language(tmp_path) == "fr"
    (tmp_path / "ui-language.txt").write_text("english", encoding="utf-8")
    assert read_ui_language(tmp_path) == "en"


def test_a_missing_or_unknown_file_is_ignored(tmp_path):
    assert read_ui_language(tmp_path) is None
    (tmp_path / "ui-language.txt").write_text("de", encoding="utf-8")
    assert read_ui_language(tmp_path) is None


def test_the_saved_file_wins_over_the_projector_language():
    assert page_language("fr", "en") == "fr"
    assert page_language(None, "fr") == "fr"
    assert page_language(None, "en") == "en"

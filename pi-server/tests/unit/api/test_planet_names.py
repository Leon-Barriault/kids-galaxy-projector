"""Blank upload names follow the request locale."""

from unittest.mock import MagicMock

from app.api.planet_names import authored_or_default_planet_name


def _request(accept_language: str | None):
    request = MagicMock()
    request.headers = {}
    if accept_language is not None:
        request.headers["accept-language"] = accept_language
    return request


def test_blank_english_name_uses_the_english_catalog_default():
    assert authored_or_default_planet_name(_request(None), "") == "My Planet"
    assert authored_or_default_planet_name(_request("en"), "   ") == "My Planet"


def test_blank_french_name_uses_the_french_catalog_default():
    assert authored_or_default_planet_name(_request("fr-CA"), "") == "Ma planète"


def test_authored_name_is_preserved():
    assert authored_or_default_planet_name(_request("fr-CA"), "  Étoile  ") == "  Étoile  "

"""Localized fallback names for kid uploads."""

from fastapi import Request

from app.i18n.catalog import negotiate, render


def authored_or_default_planet_name(request: Request, raw_name: str | None) -> str:
    """Keep a child's typed name; otherwise use the catalog default for the locale."""
    cleaned = (raw_name or "").strip()
    if cleaned:
        return raw_name or cleaned
    return render(
        negotiate(request.headers.get("accept-language")),
        "default_planet_name",
    )

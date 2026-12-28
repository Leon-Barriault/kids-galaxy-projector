"""Pages that open only on the room computer, and nowhere else.

Being on loopback is not enough on its own. The browser there also visits other
sites, so a request counts as "from our page" only when the address bar shows
this computer and the browser says that the page itself is asking.
"""

from urllib.parse import urlsplit

from fastapi import HTTPException, Request

from app.api.auth import PROXY_HEADER, PROXY_MARKER
from app.config import Settings

OWN_NAMES = frozenset({"127.0.0.1", "localhost", "::1"})
OWN_PEERS = frozenset({"127.0.0.1", "::1"})
MANAGER_PAGE_COOKIE = "kids_galaxy_manager"
# Children type the planet names, so these pages run their own scripts and no others.
PAGE_POLICY = "; ".join(
    [
        "default-src 'none'",
        "script-src 'self'",
        "style-src 'self'",
        "img-src 'self' blob: data:",
        "font-src 'self'",
        "connect-src 'self'",
        "base-uri 'none'",
        "form-action 'none'",
        "frame-ancestors 'none'",
    ]
)


def on_this_computer(request: Request, settings: Settings) -> bool:
    if request.headers.get(PROXY_HEADER) == PROXY_MARKER:
        return False
    peer = request.client.host if request.client else ""
    if peer in OWN_PEERS or (settings.is_development and peer == "testclient"):
        return True
    # The bench runs behind Docker's bridge, which hides the caller. Its port is
    # published on loopback only, and nothing there needs a role anyway.
    return settings.insecure_dev and has_own_address(request)


def has_own_address(request: Request) -> bool:
    """Refuse a foreign name that points here (DNS rebinding)."""
    return urlsplit(f"//{request.headers.get('host', '')}").hostname in OWN_NAMES


def sent_by_own_page(request: Request) -> bool:
    if not has_own_address(request):
        return False
    site = request.headers.get("sec-fetch-site")
    if site is not None:
        # Not "same-site": that includes other programs on other ports.
        return site == "same-origin"
    origin = request.headers.get("origin")
    return origin is not None and urlsplit(origin).netloc == request.headers.get("host")


def require_this_computer(request: Request, settings: Settings) -> None:
    """Elsewhere the page does not exist, so nobody learns that there is one."""
    if not on_this_computer(request, settings):
        raise HTTPException(status_code=404, detail="Not found")

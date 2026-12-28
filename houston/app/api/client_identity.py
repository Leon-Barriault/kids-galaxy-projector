"""Identity used to key the upload cooldown."""

from fastapi import Request

from app.api.auth import AuthorizationPolicy


def client_key(request: Request, authorizer: AuthorizationPolicy | None = None) -> str:
    """
    The identity the upload cooldown is keyed on.

    Behind the mTLS gateway every tablet connects from the proxy's loopback
    address, so keying on the peer address alone collapses the whole classroom
    into one bucket: the first kid to send a planet locks out everyone else for
    the cooldown, and it reads as a mysterious intermittent failure rather than
    as rate limiting. When the gateway forwards a client certificate serial we
    key on that instead.

    The forwarded value is only believed when the request genuinely came from a
    trusted proxy host carrying the gateway marker, so a client cannot mint its
    own key to escape its cooldown. With no authorizer - or no gateway - this is
    the original peer-address behaviour.
    """
    peer = request.client.host if request.client else "unknown"
    if authorizer is not None:
        identity = authorizer.client_identity(request)
        if identity:
            return f"cert:{identity}"
    return peer

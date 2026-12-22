"""Central DomainError mapping stays aligned with the previous route handlers."""

from fastapi import FastAPI
from fastapi.testclient import TestClient

from app.api.http_errors import install_domain_error_handler, status_for
from app.domain.errors import DomainError, NotFoundError, RateLimitedError, ValidationError


def test_status_codes_match_the_historical_route_mapping():
    assert status_for(RateLimitedError()) == 429
    assert status_for(ValidationError()) == 400
    assert status_for(NotFoundError()) == 404
    assert status_for(DomainError()) == 500


def test_domain_error_handler_returns_localized_detail():
    app = FastAPI()
    install_domain_error_handler(app)

    @app.get("/boom")
    async def boom():
        raise NotFoundError()

    client = TestClient(app)
    english = client.get("/boom")
    french = client.get("/boom", headers={"Accept-Language": "fr-CA"})

    assert english.status_code == 404
    assert english.json() == {"detail": "Planet not found."}
    assert french.status_code == 404
    assert french.json() == {"detail": "Planète introuvable."}

from urllib.parse import parse_qs, urlparse

import pytest
from fastapi import Request
from fastapi.testclient import TestClient

from workout_converter.strava.client import _Endpoints
from workout_converter.web.app import create_app
from workout_converter.web.settings import Settings


def _settings() -> Settings:
    return Settings(
        strava_client_id=123,
        strava_client_secret="client-secret",
        strava_redirect_uri="https://example.test/strava/callback",
        session_secret="x" * 32,
    )


def test_strava_connect_stores_state_and_redirects_to_strava() -> None:
    app = create_app(_settings())

    @app.get("/test/session")
    def session_state(request: Request) -> dict[str, str | None]:
        return {"state": request.session.get("strava_oauth_state")}

    with TestClient(app, base_url="https://testserver") as client:
        response = client.get("/strava/connect", follow_redirects=False)
        state = client.get("/test/session").json()["state"]

    assert response.status_code == 302
    parsed = urlparse(response.headers["location"])
    assert f"{parsed.scheme}://{parsed.netloc}{parsed.path}" == _Endpoints.AUTHORIZE
    assert parse_qs(parsed.query) == {
        "client_id": ["123"],
        "redirect_uri": ["https://example.test/strava/callback"],
        "response_type": ["code"],
        "scope": ["activity:write"],
        "approval_prompt": ["auto"],
        "state": [state],
    }
    assert state is not None
    assert len(state) >= 32


def test_settings_from_env_requires_all_values(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    for name in (
        "STRAVA_CLIENT_ID",
        "STRAVA_CLIENT_SECRET",
        "STRAVA_REDIRECT_URI",
        "SESSION_SECRET",
    ):
        monkeypatch.delenv(name, raising=False)

    with pytest.raises(RuntimeError, match="Missing required environment variables"):
        Settings.from_env()


def test_settings_from_env_validates_and_hides_secrets(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("STRAVA_CLIENT_ID", "123")
    monkeypatch.setenv("STRAVA_CLIENT_SECRET", "client-secret")
    monkeypatch.setenv("STRAVA_REDIRECT_URI", "https://example.test/callback")
    monkeypatch.setenv("SESSION_SECRET", "x" * 32)

    settings = Settings.from_env()

    assert settings.strava_client_id == 123
    assert settings.strava_client_secret.get_secret_value() == "client-secret"
    assert settings.session_secret.get_secret_value() == "x" * 32
    assert "client-secret" not in repr(settings)
    assert "x" * 32 not in repr(settings)

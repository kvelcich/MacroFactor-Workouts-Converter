from collections.abc import Callable
from urllib.parse import parse_qs, urlparse

import httpx
import pytest

from workout_converter.strava.client import (
    StravaApiError,
    StravaClient,
    _Endpoints,
)
from workout_converter.strava.types import StravaScope, StravaTokens, StravaUpload


def _client(handler: Callable[[httpx.Request], httpx.Response]) -> StravaClient:
    http = httpx.Client(transport=httpx.MockTransport(handler))
    return StravaClient(123, "secret", "https://example.test/callback", http=http)


def test_authorization_url() -> None:
    client = _client(lambda request: pytest.fail("Unexpected request"))

    url = client.authorization_url(
        scopes=[StravaScope.ACTIVITY_READ, StravaScope.ACTIVITY_WRITE],
        state="state-1",
    )

    parsed = urlparse(url)
    assert f"{parsed.scheme}://{parsed.netloc}{parsed.path}" == _Endpoints.AUTHORIZE
    assert parse_qs(parsed.query) == {
        "client_id": ["123"],
        "redirect_uri": ["https://example.test/callback"],
        "response_type": ["code"],
        "scope": ["activity:read,activity:write"],
        "approval_prompt": ["auto"],
        "state": ["state-1"],
    }


def test_exchange_code() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        assert str(request.url) == _Endpoints.TOKEN
        assert parse_qs(request.content.decode()) == {
            "client_id": ["123"],
            "client_secret": ["secret"],
            "code": ["auth-code"],
            "grant_type": ["authorization_code"],
        }
        return httpx.Response(
            200,
            json={
                "access_token": "access",
                "refresh_token": "refresh",
                "expires_at": 1900000000,
                "athlete": {"id": 456},
                "scope": "activity:write read",
            },
        )

    tokens = _client(handler).exchange_code("auth-code")

    assert tokens == StravaTokens(
        access_token="access",
        refresh_token="refresh",
        expires_at=1900000000,
        athlete_id=456,
        granted_scopes=frozenset({StravaScope.ACTIVITY_WRITE, StravaScope.READ}),
    )


def test_exchange_code_rejects_unknown_granted_scope() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(
            200,
            json={
                "access_token": "access",
                "refresh_token": "refresh",
                "expires_at": 1900000000,
                "scope": "activity:write future_scope",
            },
        )

    with pytest.raises(StravaApiError, match="Unexpected token response"):
        _client(handler).exchange_code("auth-code")


def test_refresh_tokens() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        assert parse_qs(request.content.decode())["grant_type"] == ["refresh_token"]
        assert parse_qs(request.content.decode())["refresh_token"] == ["old-refresh"]
        return httpx.Response(
            200,
            json={
                "access_token": "new-access",
                "refresh_token": "new-refresh",
                "expires_at": 1900000001,
            },
        )

    tokens = _client(handler).refresh_tokens("old-refresh")

    assert tokens == StravaTokens(
        access_token="new-access",
        refresh_token="new-refresh",
        expires_at=1900000001,
    )


def test_upload_activity() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        assert request.url.path == "/api/v3/uploads"
        assert request.headers["authorization"] == "Bearer access"
        assert request.headers["content-type"].startswith("multipart/form-data")
        body = request.content
        assert b'name="data_type"' in body
        assert b"fit" in body
        assert b'name="name"' in body
        assert b"Leg Day" in body
        assert b'name="external_id"' in body
        assert b"workout-1" in body
        assert b'name="file"; filename="activity.fit"' in body
        assert b"FIT-BYTES" in body
        return httpx.Response(
            201,
            json={
                "id": 99,
                "status": "Your activity is still being processed.",
                "activity_id": None,
                "error": None,
            },
        )

    upload = _client(handler).upload_activity(
        "access",
        b"FIT-BYTES",
        name="Leg Day",
        external_id="workout-1",
    )

    assert upload == StravaUpload(
        id=99, status="Your activity is still being processed."
    )


def test_wait_for_upload_polls_until_ready(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    responses = iter(
        [
            StravaUpload(id=99, status="Your activity is still being processed."),
            StravaUpload(id=99, status="Your activity is ready.", activity_id=456),
        ]
    )
    client = _client(lambda request: pytest.fail("Unexpected request"))
    client.get_upload = lambda access_token, upload_id: next(responses)
    sleeps: list[float] = []
    monkeypatch.setattr(
        "workout_converter.strava.client.time.sleep",
        lambda seconds: sleeps.append(seconds),
    )

    upload = client.wait_for_upload("access", 99)

    assert upload == StravaUpload(
        id=99, status="Your activity is ready.", activity_id=456
    )
    assert sleeps == [1.0]


def test_api_error_contains_status_and_message() -> None:
    client = _client(
        lambda request: httpx.Response(429, json={"message": "Rate Limit Exceeded"})
    )

    with pytest.raises(StravaApiError) as error:
        client.get_upload("access", 99)

    assert error.value.status_code == 429
    assert error.value.message == "Rate Limit Exceeded"
    assert str(error.value) == "Strava API error 429: Rate Limit Exceeded"

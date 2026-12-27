import secrets
from contextlib import asynccontextmanager

import httpx
from fastapi import FastAPI, Request, status
from fastapi.responses import RedirectResponse
from starlette.middleware.sessions import SessionMiddleware

from workout_converter.strava.client import StravaClient
from workout_converter.strava.types import StravaScope
from workout_converter.web.settings import Settings


class _HTTPConfig:
    TIMEOUT_SECONDS = 30.0


class _SessionConfig:
    MAX_AGE_SECONDS = 3600
    COOKIE_NAME = "strava_session"
    SAME_SITE = "lax"


class _OAuthConfig:
    STATE_BYTES = 32
    STATE_SESSION_KEY = "strava_oauth_state"
    CONNECT_PATH = "/strava/connect"


def create_app(settings: Settings | None = None) -> FastAPI:
    settings = settings or Settings.from_env()

    @asynccontextmanager
    async def lifespan(app: FastAPI):
        with httpx.Client(timeout=_HTTPConfig.TIMEOUT_SECONDS) as http:
            app.state.strava_client = StravaClient(
                client_id=settings.strava_client_id,
                client_secret=settings.strava_client_secret.get_secret_value(),
                redirect_uri=settings.strava_redirect_uri,
                http=http,
            )
            yield

    app = FastAPI(lifespan=lifespan)
    app.add_middleware(
        SessionMiddleware,
        secret_key=settings.session_secret.get_secret_value(),
        session_cookie=_SessionConfig.COOKIE_NAME,
        max_age=_SessionConfig.MAX_AGE_SECONDS,
        same_site=_SessionConfig.SAME_SITE,
        https_only=settings.cookie_secure,
    )

    @app.get(_OAuthConfig.CONNECT_PATH)
    def strava_connect(request: Request) -> RedirectResponse:
        state = secrets.token_urlsafe(_OAuthConfig.STATE_BYTES)
        request.session[_OAuthConfig.STATE_SESSION_KEY] = state
        strava_client: StravaClient = request.app.state.strava_client
        url = strava_client.authorization_url(
            scopes=[StravaScope.ACTIVITY_WRITE],
            state=state,
        )
        return RedirectResponse(url, status_code=status.HTTP_302_FOUND)

    return app

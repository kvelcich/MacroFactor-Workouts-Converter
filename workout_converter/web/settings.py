import os

from pydantic import BaseModel, ConfigDict, Field, SecretStr, ValidationError

STRAVA_CLIENT_ID_ENV = "STRAVA_CLIENT_ID"
STRAVA_CLIENT_SECRET_ENV = "STRAVA_CLIENT_SECRET"
STRAVA_REDIRECT_URI_ENV = "STRAVA_REDIRECT_URI"
SESSION_SECRET_ENV = "SESSION_SECRET"
REQUIRED_ENV_VARS = (
    STRAVA_CLIENT_ID_ENV,
    STRAVA_CLIENT_SECRET_ENV,
    STRAVA_REDIRECT_URI_ENV,
    SESSION_SECRET_ENV,
)


class Settings(BaseModel):
    model_config = ConfigDict(frozen=True)

    strava_client_id: int = Field(gt=0)
    strava_client_secret: SecretStr = Field(min_length=1)
    strava_redirect_uri: str = Field(min_length=1)
    session_secret: SecretStr = Field(min_length=32)

    @property
    def cookie_secure(self) -> bool:
        return self.strava_redirect_uri.startswith("https://")

    @classmethod
    def from_env(cls) -> "Settings":
        values = {name: os.environ.get(name, "").strip() for name in REQUIRED_ENV_VARS}
        missing = [name for name, value in values.items() if not value]
        if missing:
            raise RuntimeError(
                f"Missing required environment variables: {', '.join(missing)}"
            )
        try:
            return cls(
                strava_client_id=values[STRAVA_CLIENT_ID_ENV],
                strava_client_secret=values[STRAVA_CLIENT_SECRET_ENV],
                strava_redirect_uri=values[STRAVA_REDIRECT_URI_ENV],
                session_secret=values[SESSION_SECRET_ENV],
            )
        except ValidationError as error:
            details = "; ".join(
                f"{'.'.join(str(part) for part in item['loc'])}: {item['msg']}"
                for item in error.errors(include_url=False, include_input=False)
            )
            raise RuntimeError(f"Invalid web settings: {details}") from None

import os
from enum import Enum

from pydantic import BaseModel, ConfigDict, Field, SecretStr, ValidationError


class EnvVar(str, Enum):
    STRAVA_CLIENT_ID = "STRAVA_CLIENT_ID"
    STRAVA_CLIENT_SECRET = "STRAVA_CLIENT_SECRET"
    STRAVA_REDIRECT_URI = "STRAVA_REDIRECT_URI"
    SESSION_SECRET = "SESSION_SECRET"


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
        values = {name: os.environ.get(name.value, "").strip() for name in EnvVar}
        missing = [name.value for name, value in values.items() if not value]
        if missing:
            raise RuntimeError(
                f"Missing required environment variables: {', '.join(missing)}"
            )
        try:
            return cls(
                strava_client_id=values[EnvVar.STRAVA_CLIENT_ID],
                strava_client_secret=values[EnvVar.STRAVA_CLIENT_SECRET],
                strava_redirect_uri=values[EnvVar.STRAVA_REDIRECT_URI],
                session_secret=values[EnvVar.SESSION_SECRET],
            )
        except ValidationError as error:
            details = "; ".join(
                f"{'.'.join(str(part) for part in item['loc'])}: {item['msg']}"
                for item in error.errors(include_url=False, include_input=False)
            )
            raise RuntimeError(f"Invalid web settings: {details}") from None

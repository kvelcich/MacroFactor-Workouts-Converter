from enum import Enum

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator


class StravaScope(str, Enum):
    READ = "read"
    READ_ALL = "read_all"
    PROFILE_READ_ALL = "profile:read_all"
    PROFILE_WRITE = "profile:write"
    ACTIVITY_READ = "activity:read"
    ACTIVITY_READ_ALL = "activity:read_all"
    ACTIVITY_WRITE = "activity:write"


class StravaApprovalPrompt(str, Enum):
    AUTO = "auto"
    FORCE = "force"


class _ResponseType(str, Enum):
    CODE = "code"


class _GrantType(str, Enum):
    AUTHORIZATION_CODE = "authorization_code"
    REFRESH_TOKEN = "refresh_token"


class _UploadDataType(str, Enum):
    FIT = "fit"


class _StravaAthlete(BaseModel):
    model_config = ConfigDict(extra="ignore")

    id: int | None = None


class _TokenResponse(BaseModel):
    model_config = ConfigDict(extra="ignore")

    access_token: str
    refresh_token: str
    expires_at: int
    athlete: _StravaAthlete | None = None
    granted_scopes: frozenset[StravaScope] | None = Field(default=None, alias="scope")

    @field_validator("granted_scopes", mode="before")
    @classmethod
    def split_scopes(cls, value: object) -> object:
        if isinstance(value, str):
            return value.split()
        return value


class _ErrorResponse(BaseModel):
    model_config = ConfigDict(extra="ignore")

    message: str | None = None
    error: str | None = None


class StravaTokens(BaseModel):
    model_config = ConfigDict(frozen=True, extra="ignore")

    access_token: str
    refresh_token: str
    expires_at: int
    athlete_id: int | None = None
    granted_scopes: frozenset[StravaScope] | None = None


class StravaUpload(BaseModel):
    model_config = ConfigDict(frozen=True, extra="ignore")

    id: int
    status: str
    activity_id: int | None = None
    error: str | None = None


class _AuthorizationParams(BaseModel):
    model_config = ConfigDict(frozen=True)

    client_id: int
    redirect_uri: str
    response_type: _ResponseType
    scope: str
    approval_prompt: StravaApprovalPrompt
    state: str | None = None


class _TokenRequest(BaseModel):
    model_config = ConfigDict(frozen=True)

    client_id: int
    client_secret: str
    grant_type: _GrantType
    code: str | None = None
    refresh_token: str | None = None

    @model_validator(mode="after")
    def validate_credentials(self) -> "_TokenRequest":
        if self.grant_type is _GrantType.AUTHORIZATION_CODE:
            if self.code is None or self.refresh_token is not None:
                raise ValueError("Authorization-code grant requires only a code")
        elif self.refresh_token is None or self.code is not None:
            raise ValueError("Refresh-token grant requires only a refresh token")
        return self


class _UploadRequest(BaseModel):
    model_config = ConfigDict(frozen=True)

    fit_bytes: bytes = Field(exclude=True)
    data_type: _UploadDataType
    name: str | None = None
    external_id: str | None = None

    def file_tuple(self) -> tuple[str, bytes, str]:
        return ("activity.fit", self.fit_bytes, "application/octet-stream")


class _AuthHeaders(BaseModel):
    model_config = ConfigDict(frozen=True)

    authorization: str = Field(serialization_alias="Authorization")

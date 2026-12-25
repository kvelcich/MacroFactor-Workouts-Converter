import time
from collections.abc import Sequence
from enum import Enum
from typing import TypeVar
from urllib.parse import urlencode

import httpx
from pydantic import BaseModel, ConfigDict, Field, ValidationError, model_validator

AUTHORIZE_URL = "https://www.strava.com/oauth/authorize"
TOKEN_URL = "https://www.strava.com/oauth/token"
API_BASE_URL = "https://www.strava.com/api/v3"
DEFAULT_UPLOAD_POLL_INTERVAL_SECONDS = 1.0
DEFAULT_UPLOAD_POLL_TIMEOUT_SECONDS = 30.0

T = TypeVar("T", bound=BaseModel)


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


class StravaApiError(RuntimeError):
    def __init__(self, status_code: int, message: str) -> None:
        super().__init__(f"Strava API error {status_code}: {message}")
        self.status_code = status_code
        self.message = message


class _StravaAthlete(BaseModel):
    model_config = ConfigDict(extra="ignore")

    id: int | None = None


class _TokenResponse(BaseModel):
    model_config = ConfigDict(extra="ignore")

    access_token: str
    refresh_token: str
    expires_at: int
    athlete: _StravaAthlete | None = None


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


class StravaClient:
    def __init__(
        self,
        client_id: int,
        client_secret: str,
        redirect_uri: str,
        http: httpx.Client,
    ) -> None:
        self.client_id = client_id
        self.client_secret = client_secret
        self.redirect_uri = redirect_uri
        self._http = http

    def authorization_url(
        self,
        *,
        scopes: Sequence[StravaScope],
        approval_prompt: StravaApprovalPrompt = StravaApprovalPrompt.AUTO,
        state: str | None = None,
    ) -> str:
        if not scopes:
            raise ValueError("At least one Strava scope is required")
        params = _AuthorizationParams(
            client_id=self.client_id,
            redirect_uri=self.redirect_uri,
            response_type=_ResponseType.CODE,
            scope=",".join(scope.value for scope in scopes),
            approval_prompt=approval_prompt,
            state=state,
        )
        query = urlencode(params.model_dump(exclude_none=True, mode="json"))
        return f"{AUTHORIZE_URL}?{query}"

    def exchange_code(self, code: str) -> StravaTokens:
        return self._request_tokens(
            _TokenRequest(
                client_id=self.client_id,
                client_secret=self.client_secret,
                grant_type=_GrantType.AUTHORIZATION_CODE,
                code=code,
            )
        )

    def refresh_tokens(self, refresh_token: str) -> StravaTokens:
        return self._request_tokens(
            _TokenRequest(
                client_id=self.client_id,
                client_secret=self.client_secret,
                grant_type=_GrantType.REFRESH_TOKEN,
                refresh_token=refresh_token,
            )
        )

    def upload_activity(
        self,
        access_token: str,
        fit_bytes: bytes,
        *,
        name: str | None = None,
        external_id: str | None = None,
    ) -> StravaUpload:
        request = _UploadRequest(
            fit_bytes=fit_bytes,
            data_type=_UploadDataType.FIT,
            name=name,
            external_id=external_id,
        )
        response = self._http.post(
            f"{API_BASE_URL}/uploads",
            headers=self._auth_headers(access_token),
            data=request.model_dump(exclude_none=True, mode="json"),
            files={"file": request.file_tuple()},
        )
        return self._decode_response(
            response, StravaUpload, "Unexpected upload response"
        )

    def get_upload(self, access_token: str, upload_id: int) -> StravaUpload:
        response = self._http.get(
            f"{API_BASE_URL}/uploads/{upload_id}",
            headers=self._auth_headers(access_token),
        )
        return self._decode_response(
            response, StravaUpload, "Unexpected upload response"
        )

    def wait_for_upload(
        self,
        access_token: str,
        upload_id: int,
        *,
        interval: float = DEFAULT_UPLOAD_POLL_INTERVAL_SECONDS,
        timeout: float = DEFAULT_UPLOAD_POLL_TIMEOUT_SECONDS,
    ) -> StravaUpload:
        deadline = time.monotonic() + timeout
        while True:
            upload = self.get_upload(access_token, upload_id)
            if upload.activity_id is not None or upload.error:
                return upload
            if time.monotonic() >= deadline:
                raise TimeoutError(f"Strava upload {upload_id} did not finish")
            time.sleep(min(interval, max(0.0, deadline - time.monotonic())))

    def _request_tokens(self, request: _TokenRequest) -> StravaTokens:
        response = self._http.post(
            TOKEN_URL, data=request.model_dump(exclude_none=True, mode="json")
        )
        token_response = self._decode_response(
            response, _TokenResponse, "Unexpected token response"
        )
        athlete_id = (
            token_response.athlete.id if token_response.athlete is not None else None
        )
        return StravaTokens(
            access_token=token_response.access_token,
            refresh_token=token_response.refresh_token,
            expires_at=token_response.expires_at,
            athlete_id=athlete_id,
        )

    @staticmethod
    def _auth_headers(access_token: str) -> dict[str, str]:
        headers = _AuthHeaders(authorization=f"Bearer {access_token}")
        return headers.model_dump(by_alias=True)

    @staticmethod
    def _decode_response(
        response: httpx.Response,
        model: type[T],
        error_message: str,
    ) -> T:
        if response.is_error:
            message = response.reason_phrase
            try:
                error_response = _ErrorResponse.model_validate(response.json())
            except ValueError:
                error_response = None
            if error_response is not None:
                message = error_response.message or error_response.error or message
            raise StravaApiError(response.status_code, str(message))
        try:
            payload = response.json()
        except ValueError as error:
            raise StravaApiError(
                response.status_code, "Invalid JSON response"
            ) from error
        try:
            return model.model_validate(payload)
        except ValidationError as error:
            raise StravaApiError(response.status_code, error_message) from error

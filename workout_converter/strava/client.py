import time
from collections.abc import Sequence
from typing import TypeVar
from urllib.parse import urlencode

import httpx
from pydantic import BaseModel, ValidationError

from workout_converter.strava.types import (
    StravaApprovalPrompt,
    StravaScope,
    StravaTokens,
    StravaUpload,
    _AuthHeaders,
    _AuthorizationParams,
    _ErrorResponse,
    _GrantType,
    _ResponseType,
    _TokenRequest,
    _TokenResponse,
    _UploadDataType,
    _UploadRequest,
)


class _Endpoints:
    AUTHORIZE = "https://www.strava.com/oauth/authorize"
    TOKEN = "https://www.strava.com/oauth/token"
    UPLOADS = "https://www.strava.com/api/v3/uploads"


class _UploadDefaults:
    POLL_INTERVAL_SECONDS = 1.0
    POLL_TIMEOUT_SECONDS = 30.0


T = TypeVar("T", bound=BaseModel)


class StravaApiError(RuntimeError):
    def __init__(self, status_code: int, message: str) -> None:
        super().__init__(f"Strava API error {status_code}: {message}")
        self.status_code = status_code
        self.message = message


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
        return f"{_Endpoints.AUTHORIZE}?{query}"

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
            _Endpoints.UPLOADS,
            headers=self._auth_headers(access_token),
            data=request.model_dump(exclude_none=True, mode="json"),
            files={"file": request.file_tuple()},
        )
        return self._decode_response(
            response, StravaUpload, "Unexpected upload response"
        )

    def get_upload(self, access_token: str, upload_id: int) -> StravaUpload:
        response = self._http.get(
            f"{_Endpoints.UPLOADS}/{upload_id}",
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
        interval: float = _UploadDefaults.POLL_INTERVAL_SECONDS,
        timeout: float = _UploadDefaults.POLL_TIMEOUT_SECONDS,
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
            _Endpoints.TOKEN, data=request.model_dump(exclude_none=True, mode="json")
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
            granted_scopes=token_response.granted_scopes,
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

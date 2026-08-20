import json
import math
import os
import time
from collections.abc import Callable, Mapping
from dataclasses import dataclass, field
from typing import Protocol
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen


class AdapterConfigurationError(ValueError):
    pass


class AdapterTimeoutError(RuntimeError):
    pass


class AdapterProviderError(RuntimeError):
    def __init__(
        self, detail: str, status: int | None = None, retryable: bool = False
    ) -> None:
        super().__init__(detail)
        self.status = status
        self.retryable = retryable
        self.detail = detail


class AdapterResponseError(RuntimeError):
    pass


@dataclass(frozen=True)
class ProgressEvent:
    kind: str
    profile: str
    model: str
    detail: str


ProgressCallback = Callable[[ProgressEvent], None]
Sleep = Callable[[float], None]

_PERMANENT_STATUSES = {400, 401, 403, 404, 410, 422}
_TRANSIENT_STATUSES = {429, 500, 502, 503, 504}
_MAX_BACKOFF = 8


@dataclass(frozen=True)
class ProfileInvocation:
    profile: str
    model: str
    messages: tuple[dict[str, str], ...]
    generation: dict[str, object]
    timeout_seconds: float


class ModelAdapter(Protocol):
    def complete(self, invocation: ProfileInvocation) -> str: ...


@dataclass(frozen=True)
class OpenAICompatibleAdapter:
    base_url: str
    api_key_env: str
    retries: int
    sleep: Sleep = field(default=time.sleep, repr=False, compare=False)
    progress: ProgressCallback | None = field(default=None, repr=False, compare=False)

    @classmethod
    def from_settings(
        cls,
        settings: Mapping[str, object],
        retries: int,
        sleep: Sleep | None = None,
        progress: ProgressCallback | None = None,
    ) -> "OpenAICompatibleAdapter":
        base_url = settings.get("base_url")
        api_key_env = settings.get("api_key_env")
        if not isinstance(base_url, str) or not base_url:
            raise AdapterConfigurationError("adapter settings require base_url")
        if not isinstance(api_key_env, str) or not api_key_env:
            raise AdapterConfigurationError("adapter settings require api_key_env")
        if retries < 0:
            raise AdapterConfigurationError("retries must not be negative")
        return cls(
            base_url.rstrip("/"), api_key_env, retries, sleep or time.sleep, progress
        )

    def complete(self, invocation: ProfileInvocation) -> str:
        api_key = os.environ.get(self.api_key_env)
        if not api_key:
            raise AdapterConfigurationError(
                f"environment variable {self.api_key_env} is not set"
            )
        body = {
            "model": invocation.model,
            "messages": list(invocation.messages),
            **invocation.generation,
        }
        request = Request(
            f"{self.base_url}/chat/completions",
            data=json.dumps(body).encode("utf-8"),
            headers={
                "Content-Type": "application/json",
                "Authorization": f"Bearer {api_key}",
            },
            method="POST",
        )
        for attempt in range(self.retries + 1):
            try:
                with urlopen(request, timeout=invocation.timeout_seconds) as response:
                    data = json.loads(response.read().decode("utf-8"))
                return _response_text(data)
            except TimeoutError as error:
                if attempt == self.retries:
                    raise AdapterTimeoutError("provider request timed out") from error
                self._retry(invocation, attempt, None)
            except HTTPError as error:
                status = error.code
                retryable = status in _TRANSIENT_STATUSES
                detail = _http_error_detail(error)
                if not retryable or attempt == self.retries:
                    raise AdapterProviderError(
                        detail, status=status, retryable=retryable
                    ) from error
                self._retry(invocation, attempt, _retry_after(error))
            except URLError as error:
                if attempt == self.retries:
                    raise AdapterProviderError(
                        "provider network request failed", retryable=True
                    ) from error
                self._retry(invocation, attempt, None)
        raise AssertionError("unreachable")

    def _retry(
        self,
        invocation: ProfileInvocation,
        attempt: int,
        retry_after: float | None,
    ) -> None:
        requested_delay = retry_after if retry_after is not None else 2**attempt
        delay = min(requested_delay, _MAX_BACKOFF)
        if self.progress:
            self.progress(
                ProgressEvent(
                    "retry_scheduled",
                    invocation.profile,
                    invocation.model,
                    f"retry {attempt + 1} in {delay:g} seconds",
                )
            )
        self.sleep(delay)


def _safe_text(value: object, limit: int = 500) -> str:
    text = "".join(
        " " if character in "\r\n" or ord(character) < 32 else character
        for character in str(value)
    )
    return text[:limit]


def _http_error_detail(error: HTTPError) -> str:
    reason = _safe_text(error.reason)
    body = ""
    try:
        raw_body = error.read().decode("utf-8", errors="replace")
    except (AttributeError, OSError):
        raw_body = ""
    if raw_body:
        body = _safe_text(raw_body)
    suffix = f": {body}" if body else ""
    return f"provider request failed with HTTP {error.code}: {reason}{suffix}"


def _retry_after(error: HTTPError) -> float | None:
    value = error.headers.get("Retry-After") if error.headers else None
    if value is None:
        return None
    try:
        delay = float(value)
    except (TypeError, ValueError):
        return None
    if not math.isfinite(delay):
        return None
    return max(0, delay)


def _response_text(value: object) -> str:
    try:
        choice = value["choices"][0]  # type: ignore[index]
        message = choice["message"]  # type: ignore[index]
        content = message["content"]  # type: ignore[index]
    except (KeyError, IndexError, TypeError) as error:
        raise AdapterResponseError("provider response lacks message content") from error
    if not isinstance(content, str) or not content:
        if isinstance(message, dict) and message.get("reasoning_content"):
            finish_reason = (
                choice.get("finish_reason") if isinstance(choice, dict) else None
            )
            detail = (
                f" (finish_reason: {_safe_text(finish_reason)})"
                if finish_reason
                else ""
            )
            raise AdapterResponseError(
                "provider response contains reasoning but no message content" + detail
            )
        raise AdapterResponseError("provider response content must be non-empty text")
    return content

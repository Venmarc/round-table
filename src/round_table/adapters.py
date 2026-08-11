import json
import os
from collections.abc import Callable, Mapping
from dataclasses import dataclass
from typing import Protocol
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen


class AdapterConfigurationError(ValueError):
    pass


class AdapterTimeoutError(RuntimeError):
    pass


class AdapterProviderError(RuntimeError):
    pass


class AdapterResponseError(RuntimeError):
    pass


@dataclass(frozen=True)
class ProgressEvent:
    kind: str
    profile: str
    model: str
    detail: str


ProgressCallback = Callable[[ProgressEvent], None]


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

    @classmethod
    def from_settings(
        cls, settings: Mapping[str, object], retries: int
    ) -> "OpenAICompatibleAdapter":
        base_url = settings.get("base_url")
        api_key_env = settings.get("api_key_env")
        if not isinstance(base_url, str) or not base_url:
            raise AdapterConfigurationError("adapter settings require base_url")
        if not isinstance(api_key_env, str) or not api_key_env:
            raise AdapterConfigurationError("adapter settings require api_key_env")
        if retries < 0:
            raise AdapterConfigurationError("retries must not be negative")
        return cls(base_url.rstrip("/"), api_key_env, retries)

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
            except (HTTPError, URLError) as error:
                if attempt == self.retries:
                    raise AdapterProviderError("provider request failed") from error
        raise AssertionError("unreachable")


def _response_text(value: object) -> str:
    try:
        content = value["choices"][0]["message"]["content"]  # type: ignore[index]
    except (KeyError, IndexError, TypeError) as error:
        raise AdapterResponseError("provider response lacks message content") from error
    if not isinstance(content, str) or not content:
        raise AdapterResponseError("provider response content must be non-empty text")
    return content

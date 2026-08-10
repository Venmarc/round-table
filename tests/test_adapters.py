import json
from urllib.error import HTTPError, URLError
from urllib.request import Request

import pytest

from round_table.adapters import (
    AdapterConfigurationError,
    AdapterProviderError,
    AdapterResponseError,
    AdapterTimeoutError,
    OpenAICompatibleAdapter,
    ProfileInvocation,
)

INVOCATION = ProfileInvocation(
    profile="detail-hawk",
    model="provider-model-id",
    messages=({"role": "system", "content": "Return JSON."},),
    generation={"temperature": 0},
    timeout_seconds=30,
)


class FakeResponse:
    def __init__(self, value: object):
        self.value = value

    def __enter__(self) -> "FakeResponse":
        return self

    def __exit__(self, *args: object) -> None:
        return None

    def read(self) -> bytes:
        return json.dumps(self.value).encode()


def test_adapter_sends_chat_completion_and_returns_text(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("ROUND_TABLE_API_KEY", "secret")
    captured: dict[str, object] = {}

    def fake_urlopen(request: Request, timeout: float) -> FakeResponse:
        captured["url"] = request.full_url
        captured["authorization"] = request.headers["Authorization"]
        captured["body"] = json.loads(request.data or b"{}")
        captured["timeout"] = timeout
        return FakeResponse({"choices": [{"message": {"content": '{"ok": true}'}}]})

    monkeypatch.setattr("round_table.adapters.urlopen", fake_urlopen)
    adapter = OpenAICompatibleAdapter.from_settings(
        {
            "base_url": "https://provider.example/v1",
            "api_key_env": "ROUND_TABLE_API_KEY",
        },
        retries=0,
    )

    assert adapter.complete(INVOCATION) == '{"ok": true}'
    assert captured == {
        "url": "https://provider.example/v1/chat/completions",
        "authorization": "Bearer secret",
        "body": {
            "model": "provider-model-id",
            "messages": [{"role": "system", "content": "Return JSON."}],
            "temperature": 0,
        },
        "timeout": 30,
    }


@pytest.mark.parametrize("settings", [{}, {"api_key_env": "KEY"}, {"base_url": "url"}])
def test_adapter_requires_settings(settings: dict[str, str]) -> None:
    with pytest.raises(AdapterConfigurationError):
        OpenAICompatibleAdapter.from_settings(settings, retries=0)


def test_adapter_requires_environment_key(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("KEY", raising=False)
    adapter = OpenAICompatibleAdapter.from_settings(
        {"base_url": "https://provider.example", "api_key_env": "KEY"}, retries=0
    )

    with pytest.raises(AdapterConfigurationError):
        adapter.complete(INVOCATION)


@pytest.mark.parametrize("error", [TimeoutError(), TimeoutError()])
def test_adapter_maps_timeout(
    error: Exception, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("KEY", "secret")
    monkeypatch.setattr(
        "round_table.adapters.urlopen",
        lambda *args, **kwargs: (_ for _ in ()).throw(error),
    )
    adapter = OpenAICompatibleAdapter.from_settings(
        {"base_url": "https://provider.example", "api_key_env": "KEY"}, retries=0
    )

    with pytest.raises(AdapterTimeoutError):
        adapter.complete(INVOCATION)


@pytest.mark.parametrize(
    "error", [HTTPError("url", 500, "error", {}, None), URLError("offline")]
)
def test_adapter_retries_provider_errors(
    error: Exception, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("KEY", "secret")
    attempts = 0

    def fail(*args: object, **kwargs: object) -> None:
        nonlocal attempts
        attempts += 1
        raise error

    monkeypatch.setattr("round_table.adapters.urlopen", fail)
    adapter = OpenAICompatibleAdapter.from_settings(
        {"base_url": "https://provider.example", "api_key_env": "KEY"}, retries=2
    )

    with pytest.raises(AdapterProviderError):
        adapter.complete(INVOCATION)
    assert attempts == 3


@pytest.mark.parametrize(
    "value",
    [
        {"choices": []},
        {"choices": [{"message": {}}]},
        {"choices": [{"message": {"content": 1}}]},
        {"choices": [{"message": {"content": ""}}]},
    ],
)
def test_adapter_rejects_invalid_response(
    value: object, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("KEY", "secret")
    monkeypatch.setattr(
        "round_table.adapters.urlopen", lambda *args, **kwargs: FakeResponse(value)
    )
    adapter = OpenAICompatibleAdapter.from_settings(
        {"base_url": "https://provider.example", "api_key_env": "KEY"}, retries=3
    )

    with pytest.raises(AdapterResponseError):
        adapter.complete(INVOCATION)

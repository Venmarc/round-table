import json
from io import BytesIO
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


@pytest.mark.parametrize("status", [400, 401, 403, 404, 410, 422])
def test_permanent_http_errors_are_not_retried(
    status: int, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("KEY", "secret")
    attempts = []

    def fail(*args: object, **kwargs: object) -> None:
        attempts.append(1)
        raise HTTPError("url", status, "bad", {}, None)

    monkeypatch.setattr("round_table.adapters.urlopen", fail)
    adapter = OpenAICompatibleAdapter.from_settings(
        {"base_url": "https://provider.example", "api_key_env": "KEY"},
        retries=3,
        sleep=lambda seconds: None,
    )

    with pytest.raises(AdapterProviderError) as raised:
        adapter.complete(INVOCATION)
    assert len(attempts) == 1
    assert raised.value.status == status
    assert raised.value.retryable is False


def test_http_error_includes_sanitized_provider_body(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("KEY", "secret")
    error = HTTPError(
        "url",
        403,
        "Forbidden",
        {},
        BytesIO(b'{"error":{"message":"model is not supported\nfor this plan"}}'),
    )
    monkeypatch.setattr(
        "round_table.adapters.urlopen",
        lambda *args, **kwargs: (_ for _ in ()).throw(error),
    )
    adapter = OpenAICompatibleAdapter.from_settings(
        {"base_url": "https://provider.example", "api_key_env": "KEY"}, retries=0
    )

    with pytest.raises(AdapterProviderError) as raised:
        adapter.complete(INVOCATION)

    assert str(raised.value) == (
        "provider request failed with HTTP 403: Forbidden: "
        '{"error":{"message":"model is not supported for this plan"}}'
    )


def test_transient_http_error_uses_capped_backoff(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("KEY", "secret")
    delays = []
    monkeypatch.setattr(
        "round_table.adapters.urlopen",
        lambda *args, **kwargs: (_ for _ in ()).throw(
            HTTPError("url", 503, "busy", {}, None)
        ),
    )
    adapter = OpenAICompatibleAdapter.from_settings(
        {"base_url": "https://provider.example", "api_key_env": "KEY"},
        retries=3,
        sleep=delays.append,
    )

    with pytest.raises(AdapterProviderError) as raised:
        adapter.complete(INVOCATION)

    assert delays == [1, 2, 4]
    assert raised.value.status == 503
    assert raised.value.retryable is True


def test_retry_after_replaces_backoff_and_is_capped(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("KEY", "secret")
    delays = []
    error = HTTPError("url", 429, "busy", {"Retry-After": "30"}, None)
    monkeypatch.setattr(
        "round_table.adapters.urlopen",
        lambda *args, **kwargs: (_ for _ in ()).throw(error),
    )
    adapter = OpenAICompatibleAdapter.from_settings(
        {"base_url": "https://provider.example", "api_key_env": "KEY"},
        retries=1,
        sleep=delays.append,
    )

    with pytest.raises(AdapterProviderError):
        adapter.complete(INVOCATION)

    assert delays == [8]


def test_non_finite_retry_after_uses_backoff(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("KEY", "secret")
    delays = []
    error = HTTPError("url", 503, "busy", {"Retry-After": "nan"}, None)
    monkeypatch.setattr(
        "round_table.adapters.urlopen",
        lambda *args, **kwargs: (_ for _ in ()).throw(error),
    )
    adapter = OpenAICompatibleAdapter.from_settings(
        {"base_url": "https://provider.example", "api_key_env": "KEY"},
        retries=1,
        sleep=delays.append,
    )

    with pytest.raises(AdapterProviderError):
        adapter.complete(INVOCATION)

    assert delays == [1]


@pytest.mark.parametrize("error", [URLError("offline"), TimeoutError()])
def test_network_and_timeout_failures_retry(
    error: Exception, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("KEY", "secret")
    delays = []
    attempts = []

    def fail(*args: object, **kwargs: object) -> None:
        attempts.append(1)
        raise error

    monkeypatch.setattr("round_table.adapters.urlopen", fail)
    adapter = OpenAICompatibleAdapter.from_settings(
        {"base_url": "https://provider.example", "api_key_env": "KEY"},
        retries=2,
        sleep=delays.append,
    )

    expected_error = (
        AdapterTimeoutError
        if isinstance(error, TimeoutError)
        else AdapterProviderError
    )
    with pytest.raises(expected_error):
        adapter.complete(INVOCATION)

    assert len(attempts) == 3
    assert delays == [1, 2]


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


def test_adapter_explains_reasoning_only_response(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("KEY", "secret")
    monkeypatch.setattr(
        "round_table.adapters.urlopen",
        lambda *args, **kwargs: FakeResponse(
            {
                "choices": [
                    {
                        "finish_reason": "length",
                        "message": {
                            "content": None,
                            "reasoning_content": "unfinished reasoning",
                        },
                    }
                ]
            }
        ),
    )
    adapter = OpenAICompatibleAdapter.from_settings(
        {"base_url": "https://provider.example", "api_key_env": "KEY"}, retries=0
    )

    with pytest.raises(AdapterResponseError) as raised:
        adapter.complete(INVOCATION)

    assert str(raised.value) == (
        "provider response contains reasoning but no message content "
        "(finish_reason: length)"
    )

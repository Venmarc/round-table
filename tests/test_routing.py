from round_table.adapters import (
    AdapterProviderError,
    AdapterTimeoutError,
    ProfileInvocation,
)
from round_table.routing import RouteExecutor, RoutesExhausted
from tests.fakes import ScriptedAdapter


def invocation():
    return ProfileInvocation("profile", "", (), {}, 1)


def executor(first, second="ok"):
    adapters = {
        "primary": ScriptedAdapter({"profile": first}),
        "fallback": ScriptedAdapter({"profile": second}),
    }
    policies = {
        "default": {
            "routes": [
                {"provider": "primary", "model": "one"},
                {"provider": "fallback", "model": "two"},
            ]
        }
    }
    return RouteExecutor(adapters, policies, {"primary": 1, "fallback": 1}), adapters


def test_retryable_provider_error_uses_ordered_fallback():
    routed, adapters = executor(
        AdapterProviderError("busy", status=503, retryable=True)
    )
    response = routed.complete("default", invocation())
    assert response.text == "ok"
    assert response.route.provider == "fallback"
    assert response.attempts[0].status == 503
    assert adapters["primary"].invocations[0].model == "one"
    assert adapters["fallback"].invocations[0].model == "two"


def test_timeout_and_unavailable_model_use_fallback():
    for error in (
        AdapterTimeoutError("late"),
        AdapterProviderError("gone", status=404),
    ):
        routed, _ = executor(error)
        assert routed.complete("default", invocation()).route.index == 1


def test_permanent_provider_error_stops_without_fallback():
    routed, adapters = executor(AdapterProviderError("bad", status=401))
    try:
        routed.complete("default", invocation())
    except AdapterProviderError as error:
        assert error.status == 401
    else:
        raise AssertionError("expected permanent error")
    assert not adapters["fallback"].invocations


def test_all_routes_failure_keeps_ordered_attempts():
    routed, _ = executor(
        AdapterTimeoutError("late"),
        AdapterProviderError("busy", status=429, retryable=True),
    )
    try:
        routed.complete("default", invocation())
    except RoutesExhausted as error:
        assert [item.provider for item in error.attempts] == ["primary", "fallback"]
    else:
        raise AssertionError("expected exhausted routes")

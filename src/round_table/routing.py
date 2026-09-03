from collections.abc import Mapping
from dataclasses import dataclass, replace
from threading import Semaphore

from .adapters import (
    AdapterProviderError,
    AdapterTimeoutError,
    ModelAdapter,
    ProfileInvocation,
)


@dataclass(frozen=True)
class Route:
    provider: str
    model: str
    index: int


@dataclass(frozen=True)
class RouteAttempt:
    provider: str
    model: str
    index: int
    kind: str
    message: str
    status: int | None = None


@dataclass(frozen=True)
class RouteResponse:
    text: str
    route: Route
    attempts: tuple[RouteAttempt, ...]


class RoutesExhausted(RuntimeError):
    def __init__(self, attempts: tuple[RouteAttempt, ...]) -> None:
        super().__init__(
            attempts[-1].message
            if attempts
            else "all configured provider routes failed"
        )
        self.attempts = attempts


class RouteExecutor:
    def __init__(
        self,
        adapters: Mapping[str, ModelAdapter],
        policies: Mapping[str, object],
        provider_limits: Mapping[str, int],
    ) -> None:
        self.adapters = adapters
        self.policies = policies
        self.semaphores = {
            name: Semaphore(limit) for name, limit in provider_limits.items()
        }

    def complete(
        self,
        policy: str,
        invocation: ProfileInvocation,
        route: Route | None = None,
    ) -> RouteResponse:
        configured = self.policies[policy]["routes"]
        routes = (
            [route]
            if route is not None
            else [
                Route(item["provider"], item["model"], index)
                for index, item in enumerate(configured)
            ]
        )
        attempts: list[RouteAttempt] = []
        for selected in routes:
            try:
                with self.semaphores[selected.provider]:
                    text = self.adapters[selected.provider].complete(
                        replace(invocation, model=selected.model)
                    )
                return RouteResponse(text, selected, tuple(attempts))
            except (AdapterTimeoutError, AdapterProviderError) as error:
                retryable = (
                    isinstance(error, AdapterTimeoutError)
                    or error.retryable
                    or error.status in {404, 410, 429, 500, 502, 503, 504}
                )
                if not retryable:
                    raise
                attempts.append(
                    RouteAttempt(
                        selected.provider,
                        selected.model,
                        selected.index,
                        "timeout"
                        if isinstance(error, AdapterTimeoutError)
                        else "provider_error",
                        _safe_message(error),
                        getattr(error, "status", None),
                    )
                )
        raise RoutesExhausted(tuple(attempts))


def _safe_message(error: Exception) -> str:
    return "".join(
        " " if char in "\r\n" or ord(char) < 32 else char for char in str(error)
    )[:500]

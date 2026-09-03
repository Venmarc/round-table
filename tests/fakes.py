from round_table.adapters import ProfileInvocation
from round_table.routing import RouteExecutor


class ScriptedAdapter:
    def __init__(
        self, scripts: dict[str, str | Exception | list[str | Exception]]
    ) -> None:
        self.scripts = {
            profile: list(value) if isinstance(value, list) else [value]
            for profile, value in scripts.items()
        }
        self.invocations: list[ProfileInvocation] = []

    def complete(self, invocation: ProfileInvocation) -> str:
        self.invocations.append(invocation)
        value = self.scripts[invocation.profile].pop(0)
        if isinstance(value, Exception):
            raise value
        return value


def scripted_executor(adapter: ScriptedAdapter) -> RouteExecutor:
    return RouteExecutor(
        {"provider": adapter},
        {"default": {"routes": [{"provider": "provider", "model": "model-id"}]}},
        {"provider": 4},
    )

from round_table.adapters import ProfileInvocation


class ScriptedAdapter:
    def __init__(self, scripts: dict[str, str | Exception]) -> None:
        self.scripts = scripts
        self.invocations: list[ProfileInvocation] = []

    def complete(self, invocation: ProfileInvocation) -> str:
        self.invocations.append(invocation)
        value = self.scripts[invocation.profile]
        if isinstance(value, Exception):
            raise value
        return value

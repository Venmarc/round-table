import json
from collections.abc import Mapping
from typing import Any

from .adapters import ModelAdapter, ProfileInvocation
from .profiles import ProfileLoadError, load_profile
from .validation import ProtocolValidationError, validate_artifact


class InvalidModelOutput(ValueError):
    def __init__(self, profile: str, message: str):
        super().__init__(f"{profile}: {message}")
        self.profile = profile


def invoke_profile(
    adapter: ModelAdapter,
    profile_config: Mapping[str, object],
    payload: Mapping[str, object],
    timeout_seconds: float,
) -> dict[str, Any]:
    name = profile_config.get("prompt")
    if not isinstance(name, str):
        raise ProfileLoadError("profile prompt must be a name")
    profile = load_profile(name)
    model = profile_config.get("model")
    if not isinstance(model, str) or not model:
        raise ProfileLoadError(f"profile {name!r} requires a model")
    generation = profile_config.get("generation", {})
    if not isinstance(generation, dict):
        raise ProfileLoadError(f"profile {name!r} generation must be an object")
    text = adapter.complete(
        ProfileInvocation(
            profile=name,
            model=model,
            messages=(
                {"role": "system", "content": profile.prompt},
                {"role": "user", "content": json.dumps(payload, sort_keys=True)},
            ),
            generation=generation,
            timeout_seconds=timeout_seconds,
        )
    )
    try:
        value = json.loads(text)
        if not isinstance(value, dict):
            raise ValueError("root must be an object")
        validate_artifact(profile.output_schema, value)
    except (json.JSONDecodeError, ValueError, ProtocolValidationError) as error:
        raise InvalidModelOutput(name, str(error)) from error
    return value

import json
import re
from collections.abc import Mapping
from dataclasses import dataclass
from typing import Any

from .adapters import (
    ProfileInvocation,
    ProgressCallback,
    ProgressEvent,
)
from .profiles import ProfileLoadError, load_output_example, load_profile
from .routing import Route, RouteAttempt, RouteExecutor
from .validation import load_schema, validation_errors

_JSON_FENCE = re.compile(r"^```(?:json)?\s*\n(?P<body>.*)\n```$", re.DOTALL)


class InvalidModelOutput(ValueError):
    def __init__(
        self,
        profile: str,
        phase: str,
        model: str,
        attempt: int,
        errors: list[dict[str, str]],
    ) -> None:
        message = "; ".join(f"{error['path']}: {error['message']}" for error in errors)
        super().__init__(f"{profile}: {message}")
        self.profile = profile
        self.phase = phase
        self.model = model
        self.attempt = attempt
        self.validation_errors = errors


def _strip_json_fence(text: str) -> str:
    stripped = text.strip()
    match = _JSON_FENCE.fullmatch(stripped)
    return match.group("body") if match else stripped


def _parse_and_validate(
    text: str, schema_name: str
) -> tuple[dict[str, Any] | None, list[dict[str, str]]]:
    try:
        value = json.loads(_strip_json_fence(text))
    except json.JSONDecodeError as error:
        return None, [{"path": "<root>", "message": str(error)}]
    if not isinstance(value, dict):
        return None, [{"path": "<root>", "message": "root must be an object"}]
    errors = validation_errors(schema_name, value)
    return (None, errors) if errors else (value, [])


def _repair_messages(
    profile_prompt: str,
    schema: dict[str, Any],
    invalid_text: str,
    errors: list[dict[str, str]],
) -> tuple[dict[str, str], dict[str, str]]:
    system = (
        f"{profile_prompt}\n\nCorrect the prior response to match this complete JSON "
        "Schema. Preserve supported meaning, correct only parsing and contract "
        "violations, and add no new claims or findings. Return corrected JSON only, "
        "with no Markdown fence or commentary.\n"
        f"{json.dumps(schema, sort_keys=True)}"
    )
    user = (
        "Invalid response:\n"
        f"{invalid_text}\n\nExact validation errors:\n"
        f"{json.dumps(errors, sort_keys=True)}"
    )
    return (
        {"role": "system", "content": system},
        {"role": "user", "content": user},
    )


@dataclass(frozen=True)
class ProfileResult:
    value: dict[str, Any]
    route: Route
    attempts: tuple[RouteAttempt, ...]


def invoke_profile(
    executor: RouteExecutor,
    profile_config: Mapping[str, object],
    payload: Mapping[str, object],
    timeout_seconds: float,
    progress: ProgressCallback | None = None,
) -> ProfileResult:
    name = profile_config.get("prompt")
    if not isinstance(name, str):
        raise ProfileLoadError("profile prompt must be a name")
    profile = load_profile(name)
    policy = profile_config.get("policy")
    if not isinstance(policy, str) or not policy:
        raise ProfileLoadError(f"profile {name!r} requires a policy")
    generation = profile_config.get("generation", {})
    if not isinstance(generation, dict):
        raise ProfileLoadError(f"profile {name!r} generation must be an object")

    schema = load_schema(profile.output_schema)
    example = load_output_example(profile.output_schema)
    system = (
        f"{profile.prompt}\n\nReturn JSON matching this complete JSON Schema:\n"
        f"{json.dumps(schema, sort_keys=True)}\n\nValid output example:\n"
        f"{json.dumps(example, sort_keys=True)}"
    )
    invocation = ProfileInvocation(
        profile=name,
        model="",
        messages=(
            {"role": "system", "content": system},
            {"role": "user", "content": json.dumps(payload, sort_keys=True)},
        ),
        generation=generation,
        timeout_seconds=timeout_seconds,
    )
    response = executor.complete(policy, invocation)
    text = response.text
    model = response.route.model
    value, errors = _parse_and_validate(text, profile.output_schema)
    if value is not None:
        return ProfileResult(value, response.route, response.attempts)

    if progress:
        progress(ProgressEvent("repair_started", name, model, "invalid model output"))
    repair = ProfileInvocation(
        profile=name,
        model=model,
        messages=_repair_messages(profile.prompt, schema, text, errors),
        generation=generation,
        timeout_seconds=timeout_seconds,
    )
    repaired_text = executor.complete(policy, repair, route=response.route).text
    value, repair_errors = _parse_and_validate(repaired_text, profile.output_schema)
    if value is not None:
        if progress:
            progress(ProgressEvent("repair_succeeded", name, model, "output repaired"))
        return ProfileResult(value, response.route, response.attempts)

    if progress:
        progress(ProgressEvent("repair_failed", name, model, "invalid repaired output"))
    raise InvalidModelOutput(name, profile.phase, model, 2, repair_errors)

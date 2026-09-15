import json
from copy import deepcopy
from dataclasses import dataclass
from importlib.resources import files
from typing import Any


class ProfileLoadError(ValueError):
    """Raised when a packaged profile cannot be loaded."""


@dataclass(frozen=True)
class ProfileDefinition:
    name: str
    phase: str
    prompt: str
    output_schema: str


def load_profile(name: str) -> ProfileDefinition:
    package = files("round_table.profiles")
    try:
        manifest = json.loads(
            package.joinpath("manifest.json").read_text(encoding="utf-8")
        )
        entry: dict[str, Any] = manifest[name]
        prompt = package.joinpath(entry["prompt"]).read_text(encoding="utf-8")
        profile = ProfileDefinition(
            name=name,
            phase=entry["phase"],
            prompt=prompt,
            output_schema=entry["output_schema"],
        )
    except (KeyError, TypeError, ValueError, OSError, json.JSONDecodeError) as error:
        raise ProfileLoadError(f"Unable to load profile {name!r}") from error
    return profile


def load_output_example(schema_name: str) -> dict[str, Any]:
    package = files("round_table.profiles")
    try:
        examples = json.loads(
            package.joinpath("examples.json").read_text(encoding="utf-8")
        )
        example: dict[str, Any] = examples[schema_name]
    except (KeyError, TypeError, ValueError, OSError, json.JSONDecodeError) as error:
        raise ProfileLoadError(
            f"Unable to load output example {schema_name!r}"
        ) from error
    return deepcopy(example)

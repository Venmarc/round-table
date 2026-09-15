from pathlib import Path
from typing import Any

import yaml

from round_table.validation import validate_artifact


class ConfigLoadError(ValueError):
    """Raised when configuration cannot be parsed into a mapping."""


def load_config(path: str | Path) -> dict[str, Any]:
    config_path = Path(path)
    try:
        value = yaml.safe_load(config_path.read_text(encoding="utf-8"))
    except (OSError, yaml.YAMLError) as error:
        raise ConfigLoadError(str(error)) from error
    if not isinstance(value, dict):
        raise ConfigLoadError("Configuration root must be a mapping")
    validate_artifact("config", value)
    return value


def validate_runtime_config(config: dict[str, Any]) -> None:
    profiles = [config["profiles"]["extractor"], *config["profiles"]["reviewers"]]
    synthesizer = config["profiles"].get("synthesizer")
    if synthesizer:
        profiles.append(synthesizer)
    for profile in profiles:
        forbidden = {"model", "messages"} & set(profile.get("generation", {}))
        if forbidden:
            keys = ", ".join(sorted(forbidden))
            raise ConfigLoadError(
                f"generation must not override transport keys: {keys}"
            )

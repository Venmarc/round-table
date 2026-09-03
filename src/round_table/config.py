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
        policy = profile.get("policy")
        if not isinstance(policy, str) or policy not in config["policies"]:
            raise ConfigLoadError(f"unknown profile policy: {policy}")
        forbidden = {"model", "messages"} & set(profile.get("generation", {}))
        if forbidden:
            keys = ", ".join(sorted(forbidden))
            raise ConfigLoadError(
                f"generation must not override transport keys: {keys}"
            )
    for name, provider in config["providers"].items():
        if provider["settings"]["max_concurrency"] < 1:
            raise ConfigLoadError(f"provider {name} max_concurrency must be positive")
    for policy_name, policy in config["policies"].items():
        seen = set()
        for route in policy["routes"]:
            provider = route["provider"]
            if provider not in config["providers"]:
                raise ConfigLoadError(
                    f"policy {policy_name} references unknown provider {provider}"
                )
            pair = (provider, route["model"])
            if pair in seen:
                raise ConfigLoadError(
                    f"policy {policy_name} repeats route {provider}/{route['model']}"
                )
            seen.add(pair)

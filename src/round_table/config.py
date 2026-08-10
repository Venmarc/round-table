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

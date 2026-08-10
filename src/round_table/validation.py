import json
from importlib.resources import files
from typing import Any

from jsonschema import Draft202012Validator

SCHEMA_NAMES = {
    "config",
    "request",
    "requirements",
    "findings",
    "result",
    "synthesis",
}


class ProtocolValidationError(ValueError):
    """Raised when a value violates a Round Table protocol schema."""


def load_schema(schema_name: str) -> dict[str, Any]:
    if schema_name not in SCHEMA_NAMES:
        raise ValueError(f"Unknown schema: {schema_name}")
    resource = files("round_table.schemas").joinpath(f"{schema_name}.schema.json")
    return json.loads(resource.read_text(encoding="utf-8"))


def validate_artifact(schema_name: str, value: object) -> None:
    schema = load_schema(schema_name)
    validator = Draft202012Validator(schema)
    errors = sorted(validator.iter_errors(value), key=lambda error: list(error.path))
    if errors:
        details = "; ".join(
            f"{'/'.join(map(str, error.path)) or '<root>'}: {error.message}"
            for error in errors
        )
        raise ProtocolValidationError(details)

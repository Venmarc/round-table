import argparse
import copy
import json
import os
import sys
from collections.abc import Sequence
from pathlib import Path
from typing import Any
from unicodedata import category
from urllib.parse import urlparse

from .adapters import (
    AdapterConfigurationError,
    OpenAICompatibleAdapter,
    ProgressEvent,
)
from .config import ConfigLoadError, load_config, validate_runtime_config
from .pipeline import run_review
from .profiles import ProfileLoadError, load_profile
from .routing import RouteExecutor
from .validation import ProtocolValidationError, validate_artifact

_PLACEHOLDERS = {
    "replace-with-your-model",
    "provider.example",
    "ROUND_TABLE_API_KEY",
}


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="round-table")
    subparsers = parser.add_subparsers(dest="command", required=True)
    review = subparsers.add_parser("review")
    review.add_argument("--config", required=True)
    review.add_argument("--request", required=True)
    args = parser.parse_args(argv)
    secrets: list[str] = []
    try:
        config = load_config(args.config)
        request = _load_request(args.request)
        _preflight(config, request)
        secrets = [
            os.environ[provider["settings"]["api_key_env"]]
            for provider in config["providers"].values()
        ]

        def print_progress(event: ProgressEvent) -> None:
            detail = _safe_text(event.detail, secrets)
            profile = _safe_text(event.profile, secrets)
            model = _safe_text(event.model, secrets)
            print(
                f"round-table: {event.kind}: {profile} ({model}): {detail}",
                file=sys.stderr,
            )

        adapters = {
            name: OpenAICompatibleAdapter.from_settings(
                provider["settings"],
                retries=config["execution"]["retries"],
                progress=print_progress,
            )
            for name, provider in config["providers"].items()
        }
        executor = RouteExecutor(
            adapters,
            config["policies"],
            {
                name: provider["settings"]["max_concurrency"]
                for name, provider in config["providers"].items()
            },
        )
        outcome = run_review(config, request, executor, progress=print_progress)
        result = _redact_value(outcome.result, secrets)
        markdown = _safe_artifact(outcome.markdown, secrets)
        paths = _write_outputs(config, result, markdown)
        if outcome.result["status"] == "failed":
            for path in paths:
                print(f"round-table: wrote {path}", file=sys.stderr)
            for failure in result["role_failures"]:
                print(
                    "round-table: "
                    f"{_safe_text(failure['profile'], secrets)}: "
                    f"{_safe_text(failure['message'], secrets)}",
                    file=sys.stderr,
                )
            return 2
    except (
        OSError,
        ValueError,
        RuntimeError,
        ConfigLoadError,
        ProtocolValidationError,
        AdapterConfigurationError,
    ) as error:
        print(f"round-table: {_safe_text(error, secrets)}", file=sys.stderr)
        return 2
    print(paths[0])
    return 0


def _load_request(path: str) -> dict[str, Any]:
    value = json.loads(Path(path).read_text(encoding="utf-8"))
    if not isinstance(value, dict):
        raise ValueError("Request root must be an object")
    validate_artifact("request", value)
    return value


def _preflight(config: dict[str, Any], request: dict[str, Any]) -> None:
    del request
    validate_runtime_config(config)
    values = []
    for name, provider in config["providers"].items():
        settings = provider["settings"]
        base_url = settings.get("base_url")
        api_key_env = settings.get("api_key_env")
        parsed = urlparse(base_url)
        if parsed.scheme not in {"http", "https"} or not parsed.netloc:
            raise ConfigLoadError(f"provider {name} base_url must be an HTTP(S) URL")
        values.extend([base_url, api_key_env])
    profiles = [config["profiles"]["extractor"], *config["profiles"]["reviewers"]]
    synthesizer = config["profiles"].get("synthesizer")
    if synthesizer:
        profiles.append(synthesizer)
    values.extend(
        route["model"]
        for policy in config["policies"].values()
        for route in policy["routes"]
    )
    if any(placeholder in value for placeholder in _PLACEHOLDERS for value in values):
        raise ConfigLoadError("configuration contains an example placeholder")
    for name, provider in config["providers"].items():
        api_key_env = provider["settings"]["api_key_env"]
        if not os.environ.get(api_key_env):
            raise AdapterConfigurationError(
                f"provider {name}: environment variable {api_key_env} is not set"
            )
    expected_phases = ["extract"] + ["review"] * len(config["profiles"]["reviewers"])
    if synthesizer:
        expected_phases.append("synthesize")
    for profile, expected in zip(profiles, expected_phases, strict=True):
        definition = load_profile(profile["prompt"])
        if definition.phase != expected:
            raise ProfileLoadError(
                f"profile {definition.name!r} cannot run in phase {expected!r}"
            )


def _safe_text(value: object, secrets: list[str]) -> str:
    text = "".join(
        " " if category(character) == "Cc" and character != "\t" else character
        for character in str(value)
    )
    for secret in secrets:
        if secret:
            text = text.replace(secret, "[REDACTED]")
    return text


def _redact_value(value: dict[str, Any], secrets: list[str]) -> dict[str, Any]:
    def redact(item: object) -> object:
        if isinstance(item, dict):
            return {key: redact(child) for key, child in item.items()}
        if isinstance(item, list):
            return [redact(child) for child in item]
        if isinstance(item, str):
            return _safe_text(item, secrets)
        return copy.deepcopy(item)

    result = redact(value)
    assert isinstance(result, dict)
    return result


def _safe_artifact(markdown: str, secrets: list[str]) -> str:
    for secret in secrets:
        if secret:
            markdown = markdown.replace(secret, "[REDACTED]")
    return markdown


def _write_outputs(
    config: dict[str, Any], result: dict[str, Any], markdown: str
) -> list[Path]:
    directory = Path(config["output"]["directory"])
    directory.mkdir(parents=True, exist_ok=True)
    request_id = result["request_id"]
    values = [(directory / f"{request_id}.md", markdown)]
    if config["output"]["retain_json"]:
        values.append(
            (
                directory / f"{request_id}.json",
                json.dumps(result, indent=2, sort_keys=True) + "\n",
            )
        )
    temporary: list[tuple[Path, Path]] = []
    try:
        for destination, text in values:
            temp = destination.with_name(f".{destination.name}.tmp")
            temp.write_text(text, encoding="utf-8")
            temporary.append((temp, destination))
        for temp, destination in temporary:
            temp.replace(destination)
    finally:
        for temp, _ in temporary:
            temp.unlink(missing_ok=True)
    return [destination for destination, _ in values]


if __name__ == "__main__":
    raise SystemExit(main())

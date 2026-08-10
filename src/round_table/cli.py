import argparse
import json
import sys
from collections.abc import Sequence
from pathlib import Path
from typing import Any

from .adapters import AdapterConfigurationError, OpenAICompatibleAdapter
from .config import ConfigLoadError, load_config
from .pipeline import run_review
from .validation import ProtocolValidationError, validate_artifact


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="round-table")
    subparsers = parser.add_subparsers(dest="command", required=True)
    review = subparsers.add_parser("review")
    review.add_argument("--config", required=True)
    review.add_argument("--request", required=True)
    args = parser.parse_args(argv)
    try:
        config = load_config(args.config)
        request = _load_request(args.request)
        if config["adapter"]["type"] != "openai-compatible":
            raise ConfigLoadError("unsupported adapter type")
        adapter = OpenAICompatibleAdapter.from_settings(
            config["adapter"]["settings"], retries=config["execution"]["retries"]
        )
        outcome = run_review(config, request, adapter)
        if outcome.result["status"] == "failed":
            raise RuntimeError("review failed")
        paths = _write_outputs(config, outcome.result, outcome.markdown)
    except (
        OSError,
        ValueError,
        RuntimeError,
        ConfigLoadError,
        ProtocolValidationError,
        AdapterConfigurationError,
    ) as error:
        print(f"round-table: {error}", file=sys.stderr)
        return 2
    print(paths[0])
    return 0


def _load_request(path: str) -> dict[str, Any]:
    value = json.loads(Path(path).read_text(encoding="utf-8"))
    if not isinstance(value, dict):
        raise ValueError("Request root must be an object")
    validate_artifact("request", value)
    return value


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

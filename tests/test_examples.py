import json
from pathlib import Path

import pytest

from round_table.config import load_config
from round_table.validation import validate_artifact

EXAMPLES = [
    ("request", "examples/consolidate/request.json"),
    ("request", "examples/plan-review/request.json"),
    ("request", "examples/audit/request.json"),
    ("requirements", "examples/shared/requirements.json"),
    ("findings", "examples/shared/findings.json"),
    ("result", "examples/shared/result.json"),
]


@pytest.mark.parametrize(("schema_name", "path"), EXAMPLES)
def test_example_matches_protocol(schema_name: str, path: str) -> None:
    value = json.loads(Path(path).read_text(encoding="utf-8"))
    validate_artifact(schema_name, value)


def test_provider_examples_are_complete_runtime_configurations() -> None:
    paths = sorted(Path("examples/providers").glob("*.yaml"))

    assert paths
    for path in paths:
        config = load_config(path)
        settings = config["adapter"]["settings"]
        profiles = [
            config["profiles"]["extractor"],
            *config["profiles"]["reviewers"],
            config["profiles"]["synthesizer"],
        ]
        assert settings["base_url"].startswith("https://")
        assert settings["api_key_env"] not in {"ROUND_TABLE_API_KEY", "KEY"}
        assert all(
            profile["model"] != "replace-with-your-model" for profile in profiles
        )

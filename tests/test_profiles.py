import pytest

from round_table import profiles
from round_table.profiles import ProfileLoadError, load_profile
from round_table.validation import validate_artifact


@pytest.mark.parametrize(
    ("name", "phase", "output_schema"),
    [
        ("detail-hawk", "extract", "requirements"),
        ("consistency-auditor", "review", "findings"),
        ("edge-case-devil", "review", "findings"),
        ("synthesizer", "synthesize", "synthesis"),
    ],
)
def test_loads_packaged_profile(name: str, phase: str, output_schema: str) -> None:
    profile = load_profile(name)

    assert profile.name == name
    assert profile.phase == phase
    assert profile.output_schema == output_schema
    assert "protocol_version" in profile.prompt


@pytest.mark.parametrize(
    "forbidden",
    [
        "@synthesizer",
        "cli-shared-context",
        "AGY",
        "mode: subagent",
        "permission:",
        "model:",
        "/10",
    ],
)
def test_prompts_are_runtime_neutral(forbidden: str) -> None:
    prompts = "\n".join(
        load_profile(name).prompt
        for name in (
            "detail-hawk",
            "consistency-auditor",
            "edge-case-devil",
            "synthesizer",
        )
    )

    assert forbidden not in prompts


def test_rejects_unknown_profile() -> None:
    with pytest.raises(ProfileLoadError, match="unknown-profile"):
        load_profile("unknown-profile")


@pytest.mark.parametrize("schema_name", ["requirements", "findings", "synthesis"])
def test_packaged_output_examples_are_valid_and_independent(schema_name: str) -> None:
    example = profiles.load_output_example(schema_name)
    validate_artifact(schema_name, example)

    example["request_id"] = "RUN-CHANGED"
    assert profiles.load_output_example(schema_name)["request_id"] == "RUN-EXAMPLE"

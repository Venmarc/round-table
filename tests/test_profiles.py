import pytest

from round_table.profiles import ProfileLoadError, load_profile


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

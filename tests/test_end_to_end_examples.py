import json
from pathlib import Path

import pytest

from round_table.cli import main
from round_table.config import load_config
from round_table.pipeline import RunOutcome, run_review
from round_table.validation import validate_artifact
from tests.fakes import ScriptedAdapter, scripted_executor


@pytest.mark.parametrize("name", ["code-review", "event-plan"])
def test_example_runs(name: str) -> None:
    root = Path("examples") / name
    request = json.loads((root / "request.json").read_text())
    scripts = {
        "detail-hawk": (root / "responses/requirements.json").read_text(),
        "consistency-auditor": (
            root / "responses/consistency-auditor.json"
        ).read_text(),
        "edge-case-devil": (root / "responses/edge-case-devil.json").read_text(),
        "synthesizer": (root / "responses/synthesis.json").read_text(),
    }
    outcome = run_review(
        load_config(root / "config.yaml"),
        request,
        scripted_executor(ScriptedAdapter(scripts)),
    )
    validate_artifact("result", outcome.result)
    assert outcome.result["complete"] is True
    assert outcome.result["status"] in {"approved", "changes_requested"}
    assert outcome.markdown.startswith("# Round Table Review:")
    assert "Role Failures" not in outcome.markdown


def test_provider_fixture_passes_cli_preflight_and_writes_outputs(
    tmp_path, monkeypatch
) -> None:
    config = load_config("examples/providers/nvidia-stepfun.yaml")
    config["output"]["directory"] = str(tmp_path / "results")
    config_path = tmp_path / "provider.yaml"
    config_path.write_text(
        Path("examples/providers/nvidia-stepfun.yaml")
        .read_text()
        .replace(".round-table/results", str(tmp_path / "results"))
    )
    monkeypatch.setenv("NVIDIA_API_KEY", "test-secret")
    monkeypatch.setattr(
        "round_table.cli.OpenAICompatibleAdapter.from_settings",
        lambda *args, **kwargs: object(),
    )
    result = {
        "protocol_version": "1.0",
        "request_id": "RUN-AUDIT-001",
        "status": "approved",
        "complete": True,
        "findings": [],
        "role_failures": [],
        "omitted_sources": [],
    }
    monkeypatch.setattr(
        "round_table.cli.run_review",
        lambda *args, **kwargs: RunOutcome(result, "# Complete\n", None),
    )

    exit_code = main(
        [
            "review",
            "--config",
            str(config_path),
            "--request",
            "examples/audit/request.json",
        ]
    )

    assert exit_code == 0
    assert (tmp_path / "results/RUN-AUDIT-001.md").read_text() == "# Complete\n"

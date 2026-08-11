import json
from pathlib import Path

import pytest

from round_table.config import load_config
from round_table.pipeline import run_review
from round_table.validation import validate_artifact
from tests.fakes import ScriptedAdapter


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
        load_config(root / "config.yaml"), request, ScriptedAdapter(scripts)
    )
    validate_artifact("result", outcome.result)
    assert outcome.result["complete"] is True
    assert outcome.result["status"] in {"approved", "changes_requested"}
    assert outcome.markdown.startswith("# Round Table Review:")
    assert "Role Failures" not in outcome.markdown

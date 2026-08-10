import json

from round_table.cli import main
from round_table.pipeline import RunOutcome


def test_review_writes_markdown_and_json(tmp_path, monkeypatch, capsys):
    config = tmp_path / "config.yaml"
    request = tmp_path / "request.json"
    output = tmp_path / "out"
    config.write_text(f'''protocol_version: "1.0"
adapter:
  type: openai-compatible
  settings: {{base_url: https://provider.example, api_key_env: KEY}}
profiles:
  extractor: {{prompt: detail-hawk, model: model, required: true}}
  reviewers: []
  synthesizer: null
execution: {{timeout_seconds: 30, retries: 0, concurrency: 1, strict: false}}
policy: {{changes_requested_at: high}}
output: {{directory: "{output}", retain_json: true}}
''')
    request.write_text(
        json.dumps(
            {
                "protocol_version": "1.0",
                "request_id": "RUN-001",
                "intent": "consolidate",
                "instruction": "Review",
                "sources": [],
                "requested_profiles": [],
            }
        )
    )
    monkeypatch.setattr(
        "round_table.cli.OpenAICompatibleAdapter.from_settings",
        lambda *args, **kwargs: object(),
    )
    result = {
        "protocol_version": "1.0",
        "request_id": "RUN-001",
        "status": "approved",
        "complete": True,
        "findings": [],
        "role_failures": [],
        "omitted_sources": [],
    }
    monkeypatch.setattr(
        "round_table.cli.run_review",
        lambda *args: RunOutcome(result, "# Report\n", None),
    )
    assert main(["review", "--config", str(config), "--request", str(request)]) == 0
    assert (output / "RUN-001.md").read_text() == "# Report\n"
    assert json.loads((output / "RUN-001.json").read_text()) == result
    assert str(output / "RUN-001.md") in capsys.readouterr().out


def test_invalid_request_returns_two(tmp_path, capsys):
    request = tmp_path / "request.json"
    request.write_text("not json")
    assert main(["review", "--config", "missing", "--request", str(request)]) == 2
    assert capsys.readouterr().err

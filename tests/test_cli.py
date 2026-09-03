import json

from round_table.adapters import ProgressEvent
from round_table.cli import main
from round_table.pipeline import RunOutcome


def write_valid_cli_inputs(tmp_path, retain_json=True):
    config = tmp_path / "config.yaml"
    request = tmp_path / "request.json"
    output = tmp_path / "out"
    config.write_text(
        f'''protocol_version: "1.1"
providers:
  provider:
    type: openai-compatible
    settings: {{base_url: https://api.test/v1, api_key_env: KEY, max_concurrency: 1}}
policies:
  default:
    routes: [{{provider: provider, model: model}}]
profiles:
  extractor: {{prompt: detail-hawk, policy: default, required: true}}
  reviewers: []
  synthesizer: null
execution: {{timeout_seconds: 30, retries: 0, concurrency: 1, strict: false}}
policy: {{changes_requested_at: high}}
output: {{directory: "{output}", retain_json: {str(retain_json).lower()}}}
'''
    )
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
    return config, request, output


def test_review_writes_markdown_and_json(tmp_path, monkeypatch, capsys):
    config, request, output = write_valid_cli_inputs(tmp_path)
    monkeypatch.setenv("KEY", "secret")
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
        lambda *args, **kwargs: RunOutcome(result, "# Report\n", None),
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


def test_failed_review_writes_diagnostic_artifacts(tmp_path, monkeypatch, capsys):
    config, request, output = write_valid_cli_inputs(tmp_path)
    monkeypatch.setenv("KEY", "secret")
    monkeypatch.setattr(
        "round_table.cli.OpenAICompatibleAdapter.from_settings",
        lambda *args, **kwargs: object(),
    )
    failed = {
        "protocol_version": "1.0",
        "request_id": "RUN-001",
        "status": "failed",
        "complete": False,
        "findings": [],
        "role_failures": [
            {
                "profile": "detail-hawk",
                "phase": "extract",
                "model": "model",
                "kind": "invalid_output",
                "message": "bad",
                "required": True,
            }
        ],
        "omitted_sources": [],
    }
    monkeypatch.setattr(
        "round_table.cli.run_review",
        lambda *args, **kwargs: RunOutcome(failed, "# Failed\n", None),
    )

    assert main(["review", "--config", str(config), "--request", str(request)]) == 2
    assert (output / "RUN-001.md").read_text() == "# Failed\n"
    assert json.loads((output / "RUN-001.json").read_text())["complete"] is False
    stderr = capsys.readouterr().err
    assert str(output / "RUN-001.md") in stderr
    assert "detail-hawk" in stderr


def test_placeholder_config_fails_before_adapter_creation(
    tmp_path, monkeypatch, capsys
):
    request = tmp_path / "request.json"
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
    called = []
    monkeypatch.setattr(
        "round_table.cli.OpenAICompatibleAdapter.from_settings",
        lambda *args, **kwargs: called.append(1),
    )

    assert (
        main(
            [
                "review",
                "--config",
                "round-table.example.yaml",
                "--request",
                str(request),
            ]
        )
        == 2
    )
    assert not called
    assert "placeholder" in capsys.readouterr().err


def test_progress_and_errors_are_single_line_and_secret_safe(
    tmp_path, monkeypatch, capsys
):
    config, request, output = write_valid_cli_inputs(tmp_path)
    secret = "live-secret-value"
    monkeypatch.setenv("KEY", secret)
    monkeypatch.setattr(
        "round_table.cli.OpenAICompatibleAdapter.from_settings",
        lambda *args, **kwargs: object(),
    )
    failed = {
        "protocol_version": "1.0",
        "request_id": "RUN-001",
        "status": "failed",
        "complete": False,
        "findings": [],
        "role_failures": [
            {
                "profile": "detail-hawk",
                "kind": "provider_error",
                "message": f"failed\nAuthorization: {secret}\x00",
                "required": True,
            }
        ],
        "omitted_sources": [],
    }

    def fail_review(*args, progress=None, **kwargs):
        progress(ProgressEvent("profile_started", "detail-hawk", "model", "start\nnow"))
        return RunOutcome(failed, f"# Failed\n\n{secret}\n", None)

    monkeypatch.setattr("round_table.cli.run_review", fail_review)

    assert main(["review", "--config", str(config), "--request", str(request)]) == 2
    captured = capsys.readouterr()
    assert secret not in captured.err
    assert "start now" in captured.err
    assert secret not in (output / "RUN-001.md").read_text()
    assert secret not in (output / "RUN-001.json").read_text()


def test_cli_redacts_secrets_from_model_derived_json_fields(tmp_path, monkeypatch):
    config, request, output = write_valid_cli_inputs(tmp_path)
    secret = "model-echoed-secret"
    monkeypatch.setenv("KEY", secret)
    monkeypatch.setattr(
        "round_table.cli.OpenAICompatibleAdapter.from_settings",
        lambda *args, **kwargs: object(),
    )
    result = {
        "protocol_version": "1.0",
        "request_id": "RUN-001",
        "status": "changes_requested",
        "complete": True,
        "findings": [
            {
                "id": "FND-001",
                "type": "observed",
                "severity": "high",
                "confidence": "high",
                "claim": secret + "\u009bunsafe",
                "evidence": [{"source_id": "SRC-001", "quote": secret}],
                "source_profile": "reviewer",
                "requirement_ids": [],
                "recommendation": secret,
            }
        ],
        "role_failures": [],
        "omitted_sources": [],
    }
    monkeypatch.setattr(
        "round_table.cli.run_review",
        lambda *args, **kwargs: RunOutcome(result, secret + "\n", None),
    )

    assert main(["review", "--config", str(config), "--request", str(request)]) == 0
    assert secret not in (output / "RUN-001.md").read_text()
    assert secret not in (output / "RUN-001.json").read_text()
    assert "\u009b" not in (output / "RUN-001.json").read_text()

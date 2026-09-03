import json

from round_table.adapters import AdapterProviderError, AdapterTimeoutError
from round_table.pipeline import run_review
from tests.fakes import ScriptedAdapter, scripted_executor


def config() -> dict:
    def profile(prompt: str, required: bool) -> dict:
        return {
            "prompt": prompt,
            "policy": "default",
            "required": required,
            "generation": {"temperature": 0},
        }

    return {
        "protocol_version": "1.1",
        "providers": {
            "provider": {
                "type": "openai-compatible",
                "settings": {
                    "base_url": "https://provider.example",
                    "api_key_env": "KEY",
                    "max_concurrency": 4,
                },
            }
        },
        "policies": {
            "default": {"routes": [{"provider": "provider", "model": "model"}]}
        },
        "profiles": {
            "extractor": profile("detail-hawk", True),
            "reviewers": [
                profile("consistency-auditor", False),
                profile("edge-case-devil", False),
            ],
            "synthesizer": profile("synthesizer", False),
        },
        "execution": {
            "timeout_seconds": 30,
            "retries": 0,
            "concurrency": 2,
            "strict": False,
        },
        "policy": {"changes_requested_at": "high"},
        "output": {"directory": "out", "retain_json": False},
    }


def request(intent="consolidate") -> dict:
    return {
        "protocol_version": "1.0",
        "request_id": "RUN-001",
        "intent": intent,
        "instruction": "Review this.",
        "sources": [
            {
                "id": "SRC-001",
                "kind": "instruction",
                "label": "Brief",
                "content": "Must work.",
            }
        ],
        "requested_profiles": [],
    }


REQUIREMENTS = {
    "protocol_version": "1.0",
    "request_id": "RUN-001",
    "requirements": [
        {
            "id": "REQ-001",
            "statement": "Must work.",
            "type": "constraint",
            "provenance": [{"source_id": "SRC-001", "quote": "Must work."}],
            "ambiguity": None,
            "conflicts_with": [],
        }
    ],
}


def findings(profile, finding_id="FND-001"):
    return {
        "protocol_version": "1.0",
        "request_id": "RUN-001",
        "profile": profile,
        "findings": [
            {
                "id": finding_id,
                "type": "observed",
                "severity": "high",
                "confidence": "high",
                "claim": "It fails.",
                "evidence": [{"source_id": "SRC-001", "quote": "Must work."}],
                "source_profile": profile,
                "requirement_ids": ["REQ-001"],
                "recommendation": "Fix it.",
            }
        ],
    }


def complete_adapter() -> ScriptedAdapter:
    return scripted_executor(
        ScriptedAdapter(
            {
                "detail-hawk": json.dumps(REQUIREMENTS),
                "consistency-auditor": json.dumps(findings("consistency-auditor")),
                "edge-case-devil": json.dumps(findings("edge-case-devil")),
                "synthesizer": json.dumps(
                    {
                        "protocol_version": "1.0",
                        "request_id": "RUN-001",
                        "summary": "Fix it.",
                        "finding_order": ["FND-001", "FND-002"],
                        "groups": [],
                    }
                ),
            }
        )
    )


def test_run_review_merges_reviewers_deterministically():
    adapter = ScriptedAdapter(
        {
            "detail-hawk": json.dumps(REQUIREMENTS),
            "consistency-auditor": json.dumps(findings("consistency-auditor")),
            "edge-case-devil": json.dumps(findings("edge-case-devil")),
            "synthesizer": json.dumps(
                {
                    "protocol_version": "1.0",
                    "request_id": "RUN-001",
                    "summary": "Fix it.",
                    "finding_order": ["FND-001", "FND-002"],
                    "groups": [{"heading": "Issues", "finding_ids": ["FND-001"]}],
                }
            ),
        }
    )
    executor = scripted_executor(adapter)
    outcome = run_review(config(), request(), executor)
    assert adapter.invocations[0].profile == "detail-hawk"
    assert {call.profile for call in adapter.invocations[1:3]} == {
        "consistency-auditor",
        "edge-case-devil",
    }
    assert adapter.invocations[-1].profile == "synthesizer"
    assert outcome.result["status"] == "changes_requested"
    assert outcome.result["complete"] is True
    assert [item["id"] for item in outcome.result["findings"]] == ["FND-001", "FND-002"]


def test_run_review_emits_phase_progress() -> None:
    events = []

    outcome = run_review(
        config(), request(), complete_adapter(), progress=events.append
    )

    assert outcome.result["status"] == "changes_requested"
    kinds = [event.kind for event in events]
    assert kinds[0] == "preflight"
    assert kinds[-1] == "report_ready"
    assert kinds.count("profile_started") == 4
    assert kinds.count("profile_completed") == 4


def test_invalid_output_failure_contains_model_and_validation_errors() -> None:
    adapter = ScriptedAdapter({"detail-hawk": ["{}", "{}"]})

    outcome = run_review(config(), request(), scripted_executor(adapter))

    failure = outcome.result["role_failures"][0]
    assert failure["phase"] == "extract"
    assert failure["model"] == "model-id"
    assert failure["attempt"] == 2
    assert failure["validation_errors"]


def test_provider_error_is_sanitized_in_result_and_report() -> None:
    adapter = ScriptedAdapter(
        {
            "detail-hawk": AdapterProviderError(
                "provider failed\nAuthorization: secret\x00", status=503, retryable=True
            )
        }
    )

    outcome = run_review(config(), request(), scripted_executor(adapter))

    message = outcome.result["role_failures"][0]["message"]
    assert message == "provider failed Authorization: secret "
    assert "\nAuthorization" not in outcome.markdown
    assert "\x00" not in outcome.markdown


def test_missing_plan_short_circuits_model_calls():
    adapter = ScriptedAdapter({})
    outcome = run_review(config(), request("plan_review"), scripted_executor(adapter))
    assert outcome.result["status"] == "insufficient_context"
    assert not adapter.invocations


def test_extraction_failure_is_fatal():
    adapter = ScriptedAdapter({"detail-hawk": AdapterTimeoutError("late")})
    outcome = run_review(config(), request(), scripted_executor(adapter))
    assert outcome.result["status"] == "failed"
    assert outcome.result["role_failures"][0]["kind"] == "timeout"
    assert len(adapter.invocations) == 1


def test_optional_reviewer_failure_is_partial():
    adapter = ScriptedAdapter(
        {
            "detail-hawk": json.dumps(REQUIREMENTS),
            "consistency-auditor": json.dumps(findings("consistency-auditor")),
            "edge-case-devil": AdapterTimeoutError("late"),
            "synthesizer": json.dumps(
                {
                    "protocol_version": "1.0",
                    "request_id": "RUN-001",
                    "summary": "Fix it.",
                    "finding_order": ["FND-001"],
                    "groups": [],
                }
            ),
        }
    )
    outcome = run_review(config(), request(), scripted_executor(adapter))
    assert outcome.result["status"] == "changes_requested"
    assert outcome.result["complete"] is False
    assert "edge-case-devil" in outcome.markdown


def test_all_reviewers_failing_never_approves() -> None:
    adapter = ScriptedAdapter(
        {
            "detail-hawk": json.dumps(REQUIREMENTS),
            "consistency-auditor": AdapterTimeoutError("late"),
            "edge-case-devil": AdapterTimeoutError("late"),
        }
    )

    outcome = run_review(config(), request(), scripted_executor(adapter))

    assert outcome.result["status"] == "failed"
    assert outcome.result["complete"] is False


def test_required_reviewer_failure_is_fatal_only_in_strict_mode():
    value = config()
    value["profiles"]["reviewers"][1]["required"] = True
    value["execution"]["strict"] = True
    adapter = ScriptedAdapter(
        {
            "detail-hawk": json.dumps(REQUIREMENTS),
            "consistency-auditor": json.dumps(findings("consistency-auditor")),
            "edge-case-devil": AdapterTimeoutError("late"),
            "synthesizer": "unused",
        }
    )
    assert (
        run_review(value, request(), scripted_executor(adapter)).result["status"]
        == "failed"
    )

import json

from round_table.adapters import AdapterProviderError, AdapterTimeoutError
from round_table.pipeline import build_task_briefing, run_review
from tests.fakes import ScriptedAdapter


def config() -> dict:
    def profile(prompt: str, required: bool) -> dict:
        return {
            "prompt": prompt,
            "model": "model",
            "required": required,
            "generation": {"temperature": 0},
        }

    return {
        "protocol_version": "1.0",
        "adapter": {
            "type": "openai-compatible",
            "settings": {"base_url": "https://provider.example", "api_key_env": "KEY"},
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
    return ScriptedAdapter(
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


def test_fallback_briefing_is_deterministic_and_role_specific() -> None:
    profile = config()["profiles"]["reviewers"][0]

    first = build_task_briefing(request(), REQUIREMENTS, profile)
    second = build_task_briefing(request(), REQUIREMENTS, profile)

    assert first == second
    text, source = first
    assert source == "fallback"
    assert "Review intent: consolidate" in text
    assert "Review this." in text
    assert "Brief (instruction)" in text
    assert "Target artifact: findings" in text
    assert "Canonical requirement count: 1" in text
    assert "Active role: consistency-auditor" in text
    assert "guidance, not evidence" in text


def test_host_briefing_overrides_fallback_for_only_matching_profile() -> None:
    value = request()
    value["task_briefings"] = {"consistency-auditor": "Audit line-by-line."}

    briefing, source = build_task_briefing(
        value, REQUIREMENTS, config()["profiles"]["reviewers"][0]
    )

    assert briefing == "Audit line-by-line."
    assert source == "host"


def test_fallback_uses_phase_target_for_extraction_and_synthesis() -> None:
    extractor_text, _ = build_task_briefing(
        request(), None, config()["profiles"]["extractor"]
    )
    synthesis_text, _ = build_task_briefing(
        request(), REQUIREMENTS, config()["profiles"]["synthesizer"]
    )

    assert "Target artifact: requirements" in extractor_text
    assert "Target artifact: synthesis" in synthesis_text
    assert "Canonical requirement count: 0" in extractor_text
    assert "Canonical requirement count: 1" in synthesis_text


def test_pipeline_layers_briefings_without_adding_them_to_payload() -> None:
    value = request()
    value["task_briefings"] = {"consistency-auditor": "Audit line-by-line."}
    adapter = complete_adapter()

    run_review(config(), value, adapter)

    reviewer_calls = {
        call.profile: call
        for call in adapter.invocations
        if call.profile in {"consistency-auditor", "edge-case-devil"}
    }
    assert "Audit line-by-line." in reviewer_calls["consistency-auditor"].messages[0][
        "content"
    ]
    assert "Active role: edge-case-devil" in reviewer_calls[
        "edge-case-devil"
    ].messages[0]["content"]
    for call in reviewer_calls.values():
        payload = json.loads(call.messages[1]["content"])
        assert set(payload) == {"request", "requirements"}
        assert "task_briefing" not in payload
        assert "task_briefings" not in payload["request"]
        assert "Audit line-by-line." not in call.messages[1]["content"]


def test_run_review_retains_briefing_provenance_without_briefing_text() -> None:
    value = request()
    value["task_briefings"] = {
        "consistency-auditor": "Host-only investigation context."
    }

    outcome = run_review(config(), value, complete_adapter())

    assert outcome.result["briefing_provenance"] == [
        {"profile": "detail-hawk", "source": "fallback"},
        {"profile": "consistency-auditor", "source": "host"},
        {"profile": "edge-case-devil", "source": "fallback"},
        {"profile": "synthesizer", "source": "fallback"},
    ]
    assert "Host-only investigation context." not in json.dumps(outcome.result)


def test_failed_profile_retains_briefing_provenance() -> None:
    outcome = run_review(
        config(),
        request(),
        ScriptedAdapter({"detail-hawk": AdapterTimeoutError("late")}),
    )

    assert outcome.result["briefing_provenance"] == [
        {"profile": "detail-hawk", "source": "fallback"}
    ]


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
    outcome = run_review(config(), request(), adapter)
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

    outcome = run_review(config(), request(), adapter)

    failure = outcome.result["role_failures"][0]
    assert failure["phase"] == "extract"
    assert failure["model"] == "model"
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

    outcome = run_review(config(), request(), adapter)

    message = outcome.result["role_failures"][0]["message"]
    assert message == "provider failed Authorization: secret "
    assert "\nAuthorization" not in outcome.markdown
    assert "\x00" not in outcome.markdown


def test_missing_plan_short_circuits_model_calls():
    adapter = ScriptedAdapter({})
    outcome = run_review(config(), request("plan_review"), adapter)
    assert outcome.result["status"] == "insufficient_context"
    assert "briefing_provenance" not in outcome.result
    assert not adapter.invocations


def test_extraction_failure_is_fatal():
    adapter = ScriptedAdapter({"detail-hawk": AdapterTimeoutError("late")})
    outcome = run_review(config(), request(), adapter)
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
    outcome = run_review(config(), request(), adapter)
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

    outcome = run_review(config(), request(), adapter)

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
    assert run_review(value, request(), adapter).result["status"] == "failed"

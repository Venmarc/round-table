import pytest

from round_table import validation
from round_table.validation import (
    ProtocolValidationError,
    validate_artifact,
)

REQUEST = {
    "protocol_version": "1.0",
    "request_id": "RUN-001",
    "intent": "plan_review",
    "instruction": "Review the plan against the supplied brief.",
    "sources": [
        {
            "id": "SRC-001",
            "kind": "instruction",
            "label": "User brief",
            "content": "The plan must include rollback steps.",
        },
        {
            "id": "SRC-002",
            "kind": "plan",
            "label": "Proposed plan",
            "content": "Deploy the change after tests pass.",
        },
    ],
    "requested_profiles": [],
}

REQUIREMENTS = {
    "protocol_version": "1.0",
    "request_id": "RUN-001",
    "requirements": [
        {
            "id": "REQ-001",
            "statement": "The plan includes rollback steps.",
            "type": "constraint",
            "provenance": [
                {
                    "source_id": "SRC-001",
                    "quote": "must include rollback steps",
                }
            ],
            "ambiguity": None,
            "conflicts_with": [],
        }
    ],
}


def test_validates_request_and_requirements() -> None:
    validate_artifact("request", REQUEST)
    validate_artifact("requirements", REQUIREMENTS)


def test_request_accepts_role_specific_task_briefings() -> None:
    validate_artifact(
        "request",
        {
            **REQUEST,
            "task_briefings": {
                "consistency-auditor": "Compare requirements with the plan.",
                "edge-case-devil": "Probe failure recovery and hidden assumptions.",
            },
        },
    )


def test_request_rejects_empty_task_briefing() -> None:
    with pytest.raises(ProtocolValidationError, match="non-empty"):
        validate_artifact(
            "request", {**REQUEST, "task_briefings": {"detail-hawk": ""}}
        )


def test_plan_review_without_a_plan_source_reaches_pipeline() -> None:
    validate_artifact("request", {**REQUEST, "sources": REQUEST["sources"][:1]})


def test_requirement_ids_use_canonical_format() -> None:
    invalid_requirement = {**REQUIREMENTS["requirements"][0], "id": "item-1"}
    invalid = {**REQUIREMENTS, "requirements": [invalid_requirement]}

    with pytest.raises(ProtocolValidationError, match="REQ-"):
        validate_artifact("requirements", invalid)


FINDINGS = {
    "protocol_version": "1.0",
    "request_id": "RUN-001",
    "profile": "consistency-auditor",
    "findings": [
        {
            "id": "FND-001",
            "type": "observed",
            "severity": "high",
            "confidence": "high",
            "claim": "The plan omits rollback steps.",
            "evidence": [
                {
                    "source_id": "SRC-002",
                    "quote": "Deploy the change after tests pass.",
                }
            ],
            "source_profile": "consistency-auditor",
            "requirement_ids": ["REQ-001"],
            "recommendation": "Add explicit rollback and recovery steps.",
        }
    ],
}

RESULT = {
    "protocol_version": "1.0",
    "request_id": "RUN-001",
    "status": "changes_requested",
    "complete": False,
    "findings": FINDINGS["findings"],
    "role_failures": [
        {
            "profile": "edge-case-devil",
            "kind": "timeout",
            "message": "The reviewer exceeded 120 seconds.",
            "required": False,
        }
    ],
    "omitted_sources": [],
}


def test_validates_findings_and_partial_result() -> None:
    validate_artifact("findings", FINDINGS)
    validate_artifact("result", RESULT)


def test_result_accepts_briefing_provenance() -> None:
    validate_artifact(
        "result",
        {
            **RESULT,
            "briefing_provenance": [
                {"profile": "detail-hawk", "source": "fallback"},
                {"profile": "consistency-auditor", "source": "host"},
            ],
        },
    )


def test_result_briefing_provenance_rejects_unknown_source() -> None:
    with pytest.raises(ProtocolValidationError, match="host|fallback"):
        validate_artifact(
            "result",
            {
                **RESULT,
                "briefing_provenance": [
                    {"profile": "detail-hawk", "source": "model"}
                ],
            },
        )


def test_result_role_failure_accepts_diagnostic_metadata() -> None:
    failure = {
        "profile": "detail-hawk",
        "phase": "extract",
        "model": "model-id",
        "kind": "invalid_output",
        "message": "invalid output after repair",
        "attempt": 2,
        "validation_errors": [
            {"path": "requirements/0/id", "message": "required"}
        ],
        "required": True,
    }

    validate_artifact(
        "result",
        {**RESULT, "status": "failed", "role_failures": [failure]},
    )


def test_result_role_failure_diagnostics_are_optional() -> None:
    validate_artifact("result", RESULT)


def test_validation_errors_have_stable_paths_and_messages() -> None:
    errors = validation.validation_errors(
        "requirements",
        {"protocol_version": "1.0", "request_id": "RUN-001"},
    )

    assert errors == [
        {"path": "<root>", "message": "'requirements' is a required property"}
    ]


def test_speculative_finding_may_have_no_requirement_id() -> None:
    speculative = {
        **FINDINGS["findings"][0],
        "type": "speculative",
        "requirement_ids": [],
    }
    validate_artifact("findings", {**FINDINGS, "findings": [speculative]})


def test_observed_finding_requires_evidence() -> None:
    invalid_finding = {**FINDINGS["findings"][0], "evidence": []}

    with pytest.raises(ProtocolValidationError, match="non-empty"):
        validate_artifact("findings", {**FINDINGS, "findings": [invalid_finding]})


def test_complete_result_cannot_contain_role_failures() -> None:
    invalid = {**RESULT, "complete": True}

    with pytest.raises(ProtocolValidationError, match="role_failures"):
        validate_artifact("result", invalid)


def test_result_observed_finding_requires_evidence() -> None:
    finding = {**FINDINGS["findings"][0], "evidence": []}
    invalid = {**RESULT, "findings": [finding]}

    with pytest.raises(ProtocolValidationError, match="non-empty"):
        validate_artifact("result", invalid)


def test_validates_synthesis_artifact() -> None:
    synthesis = {
        "protocol_version": "1.0",
        "request_id": "RUN-001",
        "summary": "The plan omits a required rollback procedure.",
        "finding_order": ["FND-001"],
        "groups": [{"heading": "Release safety", "finding_ids": ["FND-001"]}],
    }

    validate_artifact("synthesis", synthesis)


def test_synthesis_rejects_unknown_fields() -> None:
    synthesis = {
        "protocol_version": "1.0",
        "request_id": "RUN-001",
        "summary": "Summary",
        "finding_order": [],
        "groups": [],
        "status": "approved",
    }

    with pytest.raises(ProtocolValidationError, match="status"):
        validate_artifact("synthesis", synthesis)


@pytest.mark.parametrize("intent", ["plan_review", "audit"])
def test_request_schema_allows_pipeline_to_report_missing_context(intent: str) -> None:
    request = {
        **REQUEST,
        "intent": intent,
        "sources": REQUEST["sources"][:1],
    }

    validate_artifact("request", request)

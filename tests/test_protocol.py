import pytest

from round_table.validation import ProtocolValidationError, validate_artifact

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


def test_plan_review_requires_a_plan_source() -> None:
    invalid = {**REQUEST, "sources": REQUEST["sources"][:1]}

    with pytest.raises(ProtocolValidationError, match="sources"):
        validate_artifact("request", invalid)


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

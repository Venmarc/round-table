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

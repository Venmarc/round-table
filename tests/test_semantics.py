import pytest

from round_table.semantics import SemanticValidationError, validate_run_references

REQUEST = {
    "protocol_version": "1.0",
    "request_id": "RUN-001",
    "intent": "consolidate",
    "instruction": "Consolidate the supplied brief.",
    "sources": [
        {
            "id": "SRC-001",
            "kind": "instruction",
            "label": "Brief",
            "content": "Do this.",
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
            "statement": "The work follows the brief.",
            "type": "constraint",
            "provenance": [{"source_id": "SRC-001", "quote": "Do this."}],
            "ambiguity": None,
            "conflicts_with": [],
        }
    ],
}
FINDINGS = [
    {
        "protocol_version": "1.0",
        "profile": "reviewer",
        "request_id": "RUN-001",
        "findings": [],
    }
]


def test_validates_minimal_cross_artifact_references() -> None:
    validate_run_references(REQUEST, REQUIREMENTS, FINDINGS)


def test_rejects_mismatched_envelope_request_id() -> None:
    with pytest.raises(SemanticValidationError, match="request ID"):
        validate_run_references(
            REQUEST, REQUIREMENTS, [{**FINDINGS[0], "request_id": "RUN-002"}]
        )

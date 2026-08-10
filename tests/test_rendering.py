from round_table.rendering import render_report


def test_render_report_includes_result_details_and_synthesis():
    result = {
        "request_id": "RUN-001",
        "status": "changes_requested",
        "complete": False,
        "findings": [
            {
                "id": "FND-001",
                "type": "observed",
                "severity": "high",
                "confidence": "high",
                "claim": "Rollback is missing.",
                "source_profile": "reviewer",
                "requirement_ids": ["REQ-001"],
                "evidence": [{"source_id": "SRC-001", "quote": "Deploy now."}],
                "recommendation": "Add rollback steps.",
            }
        ],
        "role_failures": [
            {
                "profile": "devil",
                "kind": "timeout",
                "message": "late",
                "required": False,
            }
        ],
        "omitted_sources": [{"source_id": "SRC-002", "reason": "not loaded"}],
    }
    output = render_report(
        result,
        {
            "summary": "Needs rollback.",
            "finding_order": ["FND-001"],
            "groups": [{"heading": "Safety", "finding_ids": ["FND-001"]}],
        },
    )
    assert "# Round Table Review: RUN-001" in output
    assert "Changes Requested" in output
    assert "Complete: no" in output
    assert "Rollback is missing." in output
    assert "Role Failures" in output
    assert "Needs rollback." in output

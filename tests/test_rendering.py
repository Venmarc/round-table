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


def test_render_report_sanitizes_diagnostic_context() -> None:
    result = {
        "request_id": "RUN-001",
        "status": "failed",
        "complete": False,
        "findings": [],
        "role_failures": [
            {
                "profile": "detail-hawk",
                "phase": "extract\nforged heading",
                "model": "model\rname",
                "kind": "invalid_output",
                "message": "bad\x00response\nmore",
                "required": True,
            }
        ],
        "omitted_sources": [],
    }

    output = render_report(result)

    assert "detail-hawk [extract forged heading, model name]" in output
    assert "bad response more" in output
    assert "\x00" not in output
    assert "\nforged heading" not in output
    assert "\nmore" not in output


def test_render_report_sanitizes_model_derived_fields() -> None:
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
                "claim": "claim\x1b[31m\nnext\u009bunsafe",
                "source_profile": "reviewer",
                "requirement_ids": [],
                "evidence": [{"source_id": "SRC-001", "quote": "quote\rline"}],
                "recommendation": "recommend\x00",
            }
        ],
        "role_failures": [],
        "omitted_sources": [{"source_id": "SRC-002", "reason": "omit\x1b"}],
    }

    output = render_report(
        result,
        {
            "summary": "summary\nline",
            "finding_order": ["FND-001"],
            "groups": [{"heading": "group\r", "finding_ids": ["FND-001"]}],
        },
    )

    assert "\x1b" not in output
    assert "\u009b" not in output
    assert "\x00" not in output
    assert "claim [31m next" in output
    assert "quote line" in output

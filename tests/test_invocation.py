import json

import pytest

from round_table.adapters import ProfileInvocation
from round_table.invocation import InvalidModelOutput, invoke_profile


class RecordingAdapter:
    def __init__(self, text: str | list[str]):
        self.responses = [text] if isinstance(text, str) else list(text)
        self.invocations: list[ProfileInvocation] = []

    def complete(self, invocation: ProfileInvocation) -> str:
        self.invocations.append(invocation)
        return self.responses.pop(0)


VALID = json.dumps(
    {"protocol_version": "1.0", "request_id": "RUN-001", "requirements": []}
)
CONFIG = {
    "prompt": "detail-hawk",
    "model": "model-id",
    "generation": {"temperature": 0},
}


def test_invoke_profile_sends_packaged_prompt_and_sorted_payload() -> None:
    adapter = RecordingAdapter(VALID)
    result = invoke_profile(adapter, CONFIG, {"z": 1, "a": 2}, 12)

    assert result["requirements"] == []
    call = adapter.invocations[0]
    assert "protocol_version" in call.messages[0]["content"]
    assert call.messages[1]["content"] == '{"a": 2, "z": 1}'
    assert call.model == "model-id"
    assert call.generation == {"temperature": 0}
    assert call.timeout_seconds == 12


def test_valid_output_does_not_repair() -> None:
    adapter = RecordingAdapter(VALID)

    assert invoke_profile(adapter, CONFIG, {}, 12)["requirements"] == []
    assert len(adapter.invocations) == 1


def test_task_briefing_is_a_distinct_prompt_layer() -> None:
    adapter = RecordingAdapter(VALID)

    invoke_profile(
        adapter,
        CONFIG,
        {"request": {"instruction": "Review."}},
        12,
        task_briefing="Focus on requirement traceability.",
    )

    system = adapter.invocations[0].messages[0]["content"]
    assert system.index("Role contract:") < system.index("Task briefing:")
    assert system.index("Task briefing:") < system.index("Evidence payload:")
    assert system.index("Evidence payload:") < system.index("Output contract:")
    assert "Focus on requirement traceability." in system
    assert '"instruction": "Review."' in adapter.invocations[0].messages[1]["content"]


def test_missing_task_briefing_has_explicit_fallback_layer() -> None:
    adapter = RecordingAdapter(VALID)

    invoke_profile(adapter, CONFIG, {"a": 2, "z": 1}, 12)

    system = adapter.invocations[0].messages[0]["content"]
    assert "Task briefing:" in system
    assert "No task-specific briefing was supplied." in system
    assert adapter.invocations[0].messages[1]["content"] == '{"a": 2, "z": 1}'


def test_invalid_output_is_repaired_once() -> None:
    adapter = RecordingAdapter(["```json\nnot json\n```", VALID])
    events = []

    result = invoke_profile(adapter, CONFIG, {}, 12, progress=events.append)

    assert result["requirements"] == []
    assert len(adapter.invocations) == 2
    assert '"requirements"' in adapter.invocations[1].messages[0]["content"]
    assert "not json" in adapter.invocations[1].messages[1]["content"]
    repair_system = adapter.invocations[1].messages[0]["content"].lower()
    assert "preserve supported meaning" in repair_system
    assert "add no new claims" in repair_system
    assert [event.kind for event in events] == ["repair_started", "repair_succeeded"]


def test_invalid_repair_raises_with_structured_errors() -> None:
    adapter = RecordingAdapter(["{}", "{}"])

    with pytest.raises(InvalidModelOutput) as raised:
        invoke_profile(adapter, CONFIG, {}, 12)

    assert raised.value.profile == "detail-hawk"
    assert raised.value.phase == "extract"
    assert raised.value.model == "model-id"
    assert raised.value.attempt == 2
    assert raised.value.validation_errors
    assert len(adapter.invocations) == 2


def test_accepts_one_surrounding_json_fence() -> None:
    result = invoke_profile(
        RecordingAdapter(f"```json\n{VALID}\n```"), CONFIG, {}, 12
    )

    assert result["requirements"] == []


def test_does_not_normalize_invalid_fields_during_repair() -> None:
    invalid = json.dumps(
        {
            "protocol_version": "1.0",
            "request_id": "RUN-001",
            "requirements": [],
            "canonical_id": "REQ-001",
        }
    )

    with pytest.raises(InvalidModelOutput) as raised:
        invoke_profile(RecordingAdapter([invalid, invalid]), CONFIG, {}, 12)

    assert any(
        "canonical_id" in error["message"]
        for error in raised.value.validation_errors
    )

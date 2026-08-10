import json

import pytest

from round_table.adapters import ProfileInvocation
from round_table.invocation import InvalidModelOutput, invoke_profile


class RecordingAdapter:
    def __init__(self, text: str):
        self.text = text
        self.invocations: list[ProfileInvocation] = []

    def complete(self, invocation: ProfileInvocation) -> str:
        self.invocations.append(invocation)
        return self.text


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


@pytest.mark.parametrize("text", ["not json", "[]", '{"protocol_version":"1.0"}'])
def test_invoke_profile_rejects_invalid_model_output(text: str) -> None:
    with pytest.raises(InvalidModelOutput):
        invoke_profile(RecordingAdapter(text), CONFIG, {}, 12)

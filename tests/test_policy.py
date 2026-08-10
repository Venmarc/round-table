import pytest

from round_table.policy import decide_status


def finding(severity: str) -> dict[str, str]:
    return {"severity": severity}


def failure(required: bool) -> dict[str, bool]:
    return {"required": required}


@pytest.mark.parametrize(
    ("findings", "failures", "threshold", "strict", "expected"),
    [
        ([], [], "high", False, "approved"),
        ([finding("medium")], [], "high", False, "approved"),
        ([finding("high")], [], "high", False, "changes_requested"),
        ([finding("blocker")], [], "high", False, "changes_requested"),
        ([], [failure(False)], "high", False, "approved"),
        ([], [failure(True)], "high", False, "approved"),
        ([], [failure(True)], "high", True, "failed"),
        ([], [failure(False)], "high", True, "approved"),
    ],
)
def test_decide_status(findings, failures, threshold, strict, expected):
    assert decide_status(findings, failures, threshold, strict) == expected


def test_decide_status_rejects_unknown_threshold():
    with pytest.raises(ValueError):
        decide_status([], [], "critical", False)

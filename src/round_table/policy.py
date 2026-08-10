from collections.abc import Mapping, Sequence

SEVERITY_RANK = {"low": 0, "medium": 1, "high": 2, "blocker": 3}


def decide_status(
    findings: Sequence[Mapping[str, object]],
    role_failures: Sequence[Mapping[str, object]],
    changes_requested_at: str,
    strict: bool,
) -> str:
    if changes_requested_at not in SEVERITY_RANK:
        raise ValueError(f"unknown severity threshold: {changes_requested_at}")
    if strict and any(failure.get("required") is True for failure in role_failures):
        return "failed"
    if any(
        SEVERITY_RANK[str(finding["severity"])] >= SEVERITY_RANK[changes_requested_at]
        for finding in findings
    ):
        return "changes_requested"
    return "approved"

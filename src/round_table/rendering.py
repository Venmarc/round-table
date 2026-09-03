from collections.abc import Mapping
from unicodedata import category

_RANK = {"low": 0, "medium": 1, "high": 2, "blocker": 3}
_STATUS = {
    "approved": "Approved",
    "changes_requested": "Changes Requested",
    "insufficient_context": "Insufficient Context",
    "failed": "Failed",
}


def _safe_diagnostic(value: object) -> str:
    return "".join(
        " " if category(character) == "Cc" and character != "\t" else character
        for character in str(value)
    )


def render_report(
    result: Mapping[str, object], synthesis: Mapping[str, object] | None = None
) -> str:
    order = (
        {value: index for index, value in enumerate(synthesis.get("finding_order", []))}
        if synthesis
        else {}
    )
    findings = sorted(
        result["findings"],
        key=lambda item: (
            -_RANK[item["severity"]],
            order.get(item["id"], 999999),
            item["id"],
        ),
    )
    lines = [
        f"# Round Table Review: {_safe_diagnostic(result['request_id'])}",
        "",
        f"Status: {_STATUS[result['status']]}",
        f"Complete: {'yes' if result['complete'] else 'no'}",
        "",
    ]
    if synthesis:
        lines += ["## Summary", _safe_diagnostic(synthesis["summary"]), ""]
    else:
        lines += ["## Summary", f"{len(findings)} finding(s) reported.", ""]
    if findings:
        lines.append("## Findings")
        for finding in findings:
            lines += [
                f"### {_safe_diagnostic(finding['id'])}: "
                f"{_safe_diagnostic(finding['claim'])}",
                f"- Type: {_safe_diagnostic(finding['type'])}",
                f"- Severity: {_safe_diagnostic(finding['severity'])}",
                f"- Confidence: {_safe_diagnostic(finding['confidence'])}",
                f"- Source profile: {_safe_diagnostic(finding['source_profile'])}",
                "- Requirements: "
                + _safe_diagnostic(", ".join(finding["requirement_ids"]) or "None"),
            ]
            for evidence in finding["evidence"]:
                lines.append(
                    f"- Evidence ({_safe_diagnostic(evidence['source_id'])}): "
                    f"{_safe_diagnostic(evidence['quote'])}"
                )
            lines += [
                "- Recommendation: "
                + _safe_diagnostic(finding["recommendation"] or "None"),
                "",
            ]
    if result["role_failures"]:
        lines += ["## Role Failures"]
        for failure in result["role_failures"]:
            requirement = "required" if failure["required"] else "optional"
            context = [
                _safe_diagnostic(failure[key])
                for key in ("phase", "model")
                if failure.get(key)
            ]
            label = _safe_diagnostic(failure["profile"])
            if context:
                label += f" [{', '.join(context)}]"
            lines.append(
                f"- {label} ({requirement}, {_safe_diagnostic(failure['kind'])}): "
                f"{_safe_diagnostic(failure['message'])}"
            )
            for attempt in failure.get("route_attempts", []):
                status = f", HTTP {attempt['status']}" if attempt.get("status") else ""
                lines.append(
                    f"  - Route {attempt['route_index']}: "
                    f"{_safe_diagnostic(attempt['provider'])}/"
                    f"{_safe_diagnostic(attempt['model'])} "
                    f"({_safe_diagnostic(attempt['kind'])}{status}): "
                    f"{_safe_diagnostic(attempt['message'])}"
                )
        lines.append("")
    if result["omitted_sources"]:
        lines += ["## Omitted Sources"]
        for source in result["omitted_sources"]:
            lines.append(
                f"- {_safe_diagnostic(source['source_id'])}: "
                f"{_safe_diagnostic(source['reason'])}"
            )
        lines.append("")
    if synthesis and synthesis["groups"]:
        lines += ["## Groups"]
        for group in synthesis["groups"]:
            lines.append(
                f"- {_safe_diagnostic(group['heading'])}: "
                f"{_safe_diagnostic(', '.join(group['finding_ids']))}"
            )
    return "\n".join(lines).rstrip() + "\n"

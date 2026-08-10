from collections.abc import Mapping

_RANK = {"low": 0, "medium": 1, "high": 2, "blocker": 3}
_STATUS = {
    "approved": "Approved",
    "changes_requested": "Changes Requested",
    "insufficient_context": "Insufficient Context",
    "failed": "Failed",
}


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
        f"# Round Table Review: {result['request_id']}",
        "",
        f"Status: {_STATUS[result['status']]}",
        f"Complete: {'yes' if result['complete'] else 'no'}",
        "",
    ]
    if synthesis:
        lines += ["## Summary", str(synthesis["summary"]), ""]
    else:
        lines += ["## Summary", f"{len(findings)} finding(s) reported.", ""]
    if findings:
        lines.append("## Findings")
        for finding in findings:
            lines += [
                f"### {finding['id']}: {finding['claim']}",
                f"- Type: {finding['type']}",
                f"- Severity: {finding['severity']}",
                f"- Confidence: {finding['confidence']}",
                f"- Source profile: {finding['source_profile']}",
                f"- Requirements: {', '.join(finding['requirement_ids']) or 'None'}",
            ]
            for evidence in finding["evidence"]:
                lines.append(
                    f"- Evidence ({evidence['source_id']}): {evidence['quote']}"
                )
            lines += [f"- Recommendation: {finding['recommendation'] or 'None'}", ""]
    if result["role_failures"]:
        lines += ["## Role Failures"]
        for failure in result["role_failures"]:
            requirement = "required" if failure["required"] else "optional"
            lines.append(
                f"- {failure['profile']} ({requirement}, {failure['kind']}): "
                f"{failure['message']}"
            )
        lines.append("")
    if result["omitted_sources"]:
        lines += ["## Omitted Sources"]
        for source in result["omitted_sources"]:
            lines.append(f"- {source['source_id']}: {source['reason']}")
        lines.append("")
    if synthesis and synthesis["groups"]:
        lines += ["## Groups"]
        for group in synthesis["groups"]:
            lines.append(f"- {group['heading']}: {', '.join(group['finding_ids'])}")
    return "\n".join(lines).rstrip() + "\n"

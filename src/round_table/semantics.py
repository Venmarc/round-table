from collections.abc import Mapping, Sequence

from .validation import validate_artifact


class SemanticValidationError(ValueError):
    pass


def validate_run_references(
    request: Mapping[str, object],
    requirements: Mapping[str, object],
    findings_envelopes: Sequence[Mapping[str, object]],
    synthesis: Mapping[str, object] | None = None,
) -> None:
    request_id = request["request_id"]
    validate_artifact("request", request)
    validate_artifact("requirements", requirements)
    if requirements["request_id"] != request_id:
        raise SemanticValidationError("requirements request ID differs from request")
    source_ids = {source["id"] for source in request["sources"]}  # type: ignore[index]
    requirement_ids = {item["id"] for item in requirements["requirements"]}  # type: ignore[index]
    if len(requirement_ids) != len(requirements["requirements"]):  # type: ignore[arg-type]
        raise SemanticValidationError("duplicate requirement IDs")
    for item in requirements["requirements"]:  # type: ignore[union-attr]
        for provenance in item["provenance"]:
            if provenance["source_id"] not in source_ids:
                raise SemanticValidationError(
                    "requirement provenance source ID is unresolved"
                )
    finding_ids: set[str] = set()
    for envelope in findings_envelopes:
        validate_artifact("findings", envelope)
        if envelope["request_id"] != request_id:
            raise SemanticValidationError("findings request ID differs from request")
        for finding in envelope["findings"]:  # type: ignore[union-attr]
            if finding["id"] in finding_ids:
                raise SemanticValidationError("duplicate finding IDs")
            finding_ids.add(finding["id"])
            if finding["source_profile"] != envelope["profile"]:
                raise SemanticValidationError(
                    "finding source profile differs from envelope"
                )
            if not set(finding["requirement_ids"]).issubset(requirement_ids):
                raise SemanticValidationError("finding requirement ID is unresolved")
            if not {e["source_id"] for e in finding["evidence"]}.issubset(source_ids):
                raise SemanticValidationError(
                    "finding evidence source ID is unresolved"
                )
    if synthesis is not None:
        validate_artifact("synthesis", synthesis)
        if synthesis["request_id"] != request_id:
            raise SemanticValidationError("synthesis request ID differs from request")
        order = synthesis["finding_order"]
        if set(order) != finding_ids or len(order) != len(finding_ids):
            raise SemanticValidationError(
                "synthesis finding order does not match findings"
            )

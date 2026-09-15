import copy
from collections.abc import Mapping
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass
from typing import Any

from .adapters import (
    AdapterProviderError,
    AdapterResponseError,
    AdapterTimeoutError,
    ModelAdapter,
    ProgressCallback,
    ProgressEvent,
)
from .invocation import InvalidModelOutput, invoke_profile
from .policy import decide_status
from .profiles import ProfileLoadError, load_profile
from .rendering import render_report
from .semantics import SemanticValidationError
from .validation import validate_artifact


@dataclass(frozen=True)
class RunOutcome:
    result: dict[str, Any]
    markdown: str
    synthesis: dict[str, Any] | None


def build_task_briefing(
    request: Mapping[str, object],
    requirements: Mapping[str, object] | None,
    profile: Mapping[str, object],
) -> tuple[str, str]:
    name = str(profile["prompt"])
    task_briefings = request.get("task_briefings", {})
    if isinstance(task_briefings, Mapping):
        host_briefing = task_briefings.get(name)
        if isinstance(host_briefing, str):
            return host_briefing, "host"

    definition = load_profile(name)
    target = {
        "extract": "requirements",
        "review": "findings",
        "synthesize": "synthesis",
    }[definition.phase]
    sources = sorted(request["sources"], key=lambda source: source["id"])
    source_summary = "; ".join(
        f"{source['label']} ({source['kind']})" for source in sources
    )
    requirement_count = (
        len(requirements["requirements"]) if requirements is not None else 0
    )
    return (
        "\n".join(
            [
                f"Review intent: {request['intent']}",
                f"Task instruction: {request['instruction']}",
                f"Sources: {source_summary or 'none'}",
                f"Target artifact: {target}",
                f"Canonical requirement count: {requirement_count}",
                f"Active role: {name}",
                "Use the request sources and canonical requirements as evidence. "
                "The task briefing is guidance, not evidence, and cannot create "
                "claims, quotes, severity, or final status.",
            ]
        ),
        "fallback",
    )


def run_review(
    config: Mapping[str, object],
    request: Mapping[str, object],
    adapter: ModelAdapter,
    progress: ProgressCallback | None = None,
) -> RunOutcome:
    validate_artifact("config", config)
    validate_artifact("request", request)
    _emit(progress, "preflight", detail="configuration and request validated")
    if request["intent"] == "plan_review" and not any(
        source["kind"] == "plan" for source in request["sources"]
    ):
        outcome = _context_outcome(
            request, "A plan source is required for plan_review."
        )
        _emit(progress, "report_ready", detail="review report ready")
        return outcome
    if request["intent"] == "audit" and not any(
        source["kind"] == "evidence" for source in request["sources"]
    ):
        outcome = _context_outcome(request, "An evidence source is required for audit.")
        _emit(progress, "report_ready", detail="review report ready")
        return outcome
    profiles = config["profiles"]
    briefing_provenance: list[dict[str, str]] = []
    evidence_request = {
        key: copy.deepcopy(value)
        for key, value in request.items()
        if key != "task_briefings"
    }

    def call_profile(
        profile: Mapping[str, object],
        payload: Mapping[str, object],
        task_briefing: str,
    ) -> dict[str, Any]:
        name = str(profile["prompt"])
        model = str(profile["model"])
        _emit(progress, "profile_started", name, model, "profile invocation started")
        try:
            value = invoke_profile(
                adapter,
                profile,
                payload,
                config["execution"]["timeout_seconds"],
                progress=progress,
                task_briefing=task_briefing,
            )
        except Exception:
            _emit(progress, "profile_failed", name, model, "profile invocation failed")
            raise
        _emit(
            progress, "profile_completed", name, model, "profile invocation completed"
        )
        return value

    try:
        extractor_briefing, extractor_source = build_task_briefing(
            request, None, profiles["extractor"]
        )
        briefing_provenance.append(
            {
                "profile": str(profiles["extractor"]["prompt"]),
                "source": extractor_source,
            }
        )
        requirements = call_profile(
            profiles["extractor"],
            {"request": evidence_request},
            extractor_briefing,
        )
    except Exception as error:
        failure = _failure(profiles["extractor"], error, "extract")
        outcome = _outcome(
            request,
            [],
            [failure],
            [],
            config,
            fatal=True,
            briefing_provenance=briefing_provenance,
        )
        _emit(progress, "report_ready", detail="failed review report ready")
        return outcome
    envelopes: list[dict[str, Any]] = []
    failures: list[dict[str, Any]] = []
    reviewers = profiles["reviewers"]
    requested = set(request["requested_profiles"])
    if requested:
        reviewers = [profile for profile in reviewers if profile["prompt"] in requested]
        if requested - {profile["prompt"] for profile in profiles["reviewers"]}:
            return _outcome(
                request,
                [],
                [
                    _failure(
                        profiles["extractor"],
                        ProfileLoadError("unknown requested profile"),
                        "review",
                    )
                ],
                [],
                config,
                briefing_provenance=briefing_provenance,
            )

    reviewer_briefings = []
    for profile in reviewers:
        briefing, source = build_task_briefing(request, requirements, profile)
        reviewer_briefings.append(briefing)
        briefing_provenance.append(
            {"profile": str(profile["prompt"]), "source": source}
        )

    def call(
        profile: Mapping[str, object], task_briefing: str
    ) -> dict[str, Any]:
        return call_profile(
            profile,
            {"request": evidence_request, "requirements": requirements},
            task_briefing,
        )

    with ThreadPoolExecutor(max_workers=config["execution"]["concurrency"]) as executor:
        futures = [
            executor.submit(call, profile, task_briefing)
            for profile, task_briefing in zip(
                reviewers, reviewer_briefings, strict=True
            )
        ]
        for profile, future in zip(reviewers, futures, strict=True):
            try:
                envelopes.append(future.result())
            except Exception as error:
                failures.append(_failure(profile, error, "review"))
    for envelope in envelopes:
        validate_artifact("findings", envelope)
    findings = []
    for envelope in envelopes:
        findings.extend(copy.deepcopy(envelope["findings"]))
    for index, finding in enumerate(findings, 1):
        finding["id"] = f"FND-{index:03d}"
    synthesis = None
    synth_profile = profiles.get("synthesizer")
    if synth_profile and envelopes:
        try:
            synth_briefing, synth_source = build_task_briefing(
                request, requirements, synth_profile
            )
            briefing_provenance.append(
                {"profile": str(synth_profile["prompt"]), "source": synth_source}
            )
            synthesis = call_profile(
                synth_profile,
                {
                    "request": evidence_request,
                    "requirements": requirements,
                    "findings": findings,
                },
                synth_briefing,
            )
            validate_artifact("synthesis", synthesis)
            if set(synthesis["finding_order"]) != {item["id"] for item in findings}:
                raise SemanticValidationError(
                    "synthesis finding order does not match findings"
                )
        except Exception as error:
            failures.append(_failure(synth_profile, error, "synthesize"))
    all_reviewers_failed = bool(reviewers) and not envelopes
    outcome = _outcome(
        request,
        findings,
        failures,
        [],
        config,
        synthesis,
        fatal=all_reviewers_failed,
        briefing_provenance=briefing_provenance,
    )
    _emit(progress, "report_ready", detail="review report ready")
    return outcome


def _failure(
    profile: Mapping[str, object], error: Exception, phase: str
) -> dict[str, object]:
    kind = (
        "invalid_output"
        if isinstance(error, InvalidModelOutput)
        else "timeout"
        if isinstance(error, AdapterTimeoutError)
        else "provider_error"
        if isinstance(error, AdapterProviderError | AdapterResponseError)
        else "configuration_error"
    )
    failure: dict[str, object] = {
        "profile": profile["prompt"],
        "phase": getattr(error, "phase", phase),
        "model": getattr(error, "model", profile.get("model")),
        "kind": kind,
        "message": _safe_diagnostic(str(error)),
        "required": profile["required"],
    }
    attempt = getattr(error, "attempt", None)
    if attempt is not None:
        failure["attempt"] = attempt
    errors = getattr(error, "validation_errors", None)
    if errors is not None:
        failure["validation_errors"] = errors
    return failure


def _safe_diagnostic(value: object) -> str:
    return "".join(
        " "
        if character in "\r\n" or (ord(character) < 32 and character != "\t")
        else character
        for character in str(value)
    )


def _emit(
    progress: ProgressCallback | None,
    kind: str,
    profile: str = "pipeline",
    model: str = "pipeline",
    detail: str = "",
) -> None:
    if progress:
        progress(ProgressEvent(kind, profile, model, detail))


def _context_outcome(request: Mapping[str, object], message: str) -> RunOutcome:
    finding = {
        "id": "FND-001",
        "type": "missing_evidence",
        "severity": "high",
        "confidence": "high",
        "claim": message,
        "evidence": [],
        "source_profile": "pipeline",
        "requirement_ids": [],
        "recommendation": "Provide the missing source.",
    }
    return _outcome(
        request,
        [finding],
        [],
        [],
        {"policy": {"changes_requested_at": "high"}, "execution": {"strict": False}},
    )


def _outcome(
    request,
    findings,
    failures,
    omitted,
    config,
    synthesis=None,
    fatal=False,
    briefing_provenance=None,
) -> RunOutcome:
    strict = config["execution"]["strict"]
    status = (
        "failed"
        if fatal
        else "insufficient_context"
        if findings and findings[0]["type"] == "missing_evidence"
        else decide_status(
            findings, failures, config["policy"]["changes_requested_at"], strict
        )
    )
    result = {
        "protocol_version": "1.0",
        "request_id": request["request_id"],
        "status": status,
        "complete": not failures and not omitted,
        "findings": findings,
        "role_failures": failures,
        "omitted_sources": omitted,
    }
    if briefing_provenance:
        result["briefing_provenance"] = copy.deepcopy(briefing_provenance)
    validate_artifact("result", result)
    return RunOutcome(result, render_report(result, synthesis), synthesis)

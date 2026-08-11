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
from .profiles import ProfileLoadError
from .rendering import render_report
from .semantics import SemanticValidationError
from .validation import validate_artifact


@dataclass(frozen=True)
class RunOutcome:
    result: dict[str, Any]
    markdown: str
    synthesis: dict[str, Any] | None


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

    def call_profile(
        profile: Mapping[str, object], payload: Mapping[str, object]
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
            )
        except Exception:
            _emit(progress, "profile_failed", name, model, "profile invocation failed")
            raise
        _emit(
            progress, "profile_completed", name, model, "profile invocation completed"
        )
        return value

    try:
        requirements = call_profile(
            profiles["extractor"],
            {"request": request},
        )
    except Exception as error:
        failure = _failure(profiles["extractor"], error, "extract")
        outcome = _outcome(request, [], [failure], [], config, fatal=True)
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
            )

    def call(profile: Mapping[str, object]) -> dict[str, Any]:
        return call_profile(
            profile, {"request": request, "requirements": requirements}
        )

    with ThreadPoolExecutor(max_workers=config["execution"]["concurrency"]) as executor:
        futures = [executor.submit(call, profile) for profile in reviewers]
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
            synthesis = call_profile(
                synth_profile,
                {
                    "request": request,
                    "requirements": requirements,
                    "findings": findings,
                },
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
    request, findings, failures, omitted, config, synthesis=None, fatal=False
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
    validate_artifact("result", result)
    return RunOutcome(result, render_report(result, synthesis), synthesis)

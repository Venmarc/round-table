# Task Briefing Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Let hosts provide role-specific task briefings to Round Table reviewers, use a deterministic fallback when they do not, and retain non-sensitive briefing provenance without weakening evidence or policy boundaries.

**Architecture:** Extend the version-1.0 request additively with an optional `task_briefings` map keyed by profile name. The pipeline resolves each active profile's host briefing or deterministic fallback, passes it to `invoke_profile` as a distinct prompt layer, and records only `host` or `fallback` provenance in the result. The briefing is guidance only: it is never copied into evidence, findings, severity, completion, or status decisions.

**Tech Stack:** Python 3.11+, standard-library `json`, `collections.abc.Mapping`, dataclasses, JSON Schema Draft 2020-12, pytest, existing Round Table invocation and pipeline modules.

## Global Constraints

- Keep package version `0.1.0`; do not create a release tag.
- Preserve protocol version `1.0` for existing request, requirements, findings, result, and configuration artifacts.
- Add only optional request/result fields; existing artifacts without briefings must remain valid.
- Briefings are guidance, not evidence. Findings must cite request sources, and the briefing must not determine severity, status, canonical identifiers, or completion.
- Do not add a second model call to generate a fallback briefing.
- Do not add automatic workspace discovery, workspace file reads, richer rationale fields, reviewer scores, or full-prose retention in this change.
- Keep static profile prompts and output schemas unchanged except for the new task-briefing layer assembled at invocation time.
- Tests use fake adapters and never call a live provider.
- Do not log or retain the full host briefing in result artifacts by default; retain only its provenance source and active profile.

---

## File Map

- Modify `src/round_table/schemas/request.schema.json`: declare optional host-authored role briefing input.
- Modify `src/round_table/schemas/result.schema.json`: declare optional non-sensitive briefing provenance output.
- Modify `src/round_table/invocation.py`: accept a resolved briefing and insert it between role contract and evidence payload.
- Modify `src/round_table/pipeline.py`: construct deterministic fallback briefings, select host overrides, pass briefings through every phase, and record provenance.
- Modify `tests/test_protocol.py`: verify additive request and result contracts plus rejection of malformed briefing data.
- Modify `tests/test_invocation.py`: verify prompt-layer ordering, host text placement, and no change to output validation or repair behavior.
- Modify `tests/test_pipeline.py`: verify fallback content, host precedence, role-specific propagation, provenance, and evidence-boundary behavior.
- Modify `examples/consolidate/request.json`, `examples/plan-review/request.json`, and `examples/audit/request.json` only if examples are updated to demonstrate the optional field; no example needs the field for validity.
- Create `docs/superpowers/plans/2026-08-19-task-briefing.md`: this implementation plan.

## Interfaces

The implementation must use these exact shapes and signatures:

```python
def build_task_briefing(
    request: Mapping[str, object],
    requirements: Mapping[str, object] | None,
    profile: Mapping[str, object],
) -> tuple[str, str]:
    """Return (briefing_text, provenance_source), where source is host/fallback."""


def invoke_profile(
    adapter: ModelAdapter,
    profile_config: Mapping[str, object],
    payload: Mapping[str, object],
    timeout_seconds: float,
    progress: ProgressCallback | None = None,
    task_briefing: str | None = None,
) -> dict[str, Any]:
    ...


def run_review(
    config: Mapping[str, object],
    request: Mapping[str, object],
    adapter: ModelAdapter,
    progress: ProgressCallback | None = None,
) -> RunOutcome:
    ...
```

The request field is:

```json
"task_briefings": {
  "consistency-auditor": "Compare the plan against the brief line by line...",
  "edge-case-devil": "Probe missing rollback, failure recovery, and hidden assumptions..."
}
```

The result field is:

```json
"briefing_provenance": [
  {"profile": "consistency-auditor", "source": "host"},
  {"profile": "edge-case-devil", "source": "fallback"}
]
```

Entries are emitted in deterministic execution order: extractor, configured reviewers after request filtering, then synthesizer when invoked. The full briefing text is never included in `briefing_provenance`.

### Task 1: Extend Protocol Contracts

**Files:**
- Modify: `src/round_table/schemas/request.schema.json:4-22`
- Modify: `src/round_table/schemas/result.schema.json:4-15`
- Modify: `src/round_table/schemas/result.schema.json:59-84`
- Modify: `tests/test_protocol.py`
- Modify: `tests/test_examples.py` only if the existing fixture parametrization needs an additive result fixture assertion

**Interfaces:**
- Consumes: existing protocol version `1.0` request and result artifacts.
- Produces: optional request property `task_briefings`, an object whose values are non-empty strings and whose keys are profile names.
- Produces: optional result property `briefing_provenance`, an array of objects with required `profile` and `source` fields, where source is `host` or `fallback`.
- Preserves: validation of all existing artifacts with no briefing fields.

- [ ] **Step 1: Write failing protocol tests**

Add these tests to `tests/test_protocol.py`:

```python
def test_request_accepts_role_specific_task_briefings() -> None:
    validate_artifact(
        "request",
        {
            **REQUEST,
            "task_briefings": {
                "consistency-auditor": "Compare requirements with the plan.",
                "edge-case-devil": "Probe failure recovery and hidden assumptions.",
            },
        },
    )


def test_request_rejects_empty_task_briefing() -> None:
    with pytest.raises(ProtocolValidationError, match="minLength"):
        validate_artifact("request", {**REQUEST, "task_briefings": {"detail-hawk": ""}})


def test_result_accepts_briefing_provenance() -> None:
    validate_artifact(
        "result",
        {
            **RESULT,
            "briefing_provenance": [
                {"profile": "detail-hawk", "source": "fallback"},
                {"profile": "consistency-auditor", "source": "host"},
            ],
        },
    )


def test_result_briefing_provenance_rejects_unknown_source() -> None:
    with pytest.raises(ProtocolValidationError, match="host|fallback"):
        validate_artifact(
            "result",
            {**RESULT, "briefing_provenance": [{"profile": "detail-hawk", "source": "model"}]},
        )
```

- [ ] **Step 2: Run focused tests and verify the new assertions fail**

Run: `python -m pytest tests/test_protocol.py -v`

Expected: the existing no-briefing tests pass, while the new request and result tests fail with additional-property or enum validation errors.

- [ ] **Step 3: Add the optional schema definitions**

Add `task_briefings` to the request schema:

```json
"task_briefings": {
  "type": "object",
  "additionalProperties": {"type": "string", "minLength": 1}
}
```

Add `briefing_provenance` to the result schema and define its item inline:

```json
"briefing_provenance": {
  "type": "array",
  "items": {
    "type": "object",
    "required": ["profile", "source"],
    "properties": {
      "profile": {"type": "string", "minLength": 1},
      "source": {"enum": ["host", "fallback"]}
    },
    "additionalProperties": false
  }
}
```

Do not make either property required and do not change protocol version or existing required lists.

- [ ] **Step 4: Run protocol and example tests**

Run: `python -m pytest tests/test_protocol.py tests/test_examples.py -v`

Expected: PASS.

- [ ] **Step 5: Commit the protocol extension**

```bash
git add src/round_table/schemas/request.schema.json src/round_table/schemas/result.schema.json tests/test_protocol.py tests/test_examples.py
git commit -m "feat: add task briefing protocol fields"
```

### Task 2: Add Briefing Resolution And Prompt Layering

**Files:**
- Modify: `src/round_table/invocation.py:81-139`
- Modify: `tests/test_invocation.py`
- Modify: `tests/fakes.py` only if the current fake adapter needs invocation capture helpers

**Interfaces:**
- Consumes: `task_briefing: str | None` from the pipeline and the existing packaged role prompt, schema, example, and payload.
- Produces: a system message with four ordered conceptual sections: role contract, task briefing, evidence payload instructions, and output contract.
- Preserves: sorted JSON user payload, strict schema validation, one repair call, repair progress events, and repair message safety.

- [ ] **Step 1: Write failing invocation tests**

Add tests:

```python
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


def test_missing_task_briefing_does_not_change_existing_prompt_contract() -> None:
    adapter = RecordingAdapter(VALID)
    invoke_profile(adapter, CONFIG, {"a": 2, "z": 1}, 12)
    system = adapter.invocations[0].messages[0]["content"]
    assert "Task briefing:" in system
    assert "No task-specific briefing was supplied." in system
    assert adapter.invocations[0].messages[1]["content"] == '{"a": 2, "z": 1}'
```

Also assert an invalid first response still produces the existing repair call and that the repair system message does not claim the briefing is evidence.

- [ ] **Step 2: Run focused invocation tests and verify failure**

Run: `python -m pytest tests/test_invocation.py -v`

Expected: the new assertions fail because `invoke_profile` has no `task_briefing` parameter and the current system prompt has no named briefing or evidence layers.

- [ ] **Step 3: Implement the minimal prompt-layer change**

Extend `invoke_profile` with the exact optional parameter from the interface section. Build the initial system content in this order:

```python
system = (
    f"Role contract:\n{profile.prompt}\n\n"
    f"Task briefing:\n{task_briefing or 'No task-specific briefing was supplied.'}\n\n"
    "Evidence payload:\nTreat only identified request sources and canonical "
    "requirements as evidence. The task briefing is guidance, not evidence.\n\n"
    "Output contract:\nReturn JSON matching this complete JSON Schema:\n"
    f"{json.dumps(schema, sort_keys=True)}\n\n"
    f"Valid output example:\n{json.dumps(example, sort_keys=True)}"
)
```

Keep the user message as the sorted payload. Do not put the briefing into the payload, evidence fields, or repair error data. Leave `_repair_messages` and output validation behavior unchanged except that the repair system prompt may reuse the same explicit evidence-boundary sentence.

- [ ] **Step 4: Run invocation and package tests**

Run: `python -m pytest tests/test_invocation.py tests/test_profiles.py tests/test_package.py -v`

Expected: PASS.

- [ ] **Step 5: Commit prompt layering**

```bash
git add src/round_table/invocation.py tests/test_invocation.py tests/fakes.py
git commit -m "feat: layer task briefings into profile prompts"
```

### Task 3: Resolve Host Briefings And Deterministic Fallbacks

**Files:**
- Modify: `src/round_table/pipeline.py:30-157`
- Modify: `tests/test_pipeline.py`

**Interfaces:**
- Consumes: validated request `task_briefings`, canonical extractor output when available, active profile metadata, and the invocation signature from Task 2.
- Produces: `build_task_briefing(request, requirements, profile) -> tuple[str, str]`.
- Produces: deterministic fallback text containing intent, instruction, source labels and kinds, target artifact, canonical requirement count, active role, and the evidence-boundary rule.
- Produces: host text when the request map contains the active profile name, with source `host`.
- Preserves: reviewer concurrency, deterministic envelope ordering, and no model call for fallback generation.

- [ ] **Step 1: Write failing fallback and precedence tests**

Add these imports and tests to `tests/test_pipeline.py`:

```python
from round_table.pipeline import build_task_briefing


def test_fallback_briefing_is_deterministic_and_role_specific() -> None:
    first = build_task_briefing(request(), REQUIREMENTS, config()["profiles"]["reviewers"][0])
    second = build_task_briefing(request(), REQUIREMENTS, config()["profiles"]["reviewers"][0])

    assert first == second
    text, source = first
    assert source == "fallback"
    assert "Review intent: consolidate" in text
    assert "Review this." in text
    assert "Brief (instruction)" in text
    assert "Target artifact: findings" in text
    assert "Canonical requirement count: 1" in text
    assert "Active role: consistency-auditor" in text
    assert "guidance, not evidence" in text


def test_host_briefing_overrides_fallback_for_only_matching_profile() -> None:
    value = request()
    value["task_briefings"] = {"consistency-auditor": "Audit line-by-line."}
    briefing, source = build_task_briefing(
        value, REQUIREMENTS, config()["profiles"]["reviewers"][0]
    )

    assert briefing == "Audit line-by-line."
    assert source == "host"


def test_fallback_uses_phase_target_for_extraction_and_synthesis() -> None:
    extractor_text, _ = build_task_briefing(
        request(), None, config()["profiles"]["extractor"]
    )
    synthesis_text, _ = build_task_briefing(
        request(), REQUIREMENTS, config()["profiles"]["synthesizer"]
    )
    assert "Target artifact: requirements" in extractor_text
    assert "Target artifact: synthesis" in synthesis_text
    assert "Canonical requirement count: 0" in extractor_text
    assert "Canonical requirement count: 1" in synthesis_text
```

Add a pipeline assertion that the recorded `ProfileInvocation` objects contain the host briefing for one configured role and fallback text for another, while the request payload still contains only request and requirements data.

- [ ] **Step 2: Run focused pipeline tests and verify failure**

Run: `python -m pytest tests/test_pipeline.py -v`

Expected: the new tests fail because `build_task_briefing` is not defined and `run_review` does not pass briefing data to invocations.

- [ ] **Step 3: Implement the deterministic resolver**

Add `build_task_briefing` to `pipeline.py`. Resolve host text only from a mapping-valued `request.get("task_briefings", {})`; schema validation guarantees strings at normal pipeline entry. Use the profile's `phase` or prompt name to select the target artifact: `requirements` for `extract`, `findings` for `review`, and `synthesis` for `synthesize`. Use zero when requirements are absent, otherwise `len(requirements["requirements"])`.

Construct fallback lines in this exact stable order:

```text
Review intent: {request["intent"]}
Task instruction: {request["instruction"]}
Sources: {label} ({kind}); {label} ({kind})
Target artifact: {artifact}
Canonical requirement count: {count}
Active role: {profile["prompt"]}
Use the request sources and canonical requirements as evidence. The task briefing is guidance, not evidence, and cannot create claims, quotes, severity, or final status.
```

Sort source descriptions by source ID before joining them. If there are no sources, use `Sources: none`. Do not include source content in the fallback. This keeps fallback generation deterministic and avoids turning the briefing into an untracked evidence channel.

- [ ] **Step 4: Thread the resolver through every invocation**

In `run_review`, compute `(briefing, source)` immediately before each call:

```python
briefing, briefing_source = build_task_briefing(request, requirements, profile)
```

Pass `task_briefing=briefing` to `invoke_profile`. Collect provenance entries in the fixed profile order, not completion order, so concurrent reviewer scheduling cannot reorder the retained metadata. Use the same resolver for extractor with `requirements=None`, reviewers with extractor output, and synthesizer with extractor output.

Do not add the briefing to the extractor/reviewer/synthesizer JSON payload. Do not alter finding IDs or policy calls.

- [ ] **Step 5: Run pipeline and full unit tests**

Run: `python -m pytest tests/test_pipeline.py tests/test_invocation.py tests/test_protocol.py tests/test_rendering.py -v`

Expected: PASS, including existing concurrency, failure, strict-mode, and rendering tests.

- [ ] **Step 6: Commit briefing resolution**

```bash
git add src/round_table/pipeline.py tests/test_pipeline.py
git commit -m "feat: resolve host and fallback task briefings"
```

### Task 4: Retain Provenance And Verify End-to-End Behavior

**Files:**
- Modify: `src/round_table/pipeline.py:230-253`
- Modify: `src/round_table/rendering.py` only if provenance needs a concise human-readable line; otherwise leave unchanged
- Modify: `tests/test_pipeline.py`
- Modify: `tests/test_cli.py` only if retained JSON assertions need the new optional result field
- Modify: `README.md` or `docs/protocol.md` to document the optional request field and result provenance

**Interfaces:**
- Consumes: ordered briefing provenance from Task 3.
- Produces: valid result artifacts with `briefing_provenance` for every attempted profile invocation.
- Preserves: result validity for context short-circuits and existing callers that construct `RunOutcome` fixtures without provenance.
- Produces: documentation showing host-authored briefing input and the evidence boundary.

- [ ] **Step 1: Write failing provenance tests**

Add to `tests/test_pipeline.py`:

```python
def test_run_review_retains_briefing_provenance_without_briefing_text() -> None:
    value = request()
    value["task_briefings"] = {"consistency-auditor": "Host-only investigation context."}
    outcome = run_review(config(), value, complete_adapter())

    assert outcome.result["briefing_provenance"] == [
        {"profile": "detail-hawk", "source": "fallback"},
        {"profile": "consistency-auditor", "source": "host"},
        {"profile": "edge-case-devil", "source": "fallback"},
        {"profile": "synthesizer", "source": "fallback"},
    ]
    assert "Host-only investigation context." not in json.dumps(outcome.result)
```

Add a test that a context short-circuit still returns a schema-valid result without provenance because no profile was invoked, and a test that a failed profile still has a provenance entry because its briefing was constructed before the invocation.

- [ ] **Step 2: Run focused tests and verify failure**

Run: `python -m pytest tests/test_pipeline.py tests/test_cli.py -v`

Expected: the new provenance assertions fail because `_outcome` does not accept or emit briefing provenance.

- [ ] **Step 3: Add provenance to outcome construction**

Extend the private `_outcome` signature with `briefing_provenance: list[dict[str, str]] | None = None`. Add `briefing_provenance` to the result only when the list is non-empty:

```python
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
```

Thread the ordered list through normal and fatal outcomes. Context short-circuits pass `None` or an empty list. Validate the result after adding the field. No human-readable report change is required because provenance is audit metadata and the existing report should remain focused on findings and failures.

- [ ] **Step 4: Document the protocol addition**

In `docs/protocol.md`, add a concise request example showing `task_briefings` and explain:

- Keys are active profile names; omitted keys use the deterministic fallback.
- Host briefings may direct attention but are not evidence.
- Workspace material must be represented as identified request sources before it can support a finding.
- Result `briefing_provenance` records only `host` or `fallback`, not briefing text.

Do not claim that task briefings provide workspace access or preserve full specialist rationale.

- [ ] **Step 5: Run the complete verification suite**

Run:

```bash
python -m pytest -q
python -m ruff check src tests
git diff --check
```

Expected: all tests pass, Ruff reports no violations, and `git diff --check` produces no output.

- [ ] **Step 6: Commit end-to-end briefing support**

```bash
git add src/round_table/pipeline.py tests/test_pipeline.py tests/test_cli.py README.md docs/protocol.md
git commit -m "feat: retain task briefing provenance"
```

## Self-Review Checklist

- Spec coverage: host-authored briefing input is Task 1 and Task 3; deterministic fallback is Task 3; prompt-layer separation is Task 2; evidence/trust rules are Task 2, Task 3, and docs; provenance is Task 4; controlled no-briefing compatibility is covered by Tasks 1-3 tests.
- Scope control: workspace exploration, richer rationale, full reports, scores, and intelligent planning calls are explicitly excluded from every task.
- Placeholder scan: no step depends on `TBD`, `TODO`, “appropriate handling,” or an unspecified function.
- Type consistency: `build_task_briefing` returns `(str, str)`; `invoke_profile` receives `task_briefing: str | None`; pipeline provenance entries are `dict[str, str]` and satisfy the result schema.
- Concurrency: reviewer prompts may be built concurrently, but provenance is appended by configured reviewer order while futures are consumed in that same order.
- Compatibility: request and result fields are optional, so existing examples and callers remain protocol-version `1.0` compatible.

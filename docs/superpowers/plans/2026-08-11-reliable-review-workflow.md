# Reliable Review Workflow Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Make the provider-neutral single-adapter Round Table workflow reliable and diagnosable for real OpenAI-compatible providers, with one strict output repair attempt and a fresh-clone acceptance workflow.

**Architecture:** Keep `ModelAdapter` as the transport boundary. Add schema-aware invocation construction and one repair call in `invocation.py`, explicit retry classification and injectable timing/events in `adapters.py`, structured failure metadata and progress propagation through `pipeline.py`, and user-facing preflight/artifact handling in `cli.py`. Extend protocol schemas additively without changing protocol version `1.0`.

**Tech Stack:** Python 3.11+, standard-library `urllib.request`, `concurrent.futures`, `argparse`, `json`, `re`, PyYAML, JSON Schema Draft 2020-12, pytest, Ruff, hatchling, POSIX shell acceptance testing.

## Global Constraints

- Keep package version `0.1.0`; do not create a release tag.
- One run uses exactly one `ModelAdapter` and one provider endpoint.
- API keys come only from the environment variable named by `adapter.settings.api_key_env`.
- Core runtime behavior contains no NVIDIA-specific branches, identifiers, or dependencies.
- NVIDIA `stepfun-ai/step-3.7-flash` is only the initial external acceptance fixture.
- Preserve protocol version `1.0` for existing request, requirements, findings, result, and configuration artifacts.
- Accept model output only after strict canonical validation; do not rename fields, map enum values, reshape objects, replace nulls, or invent identifiers.
- Remove at most one surrounding Markdown fence before JSON parsing.
- Make at most one repair invocation after a delivered response fails parsing or validation.
- Repair requests must contain the invalid response, exact errors, complete schema, and corrected-JSON-only instructions.
- Transport retries and output repair are separate mechanisms.
- Do not log API keys, authorization headers, full request headers, or unsanitized provider response text.
- Fatal failures write incomplete artifacts once a valid request and output destination are available.
- Tests use fake adapters, injected clocks/sleep functions, and never call a live provider.
- Do not add named providers, per-profile adapters, fallback providers, model discovery, automatic context discovery, or automatic chunking.
- Delete root prompt drafts only after packaged replacements and their tests pass; they were already removed by the MVP and must not be recreated.

---

### Task 1: Extend Result Diagnostics Without Breaking Protocol 1.0

**Files:**
- Modify: `src/round_table/schemas/result.schema.json:59-68`
- Modify: `src/round_table/validation.py:28-36`
- Modify: `tests/test_protocol.py`
- Modify: `tests/test_rendering.py`

**Interfaces:**
- Consumes: existing `validate_artifact(schema_name: str, value: object) -> None`.
- Produces: additive optional `role_failure.phase`, `role_failure.model`, `role_failure.attempt`, and `role_failure.validation_errors` fields.
- Produces: `validation_errors` items shaped as `{ "path": str, "message": str }`.
- Preserves: required role-failure fields `profile`, `kind`, `message`, `required` and result protocol version `1.0`.

- [ ] **Step 1: Write failing schema and rendering tests**

Add tests asserting diagnostic metadata validates and remains optional:

```python
def test_result_role_failure_accepts_diagnostic_metadata() -> None:
    result = {**RESULT, "status": "failed", "complete": False, "role_failures": [{
        "profile": "detail-hawk",
        "phase": "extract",
        "model": "model-id",
        "kind": "invalid_output",
        "message": "invalid output after repair",
        "attempt": 2,
        "validation_errors": [{"path": "requirements/0/id", "message": "required"}],
        "required": True,
    }]}
    validate_artifact("result", result)


def test_result_role_failure_diagnostics_are_optional() -> None:
    validate_artifact("result", RESULT)
```

Add a rendering assertion that phase and model are shown when present and that
control characters are not emitted into the report.

- [ ] **Step 2: Run the focused tests and verify failure**

Run: `python -m pytest tests/test_protocol.py tests/test_rendering.py -v`

Expected: the metadata test fails with an additional-property validation error;
the existing result test still passes.

- [ ] **Step 3: Add the additive schema fields and stable error formatter**

Extend the `role_failure` definition with these properties:

```json
"phase": {"type": "string", "minLength": 1},
"model": {"type": "string", "minLength": 1},
"attempt": {"type": "integer", "minimum": 1},
"validation_errors": {
  "type": "array",
  "items": {
    "type": "object",
    "required": ["path", "message"],
    "properties": {
      "path": {"type": "string"},
      "message": {"type": "string", "minLength": 1}
    },
    "additionalProperties": false
  }
}
```

Add a validation helper that returns sorted structured errors without changing
the existing exception behavior:

```python
def validation_errors(schema_name: str, value: object) -> list[dict[str, str]]:
    """Return stable JSON paths and messages for schema violations."""
```

Make `validate_artifact` use that helper to construct its existing semicolon-
joined exception message. Sanitize rendered diagnostic text by replacing `\r`,
`\n`, and characters below ASCII space except tab with spaces.

- [ ] **Step 4: Run protocol, rendering, and package tests**

Run: `python -m pytest tests/test_protocol.py tests/test_rendering.py tests/test_package.py -v`

Expected: PASS.

- [ ] **Step 5: Commit the protocol diagnostics**

```bash
git add src/round_table/schemas/result.schema.json src/round_table/validation.py tests/test_protocol.py tests/test_rendering.py
git commit -m "feat: add structured role diagnostics"
```

---

### Task 2: Add Schema-Aware Invocation And One Repair Attempt

**Files:**
- Modify: `src/round_table/invocation.py:10-51`
- Modify: `src/round_table/adapters.py:26-37`
- Create: `src/round_table/profiles/examples.json`
- Modify: `src/round_table/profiles/__init__.py`
- Modify: `pyproject.toml`
- Modify: `tests/test_invocation.py`
- Modify: `tests/test_profiles.py`
- Modify: `tests/fakes.py`

**Interfaces:**
- Consumes: `load_profile(name)`, `load_schema(schema_name)`, `validation_errors`, and `ModelAdapter.complete(ProfileInvocation) -> str`.
- Produces: `invoke_profile(..., progress: ProgressCallback | None = None) -> dict[str, Any]`.
- Produces: `InvalidModelOutput` carrying `profile`, `phase`, `model`, `attempt`, and structured `validation_errors`.
- Produces: `ProgressEvent` as a frozen dataclass with `kind`, `profile`, `model`, and `detail` string fields.
- Produces: repair invocation whose system/user messages contain the complete schema, invalid response, and exact error details.
- Produces: `load_output_example(schema_name: str) -> dict[str, Any]` from packaged examples for `requirements`, `findings`, and `synthesis`.

- [ ] **Step 1: Write failing invocation tests**

Add a scripted adapter that returns a sequence per profile and tests:

```python
def test_valid_output_does_not_repair() -> None:
    adapter = SequenceAdapter([VALID])
    assert invoke_profile(adapter, CONFIG, {}, 12)["requirements"] == []
    assert len(adapter.invocations) == 1


def test_invalid_output_is_repaired_once() -> None:
    adapter = SequenceAdapter(["```json\nnot json\n```", VALID])
    result = invoke_profile(adapter, CONFIG, {}, 12)
    assert result["requirements"] == []
    assert len(adapter.invocations) == 2
    assert '"requirements"' in adapter.invocations[1].messages[0]["content"]
    assert "not json" in adapter.invocations[1].messages[1]["content"]


def test_invalid_repair_raises_with_structured_errors() -> None:
    adapter = SequenceAdapter(["{}", "{}"])
    with pytest.raises(InvalidModelOutput) as raised:
        invoke_profile(adapter, CONFIG, {}, 12)
    assert raised.value.attempt == 2
    assert raised.value.validation_errors
```

Add tests that a fenced valid JSON response is accepted and that invalid fields
are not silently renamed or reshaped.

- [ ] **Step 2: Run focused invocation tests and verify failure**

Run: `python -m pytest tests/test_invocation.py -v`

Expected: repair tests fail because the current implementation makes one
adapter call, has no schema message, and rejects the first response directly.

- [ ] **Step 3: Implement strict invocation and repair**

Add helpers with these signatures:

```python
def _strip_json_fence(text: str) -> str: ...
def _parse_and_validate(text: str, schema_name: str) -> dict[str, Any]: ...
def _repair_messages(
    profile_prompt: str,
    schema: dict[str, Any],
    invalid_text: str,
    errors: list[dict[str, str]],
) -> tuple[dict[str, str], dict[str, str]]: ...
```

Create `profiles/examples.json` with one minimal schema-valid envelope for each
profile output schema. Use `RUN-EXAMPLE` as request ID, `SRC-EXAMPLE` as source
ID, `REQ-001` as requirement ID, `FND-001` as finding ID, and the canonical
field names and enum values from each schema. Load it through
`load_output_example`, deep-copy the selected example, and validate every
packaged example in `tests/test_profiles.py`.

Build the initial system message from the packaged prompt, a sorted JSON
serialization of the complete schema, and the selected packaged example. Use
the existing sorted JSON payload as the initial user message.

On first parse/validation failure, emit `repair_started`, call the adapter once
more with repair messages, and validate the repair using the same helper. Do not
retry adapter exceptions in this layer. Emit `repair_succeeded` or
`repair_failed`, then raise `InvalidModelOutput` with `attempt=2` and structured
errors if repair fails. Preserve the original error when no repair is possible
because adapter transport failed.

- [ ] **Step 4: Run invocation and full unit tests**

Run: `python -m pytest tests/test_invocation.py tests/test_profiles.py tests/test_protocol.py -v`

Expected: PASS.

- [ ] **Step 5: Commit schema-aware invocation**

```bash
git add src/round_table/invocation.py src/round_table/adapters.py src/round_table/profiles/__init__.py src/round_table/profiles/examples.json pyproject.toml tests/test_invocation.py tests/test_profiles.py tests/fakes.py
git commit -m "feat: repair invalid model output once"
```

---

### Task 3: Classify Provider Failures And Bound Retries

**Files:**
- Modify: `src/round_table/adapters.py:10-100`
- Modify: `tests/test_adapters.py`

**Interfaces:**
- Consumes: `ProfileInvocation`, `execution.retries`, and standard-library `HTTPError`, `URLError`, and timeout exceptions.
- Produces: `AdapterProviderError` with `status: int | None`, `retryable: bool`, and sanitized `detail: str` attributes.
- Produces: `OpenAICompatibleAdapter.from_settings(settings, retries, sleep: Sleep | None = None, progress: ProgressCallback | None = None)`.
- Preserves: `ModelAdapter.complete(invocation) -> str`.

- [ ] **Step 1: Write failing adapter retry tests**

Add tests for status classification and injected sleep:

```python
@pytest.mark.parametrize("status", [400, 401, 403, 404, 410, 422])
def test_permanent_http_errors_are_not_retried(status, monkeypatch):
    attempts = []
    def fail(*args, **kwargs):
        attempts.append(1)
        raise HTTPError("url", status, "bad", {}, None)
    monkeypatch.setattr("round_table.adapters.urlopen", fail)
    adapter = make_adapter(retries=3, sleep=lambda seconds: None)
    with pytest.raises(AdapterProviderError) as raised:
        adapter.complete(INVOCATION)
    assert len(attempts) == 1
    assert raised.value.status == status
    assert raised.value.retryable is False


def test_transient_http_error_uses_capped_backoff(monkeypatch):
    delays = []
    monkeypatch.setattr(
        "round_table.adapters.urlopen",
        lambda *args, **kwargs: (_ for _ in ()).throw(
            HTTPError("url", 503, "busy", {}, None)
        ),
    )
    adapter = make_adapter(retries=3, sleep=delays.append)
    with pytest.raises(AdapterProviderError):
        adapter.complete(INVOCATION)
    assert delays == [1, 2, 4]
```

Add a `429` test with `headers` returning `Retry-After: 30` and assert the sleep
value is capped at `8`, plus tests for `URLError` and `TimeoutError` retrying.

- [ ] **Step 2: Run focused adapter tests and verify failure**

Run: `python -m pytest tests/test_adapters.py -v`

Expected: the new classification and delay assertions fail because all current
HTTP and URL errors retry without status inspection or sleeping.

- [ ] **Step 3: Implement bounded classification**

Add constants `_PERMANENT_STATUSES`, `_TRANSIENT_STATUSES`, and `_MAX_BACKOFF = 8`.
Read `HTTPError.code`, safely extract a bounded/sanitized provider message, and
read only a numeric `Retry-After` header. Retry only transient statuses,
`429`, `URLError`, and timeout exceptions while attempts remain. Sleep before
each retry using `min(retry_after or 2**attempt, 8)`, where the first retry uses
one second. Raise the typed error immediately for permanent statuses and after
the final attempt for transient errors. Emit retry progress events through the
callback without including credentials.

- [ ] **Step 4: Run adapter, protocol, and full unit tests**

Run: `python -m pytest tests/test_adapters.py tests/test_invocation.py tests/test_pipeline.py -v`

Expected: PASS.

- [ ] **Step 5: Commit provider retry behavior**

```bash
git add src/round_table/adapters.py tests/test_adapters.py
git commit -m "feat: classify and bound provider retries"
```

---

### Task 4: Propagate Progress And Rich Role Failures Through The Pipeline

**Files:**
- Modify: `src/round_table/pipeline.py:21-180`
- Modify: `src/round_table/rendering.py:55-63`
- Modify: `tests/test_pipeline.py`
- Modify: `tests/test_rendering.py`

**Interfaces:**
- Consumes: `ProgressEvent`, enriched `InvalidModelOutput`, and adapter exceptions from Tasks 2-3.
- Produces: `run_review(config, request, adapter, progress: ProgressCallback | None = None) -> RunOutcome`.
- Produces: `_failure` metadata with phase, model, attempt, and validation errors when available.
- Preserves: deterministic reviewer ordering and existing strict/optional-role policy semantics.

- [ ] **Step 1: Write failing pipeline tests**

Add tests asserting phase events and failure metadata:

```python
def test_run_review_emits_phase_progress():
    events = []
    outcome = run_review(config(), request(), complete_adapter(), progress=events.append)
    assert outcome.result["status"] == "changes_requested"
    kinds = [event.kind for event in events]
    assert kinds[0] == "preflight"
    assert kinds[-1] == "report_ready"
    assert kinds.count("profile_started") == 4
    assert kinds.count("profile_completed") == 4


def test_invalid_output_failure_contains_model_and_validation_errors():
    adapter = ScriptedAdapter({"detail-hawk": "{}"})
    outcome = run_review(config(), request(), adapter)
    failure = outcome.result["role_failures"][0]
    assert failure["phase"] == "extract"
    assert failure["model"] == "model"
    assert failure["attempt"] == 2
    assert failure["validation_errors"]
```

Add a test that a provider error's message is sanitized before it reaches the
result and rendered Markdown.

- [ ] **Step 2: Run focused pipeline tests and verify failure**

Run: `python -m pytest tests/test_pipeline.py tests/test_rendering.py -v`

Expected: event and diagnostic metadata assertions fail against the current
pipeline, which emits no events and stores only profile/kind/message/required.

- [ ] **Step 3: Implement progress propagation and enriched failures**

Define:

```python
ProgressCallback = Callable[[ProgressEvent], None]
```

Pass a profile-specific callback into every `invoke_profile` call. The CLI will
construct the adapter with the same callback in Task 5. Emit `preflight`, `profile_started`,
`profile_completed`, `profile_failed`, and `report_ready` events. Keep reviewer
completion collection deterministic by retaining the existing ordered `zip`.

Update `_failure(profile, error, phase)` to include `phase`, `model`, and
`attempt` when present on the exception, and include structured validation errors
when present. Keep messages short and sanitized. Ensure a fatal extractor
failure still creates a valid `RunOutcome` with `status=failed` and that optional
reviewer failures remain partial.

- [ ] **Step 4: Run pipeline and full test suite**

Run: `python -m pytest tests/test_pipeline.py tests/test_rendering.py tests/test_cli.py -v`

Expected: PASS.

- [ ] **Step 5: Commit pipeline diagnostics**

```bash
git add src/round_table/pipeline.py src/round_table/rendering.py tests/test_pipeline.py tests/test_rendering.py
git commit -m "feat: report pipeline progress and role context"
```

---

### Task 5: Add CLI Preflight, Failure Artifacts, And Safe Diagnostics

**Files:**
- Modify: `src/round_table/cli.py:14-80`
- Modify: `src/round_table/config.py:13-22`
- Modify: `tests/test_cli.py`
- Modify: `tests/test_config.py`

**Interfaces:**
- Consumes: enriched `RunOutcome`, `ProgressEvent`, existing config/request validators, and `OpenAICompatibleAdapter` constructor.
- Produces: local `_preflight(config, request) -> None` before adapter creation/model calls.
- Produces: failed Markdown/JSON output whenever request and output directory are usable.
- Produces: safe stderr diagnostics and artifact paths before exit code `2` for failed reviews.

- [ ] **Step 1: Write failing CLI tests**

Add tests for preflight and failed artifacts:

```python
def test_failed_review_writes_diagnostic_artifacts(tmp_path, monkeypatch, capsys):
    config_path, request_path, output = write_valid_cli_inputs(tmp_path, retain_json=True)
    monkeypatch.setattr("round_table.cli.OpenAICompatibleAdapter.from_settings", lambda *a, **k: object())
    failed = {"protocol_version": "1.0", "request_id": "RUN-001", "status": "failed",
              "complete": False, "findings": [], "role_failures": [{
                  "profile": "detail-hawk", "phase": "extract", "model": "model",
                  "kind": "invalid_output", "message": "bad", "required": True}],
              "omitted_sources": []}
    monkeypatch.setattr("round_table.cli.run_review", lambda *a, **k: RunOutcome(failed, "# Failed\n", None))
    assert main(["review", "--config", str(config_path), "--request", str(request_path)]) == 2
    assert (output / "RUN-001.md").read_text() == "# Failed\n"
    assert json.loads((output / "RUN-001.json").read_text())["complete"] is False
    assert str(output / "RUN-001.md") in capsys.readouterr().err


def test_placeholder_config_fails_before_adapter_creation(tmp_path, monkeypatch):
    config_path, request_path, _ = write_example_inputs(tmp_path)
    called = []
    monkeypatch.setattr("round_table.cli.OpenAICompatibleAdapter.from_settings", lambda *a, **k: called.append(1))
    assert main(["review", "--config", str(config_path), "--request", str(request_path)]) == 2
    assert not called
```

Add tests that progress is rendered to stderr, provider messages containing
newlines/control characters are single-line, and API keys do not occur in the
captured output or artifact text.

- [ ] **Step 2: Run focused CLI tests and verify failure**

Run: `python -m pytest tests/test_cli.py tests/test_config.py -v`

Expected: failed review currently raises before `_write_outputs`, emits only
`round-table: review failed`, and creates no artifact.

- [ ] **Step 3: Implement preflight and output-on-failure flow**

Implement `_preflight` checks for non-empty placeholder values (including
`replace-with-your-model`, `provider.example`, and example API-key environment
names), valid HTTP(S) URL structure, environment-variable presence, profile
names/phase compatibility, and generation keys other than `model`/`messages`.
Run it after loading/structurally validating config and request but before
`from_settings`.

Pass `print_progress` into `run_review`. On a failed `RunOutcome`, call the same
atomic `_write_outputs` used for success, print the paths to stderr, print the
rich failure details, and return `2`. Continue returning `2` without artifacts
for failures before a valid request/output destination exists. Ensure exception
messages use the existing safe sanitizer and never include the environment
variable value.

- [ ] **Step 4: Run CLI, package, and full automated verification**

Run: `python -m pytest -q && python -m ruff check . && python -m build`

Expected: all tests pass, Ruff reports no violations, and the wheel builds.

- [ ] **Step 5: Commit CLI diagnostics**

```bash
git add src/round_table/cli.py src/round_table/config.py tests/test_cli.py tests/test_config.py
git commit -m "feat: preserve failed review diagnostics"
```

---

### Task 6: Rewrite Provider-Neutral Onboarding And Add Acceptance Fixture

**Files:**
- Modify: `README.md:1-77`
- Modify: `docs/adapters.md:1-22`
- Create: `examples/providers/nvidia-stepfun.yaml`
- Modify: `tests/test_examples.py`
- Modify: `tests/test_end_to_end_examples.py`

**Interfaces:**
- Consumes: the CLI behavior and preflight contract from Task 5.
- Produces: a literal fresh-clone `python3` walkthrough with no unexplained placeholders.
- Produces: a complete provider example kept separate from the generic product narrative.
- Produces: tests that example configs are structurally valid and contain no placeholder values.

- [ ] **Step 1: Write failing example/onboarding tests**

Add tests that load every committed provider example, validate it as config, and
assert its model IDs, base URL, and API-key environment name are non-empty and
not equal to known placeholders. Assert README contains `python3 -m venv`,
editable install, a one-line review command, source-data privacy text, multiple
model-call timing text, and failed-artifact troubleshooting.

- [ ] **Step 2: Run focused example tests and verify failure**

Run: `python -m pytest tests/test_examples.py tests/test_end_to_end_examples.py -v`

Expected: the new provider-example and README assertions fail because the
current example is intentionally placeholder-based and README uses `python`.

- [ ] **Step 3: Add the complete acceptance configuration**

Create `examples/providers/nvidia-stepfun.yaml` using the current protocol shape:

```yaml
protocol_version: "1.0"
adapter:
  type: openai-compatible
  settings:
    base_url: https://integrate.api.nvidia.com/v1
    api_key_env: NVIDIA_API_KEY
profiles:
  extractor: {prompt: detail-hawk, model: stepfun-ai/step-3.7-flash, required: true}
  reviewers:
    - {prompt: consistency-auditor, model: stepfun-ai/step-3.7-flash, required: true}
    - {prompt: edge-case-devil, model: stepfun-ai/step-3.7-flash, required: true}
  synthesizer: {prompt: synthesizer, model: stepfun-ai/step-3.7-flash, required: true}
execution: {timeout_seconds: 120, retries: 1, concurrency: 3, strict: true}
policy: {changes_requested_at: high}
output: {directory: .round-table/results, retain_json: true}
```

Use a documented environment-variable reference, never a key value. Keep the
root example as a deliberately invalid template only if README clearly labels
it as a template and preflight explains how to replace its placeholders.

- [ ] **Step 4: Rewrite README and adapter documentation**

Start README with the provider-neutral single-adapter contract, then document
the exact POSIX steps using `python3`, the linked fixture config, the audit
request, output paths, and custom-request creation. Explain shell `>` waiting,
missing `python`, credentials, placeholders, permanent statuses, rate limits,
timeouts, one repair attempt, and failed artifacts. Move model-family guidance
out of normative-looking tables and state that all roles must use models exposed
by the same endpoint.

- [ ] **Step 5: Run documentation and full automated verification**

Run: `python -m pytest -q && python -m ruff check . && python -m build`

Expected: PASS.

- [ ] **Step 6: Commit onboarding and fixture**

```bash
git add README.md docs/adapters.md examples/providers/nvidia-stepfun.yaml tests/test_examples.py tests/test_end_to_end_examples.py
git commit -m "docs: add provider-neutral live setup"
```

---

### Task 7: Verify Fresh-Clone Live Reliability

**Files:**
- Modify only if acceptance exposes a defect: the implementation/documentation files from Tasks 1-6.
- Do not commit credentials, live output containing source text, or diagnostic logs with secrets.

**Interfaces:**
- Consumes: the committed README command path and `examples/providers/nvidia-stepfun.yaml`.
- Produces: three consecutive complete live reviews through extraction, reviewers, synthesis, policy, and report writing.
- Requires: explicit user authorization before pushing implementation commits to the public remote.

- [ ] **Step 1: Obtain push authorization and publish the implementation commits**

Inspect `git status`, `git diff`, `git log --oneline -10`, and remote tracking.
After explicit user authorization, push the completed implementation commits to
the public repository. Do not create a tag.

- [ ] **Step 2: Clone the public repository into a clean temporary directory**

Run:

```bash
git clone https://github.com/Venmarc/round-table /tmp/round-table-acceptance
```

Use a process-scoped `NVIDIA_API_KEY`; never write it to the clone or shell
history. Revoke the previously exposed diagnostic key before using a replacement.

- [ ] **Step 3: Follow the README literally**

Run each documented setup command in order from the clean clone, using `python3`
for environment creation and `.venv/bin/python` for verification.

- [ ] **Step 4: Run three complete reviews**

Run the documented audit command three times. For each run, verify the Markdown
and JSON artifacts exist, JSON validates under `result.schema.json`, status is
not `failed`, `complete` is `true`, and the report contains findings or the
expected approved summary.

- [ ] **Step 5: Record acceptance evidence without secrets**

Record model, command shape, duration, status, completeness, repair use, and
artifact validation. Do not commit the live report, API key, authorization
header, or provider response dump.

- [ ] **Step 6: Run final repository verification**

Run: `python -m pytest -q && python -m ruff check . && python -m build && git status --short`

Expected: automated checks and build pass; only intended committed changes are
present. Do not tag a release in this plan.

---

## Self-Review Checklist

- Spec coverage: Tasks 1-2 cover exact schemas, parsing, strict validation, and one repair; Task 3 covers transport classification and bounded retries; Task 4 covers progress and role metadata; Task 5 covers preflight, sanitization, and failed artifacts; Task 6 covers onboarding and the provider fixture; Task 7 covers repeated fresh-clone acceptance.
- Placeholder scan: no task relies on `TBD`, `TODO`, or unspecified implementation decisions; provider values are explicit only in the acceptance fixture.
- Type consistency: `ProgressEvent` and `ProgressCallback` are introduced in Task 2 and consumed by Tasks 3-5; enriched `InvalidModelOutput` is produced in Task 2 and consumed in Task 4; result diagnostic fields are introduced in Task 1 before Task 4 creates them.
- Scope: all tasks deliver pieces of the same reliability release and preserve the existing single-adapter architecture.
- Security: all live credentials remain process-scoped and excluded from repository changes.

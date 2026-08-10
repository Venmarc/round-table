# Usable Pipeline MVP Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Deliver a cloneable, single-adapter Round Table workflow that runs portable starter profiles, validates all model artifacts, applies deterministic policy, and writes a useful Markdown report.

**Architecture:** Package four provider-neutral prompts behind a stable profile manifest. A fixed synchronous pipeline invokes one injected adapter, runs reviewers concurrently, validates JSON at every phase, applies program-owned policy, optionally synthesizes presentation metadata, and renders deterministic Markdown; a minimal command wires configuration, credentials, request loading, and output files together.

**Tech Stack:** Python 3.11+, standard-library `urllib.request`, `concurrent.futures`, `argparse`, `importlib.resources`, PyYAML, JSON Schema Draft 2020-12, pytest, Ruff, hatchling

## Global Constraints

- Keep package version `0.1.0`; do not tag a release in this plan.
- One run uses exactly one adapter and one provider endpoint.
- API keys come only from the environment variable named by `adapter.settings.api_key_env`.
- Canonical prompts contain no provider IDs, model IDs, host commands, runtime frontmatter, private paths, numeric scores, or model-selected verdicts.
- Keep protocol version `1.0` for existing request, requirements, findings, result, and configuration artifacts.
- Model output is JSON text and must validate before crossing a phase boundary.
- Tests use injected fake adapters and never call a live provider.
- Missing required intent evidence performs no model invocation.
- Normal-mode optional-role failure writes a visible partial report and exits zero; strict required-role failure exits nonzero.
- Do not add OpenCode delegation, host installation files, provider fallback, per-profile adapters, automatic context discovery, or automatic chunking.
- Delete the four root drafts only in the same task that proves their packaged replacements pass.

---

### Task 1: Harden Protocol Artifacts For Pipeline Use

**Files:**
- Create: `src/round_table/schemas/synthesis.schema.json`
- Modify: `src/round_table/schemas/request.schema.json`
- Modify: `src/round_table/schemas/result.schema.json`
- Modify: `src/round_table/validation.py`
- Modify: `pyproject.toml`
- Modify: `tests/test_protocol.py`

**Interfaces:**
- Consumes: existing `validate_artifact(schema_name: str, value: object) -> None`
- Produces: `validate_artifact("synthesis", value)` and packaged `synthesis.schema.json`
- Produces: result validation that requires non-empty evidence for every `observed` finding, matching `findings.schema.json`
- Produces: structural request validation with intent preconditions enforced by the pipeline, allowing missing context to become a protocol result instead of a schema exception

- [ ] **Step 1: Write failing protocol tests**

Add these tests to `tests/test_protocol.py`:

```python
def test_result_observed_finding_requires_evidence() -> None:
    finding = {**FINDINGS["findings"][0], "evidence": []}
    invalid = {**RESULT, "findings": [finding]}

    with pytest.raises(ProtocolValidationError, match="non-empty"):
        validate_artifact("result", invalid)


def test_validates_synthesis_artifact() -> None:
    synthesis = {
        "protocol_version": "1.0",
        "request_id": "RUN-001",
        "summary": "The plan omits a required rollback procedure.",
        "finding_order": ["FND-001"],
        "groups": [
            {
                "heading": "Release safety",
                "finding_ids": ["FND-001"],
            }
        ],
    }

    validate_artifact("synthesis", synthesis)


def test_synthesis_rejects_unknown_fields() -> None:
    synthesis = {
        "protocol_version": "1.0",
        "request_id": "RUN-001",
        "summary": "Summary",
        "finding_order": [],
        "groups": [],
        "status": "approved",
    }

    with pytest.raises(ProtocolValidationError, match="status"):
        validate_artifact("synthesis", synthesis)


@pytest.mark.parametrize("intent", ["plan_review", "audit"])
def test_request_schema_allows_pipeline_to_report_missing_context(
    intent: str,
) -> None:
    request = {
        **REQUEST,
        "intent": intent,
        "sources": REQUEST["sources"][:1],
    }

    validate_artifact("request", request)
```

- [ ] **Step 2: Run the focused tests and verify failure**

Run: `python -m pytest tests/test_protocol.py -v`

Expected: the result-evidence test fails because `result.schema.json` lacks the conditional, synthesis tests fail with `Unknown schema: synthesis`, and the missing-context cases fail under the current schema conditionals.

- [ ] **Step 3: Add the synthesis schema and align result finding validation**

Create `synthesis.schema.json` with these exact fields:

```json
{
  "$schema": "https://json-schema.org/draft/2020-12/schema",
  "$id": "https://round-table.dev/schemas/synthesis/1.0",
  "type": "object",
  "required": ["protocol_version", "request_id", "summary", "finding_order", "groups"],
  "properties": {
    "protocol_version": {"const": "1.0"},
    "request_id": {"type": "string", "pattern": "^RUN-[A-Za-z0-9][A-Za-z0-9._-]*$"},
    "summary": {"type": "string", "minLength": 1},
    "finding_order": {
      "type": "array",
      "items": {"type": "string", "pattern": "^FND-[0-9]{3,}$"},
      "uniqueItems": true
    },
    "groups": {
      "type": "array",
      "items": {
        "type": "object",
        "required": ["heading", "finding_ids"],
        "properties": {
          "heading": {"type": "string", "minLength": 1},
          "finding_ids": {
            "type": "array",
            "minItems": 1,
            "items": {"type": "string", "pattern": "^FND-[0-9]{3,}$"},
            "uniqueItems": true
          }
        },
        "additionalProperties": false
      }
    }
  },
  "additionalProperties": false
}
```

Add `"synthesis"` to `SCHEMA_NAMES`, force-include the schema in the wheel, and copy the `finding.allOf` observed-evidence conditional from `findings.schema.json` into `result.schema.json`. Remove only the two intent-dependent `allOf` conditionals from `request.schema.json`; keep intent enums and all source structure unchanged. The pipeline becomes the single owner of `plan_review` and `audit` preconditions so it can return `insufficient_context` without invoking a model.

- [ ] **Step 4: Run protocol and package tests**

Run: `python -m pytest tests/test_protocol.py tests/test_package.py -v`

Expected: all tests pass.

- [ ] **Step 5: Commit the protocol hardening**

```bash
git add pyproject.toml src/round_table/schemas/request.schema.json src/round_table/schemas/result.schema.json src/round_table/schemas/synthesis.schema.json src/round_table/validation.py tests/test_protocol.py
git commit -m "feat: validate synthesis artifacts"
```

---

### Task 2: Package Portable Starter Profiles And Remove Drafts

**Files:**
- Create: `src/round_table/profiles/__init__.py`
- Create: `src/round_table/profiles/manifest.json`
- Create: `src/round_table/profiles/detail-hawk.md`
- Create: `src/round_table/profiles/consistency-auditor.md`
- Create: `src/round_table/profiles/edge-case-devil.md`
- Create: `src/round_table/profiles/synthesizer.md`
- Create: `tests/test_profiles.py`
- Modify: `pyproject.toml`
- Modify: `round-table.example.yaml`
- Delete: `detail-hawk.md`
- Delete: `consistency-auditor.md`
- Delete: `devil-advocate.md`
- Delete: `synthesizer.md`

**Interfaces:**
- Produces: `ProfileDefinition` frozen dataclass with `name`, `phase`, `prompt`, and `output_schema`
- Produces: `load_profile(name: str) -> ProfileDefinition`
- Produces profile names: `detail-hawk`, `consistency-auditor`, `edge-case-devil`, `synthesizer`
- Raises: `ProfileLoadError` for an unknown profile or malformed packaged manifest

- [ ] **Step 1: Write failing profile-resource tests**

Create `tests/test_profiles.py`:

```python
import pytest

from round_table.profiles import ProfileLoadError, load_profile


@pytest.mark.parametrize(
    ("name", "phase", "output_schema"),
    [
        ("detail-hawk", "extract", "requirements"),
        ("consistency-auditor", "review", "findings"),
        ("edge-case-devil", "review", "findings"),
        ("synthesizer", "synthesize", "synthesis"),
    ],
)
def test_loads_packaged_profile(
    name: str, phase: str, output_schema: str
) -> None:
    profile = load_profile(name)

    assert profile.name == name
    assert profile.phase == phase
    assert profile.output_schema == output_schema
    assert "protocol_version" in profile.prompt


@pytest.mark.parametrize(
    "forbidden",
    [
        "@synthesizer",
        "cli-shared-context",
        "AGY",
        "mode: subagent",
        "permission:",
        "model:",
        "/10",
    ],
)
def test_prompts_are_runtime_neutral(forbidden: str) -> None:
    prompts = "\n".join(
        load_profile(name).prompt
        for name in (
            "detail-hawk",
            "consistency-auditor",
            "edge-case-devil",
            "synthesizer",
        )
    )

    assert forbidden not in prompts


def test_rejects_unknown_profile() -> None:
    with pytest.raises(ProfileLoadError, match="unknown-profile"):
        load_profile("unknown-profile")
```

- [ ] **Step 2: Run profile tests and verify import failure**

Run: `python -m pytest tests/test_profiles.py -v`

Expected: collection fails because `round_table.profiles` does not exist.

- [ ] **Step 3: Implement manifest loading and portable prompts**

Define the manifest as:

```json
{
  "detail-hawk": {
    "phase": "extract",
    "prompt": "detail-hawk.md",
    "output_schema": "requirements"
  },
  "consistency-auditor": {
    "phase": "review",
    "prompt": "consistency-auditor.md",
    "output_schema": "findings"
  },
  "edge-case-devil": {
    "phase": "review",
    "prompt": "edge-case-devil.md",
    "output_schema": "findings"
  },
  "synthesizer": {
    "phase": "synthesize",
    "prompt": "synthesizer.md",
    "output_schema": "synthesis"
  }
}
```

Implement resource loading with `importlib.resources.files("round_table.profiles")`. Each prompt must:

- State the role and phase-specific responsibility.
- Describe the incoming JSON payload keys.
- Require one JSON object and no Markdown fences.
- List the exact required output fields from its schema.
- Preserve canonical IDs and evidence semantics.
- Prohibit invention, status selection, and unsupported severity changes where applicable.

Use `prompt` in `round-table.example.yaml` as the stable packaged profile name, not a path:

```yaml
profiles:
  extractor:
    prompt: detail-hawk
    model: provider-model-id
    required: true
    generation:
      temperature: 0
  reviewers:
    - prompt: consistency-auditor
      model: provider-model-id
      required: false
    - prompt: edge-case-devil
      model: provider-model-id
      required: false
  synthesizer:
    prompt: synthesizer
    model: provider-model-id
    required: false
```

Force-include the manifest and four Markdown resources in the wheel.

- [ ] **Step 4: Run profile and configuration tests before deleting drafts**

Run: `python -m pytest tests/test_profiles.py tests/test_config.py -v`

Expected: all tests pass while the source drafts still exist.

- [ ] **Step 5: Delete the four root drafts and rerun tests**

Delete only `detail-hawk.md`, `consistency-auditor.md`, `devil-advocate.md`, and `synthesizer.md`.

Run: `python -m pytest tests/test_profiles.py tests/test_config.py -v`

Expected: all tests still pass from packaged resources.

- [ ] **Step 6: Commit the completed migration**

```bash
git add pyproject.toml round-table.example.yaml src/round_table/profiles tests/test_profiles.py detail-hawk.md consistency-auditor.md devil-advocate.md synthesizer.md
git commit -m "feat: add portable starter profiles"
```

---

### Task 3: Add The Adapter Contract And OpenAI-Compatible Transport

**Files:**
- Create: `src/round_table/adapters.py`
- Create: `tests/test_adapters.py`

**Interfaces:**
- Produces: `ProfileInvocation(profile: str, model: str, messages: tuple[dict[str, str], ...], generation: dict[str, object], timeout_seconds: float)`
- Produces: `ModelAdapter` protocol with `complete(invocation: ProfileInvocation) -> str`
- Produces: `OpenAICompatibleAdapter.from_settings(settings: Mapping[str, object], retries: int) -> OpenAICompatibleAdapter`
- Raises: `AdapterConfigurationError`, `AdapterTimeoutError`, `AdapterProviderError`, and `AdapterResponseError`

- [ ] **Step 1: Write failing adapter tests around the public boundary**

Create `tests/test_adapters.py` with a `FakeResponse` context manager and monkeypatch `round_table.adapters.urlopen`. Cover:

```python
def test_adapter_sends_chat_completion_and_returns_text(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("ROUND_TABLE_API_KEY", "secret")
    captured: dict[str, object] = {}

    def fake_urlopen(request: Request, timeout: float) -> FakeResponse:
        captured["url"] = request.full_url
        captured["authorization"] = request.headers["Authorization"]
        captured["body"] = json.loads(request.data or b"{}")
        captured["timeout"] = timeout
        return FakeResponse(
            {"choices": [{"message": {"content": "{\"ok\": true}"}}]}
        )

    monkeypatch.setattr("round_table.adapters.urlopen", fake_urlopen)
    adapter = OpenAICompatibleAdapter.from_settings(
        {
            "base_url": "https://provider.example/v1",
            "api_key_env": "ROUND_TABLE_API_KEY",
        },
        retries=0,
    )

    text = adapter.complete(INVOCATION)

    assert text == '{"ok": true}'
    assert captured["url"] == "https://provider.example/v1/chat/completions"
    assert captured["authorization"] == "Bearer secret"
    assert captured["timeout"] == 30
    assert captured["body"] == {
        "model": "provider-model-id",
        "messages": [{"role": "system", "content": "Return JSON."}],
        "temperature": 0,
    }
```

Also test:

- Missing `base_url`, `api_key_env`, or environment value raises `AdapterConfigurationError` without making a request.
- `TimeoutError` and `socket.timeout` become `AdapterTimeoutError`.
- `HTTPError` and `URLError` become `AdapterProviderError` after exactly `retries + 1` attempts.
- Missing `choices[0].message.content`, non-string content, and empty content become `AdapterResponseError` without retry.

- [ ] **Step 2: Run adapter tests and verify import failure**

Run: `python -m pytest tests/test_adapters.py -v`

Expected: collection fails because `round_table.adapters` does not exist.

- [ ] **Step 3: Implement the minimal standard-library adapter**

Use a frozen invocation dataclass, a `typing.Protocol`, `urllib.request.Request`, and `urlopen`. Serialize this request body:

```python
body = {
    "model": invocation.model,
    "messages": list(invocation.messages),
    **invocation.generation,
}
```

Normalize `base_url` with `rstrip("/")`, append `/chat/completions`, send `Content-Type: application/json` and `Authorization: Bearer <key>`, and decode a UTF-8 JSON response. Retry only timeout and provider errors. Do not log or store the key.

- [ ] **Step 4: Run adapter tests**

Run: `python -m pytest tests/test_adapters.py -v`

Expected: all tests pass.

- [ ] **Step 5: Commit the adapter**

```bash
git add src/round_table/adapters.py tests/test_adapters.py
git commit -m "feat: add openai compatible adapter"
```

---

### Task 4: Add Profile Invocation And Cross-Artifact Validation

**Files:**
- Create: `src/round_table/invocation.py`
- Create: `src/round_table/semantics.py`
- Create: `tests/test_invocation.py`
- Create: `tests/test_semantics.py`

**Interfaces:**
- Consumes: `ModelAdapter`, `ProfileInvocation`, `load_profile`, and `validate_artifact`
- Produces: `invoke_profile(adapter: ModelAdapter, profile_config: Mapping[str, object], payload: Mapping[str, object], timeout_seconds: float) -> dict[str, Any]`
- Raises: `InvalidModelOutput(profile: str, message: str)` for invalid JSON or schema-invalid model output
- Produces: `validate_run_references(request, requirements, findings_envelopes, synthesis=None) -> None`
- Raises: `SemanticValidationError` for duplicate or unresolved IDs, mismatched request IDs, wrong source profiles, or synthesis references

- [ ] **Step 1: Write failing invocation tests with an injected fake adapter**

Define a local `RecordingAdapter` whose `complete()` stores invocations and returns scripted text. Test that `invoke_profile`:

- Loads the profile named by `profile_config["prompt"]`.
- Sends a system message containing the packaged prompt.
- Sends a user message containing deterministic `json.dumps(payload, sort_keys=True)`.
- Passes model, generation, and timeout unchanged.
- Returns the parsed and schema-valid dictionary.
- Raises `InvalidModelOutput` for JSON arrays, malformed JSON, and schema-invalid objects.

Use this successful extraction response:

```python
json.dumps(
    {
        "protocol_version": "1.0",
        "request_id": "RUN-001",
        "requirements": [],
    }
)
```

- [ ] **Step 2: Write failing semantic validation tests**

In `tests/test_semantics.py`, copy minimal request, requirements, and findings values and verify rejection of:

- Duplicate source IDs.
- Duplicate requirement IDs.
- Duplicate finding IDs after reviewer envelopes are combined.
- A requirement provenance `source_id` absent from the request.
- A finding `requirement_id` absent from the ledger.
- A finding evidence `source_id` absent from the request.
- A findings envelope request ID differing from the request.
- A finding `source_profile` differing from its envelope profile.
- A synthesis `finding_order` or group ID absent from merged findings.
- A synthesis that omits a validated finding from `finding_order`.

- [ ] **Step 3: Run focused tests and verify failure**

Run: `python -m pytest tests/test_invocation.py tests/test_semantics.py -v`

Expected: collection fails because both modules are absent.

- [ ] **Step 4: Implement invocation and semantic checks**

`invoke_profile` must parse with `json.loads`, require a dictionary root, validate against the loaded profile's `output_schema`, and wrap parsing/schema errors in `InvalidModelOutput` without retrying.

`validate_run_references` must validate uniqueness and references using sets, then call `validate_artifact` for every supplied envelope. Synthesis must contain every merged finding exactly once in `finding_order`; groups may reference a finding at most once overall but do not have to include every finding.

- [ ] **Step 5: Run focused tests**

Run: `python -m pytest tests/test_invocation.py tests/test_semantics.py -v`

Expected: all tests pass.

- [ ] **Step 6: Commit invocation boundaries**

```bash
git add src/round_table/invocation.py src/round_table/semantics.py tests/test_invocation.py tests/test_semantics.py
git commit -m "feat: validate profile invocations"
```

---

### Task 5: Implement Deterministic Policy And Markdown Rendering

**Files:**
- Create: `src/round_table/policy.py`
- Create: `src/round_table/rendering.py`
- Create: `tests/test_policy.py`
- Create: `tests/test_rendering.py`

**Interfaces:**
- Produces: `decide_status(findings: Sequence[Mapping[str, object]], role_failures: Sequence[Mapping[str, object]], changes_requested_at: str, strict: bool) -> str`
- Produces: `render_report(result: Mapping[str, object], synthesis: Mapping[str, object] | None = None) -> str`
- Status values remain `approved`, `changes_requested`, `insufficient_context`, and `failed`

- [ ] **Step 1: Write table-driven failing policy tests**

Cover this decision order:

```python
@pytest.mark.parametrize(
    ("findings", "failures", "threshold", "strict", "expected"),
    [
        ([], [], "high", False, "approved"),
        ([finding("medium")], [], "high", False, "approved"),
        ([finding("high")], [], "high", False, "changes_requested"),
        ([finding("blocker")], [], "high", False, "changes_requested"),
        ([], [failure(required=False)], "high", False, "approved"),
        ([], [failure(required=True)], "high", False, "approved"),
        ([], [failure(required=True)], "high", True, "failed"),
        ([], [failure(required=False)], "high", True, "approved"),
    ],
)
```

A required-role failure is `failed` only in strict mode. In normal mode it remains a visible partial result and status is computed from successful findings. Extraction failure remains fatal independently because dependent phases cannot run. Validate `changes_requested_at` against `low`, `medium`, `high`, and `blocker` and raise `ValueError` for anything else.

- [ ] **Step 2: Write failing renderer tests**

Assert that deterministic rendering includes:

- `# Round Table Review: RUN-001`
- Human status `Changes Requested`
- `Complete: no` for a partial result
- Findings ordered by severity, then `finding_order` when valid synthesis exists, then ID
- Finding type, confidence, source profile, canonical requirement IDs, evidence quotes, and recommendation
- Role failure profile, kind, required/optional marker, and message
- Omitted source IDs and reasons
- Synthesized summary and group headings when synthesis exists
- A deterministic summary and all findings when synthesis is absent
- No ANSI escapes or emoji

- [ ] **Step 3: Run policy and rendering tests and verify failure**

Run: `python -m pytest tests/test_policy.py tests/test_rendering.py -v`

Expected: collection fails because the modules do not exist.

- [ ] **Step 4: Implement policy and renderer**

Use this severity order:

```python
SEVERITY_RANK = {"low": 0, "medium": 1, "high": 2, "blocker": 3}
```

Renderer output must be pure and must not mutate result or synthesis values. Treat synthesis only as presentation metadata; result status and finding fields always come from validated program data.

- [ ] **Step 5: Run focused tests**

Run: `python -m pytest tests/test_policy.py tests/test_rendering.py -v`

Expected: all tests pass.

- [ ] **Step 6: Commit policy and rendering**

```bash
git add src/round_table/policy.py src/round_table/rendering.py tests/test_policy.py tests/test_rendering.py
git commit -m "feat: add deterministic review policy"
```

---

### Task 6: Implement The Fixed-Phase Pipeline

**Files:**
- Create: `src/round_table/pipeline.py`
- Create: `tests/fakes.py`
- Create: `tests/test_pipeline.py`

**Interfaces:**
- Consumes: validated configuration/request dictionaries and one `ModelAdapter`
- Produces: `RunOutcome(result: dict[str, Any], markdown: str, synthesis: dict[str, Any] | None)`
- Produces: `run_review(config: Mapping[str, object], request: Mapping[str, object], adapter: ModelAdapter) -> RunOutcome`
- Produces deterministic role failures with existing kinds: `timeout`, `provider_error`, `invalid_output`, `configuration_error`

- [ ] **Step 1: Create the scripted fake adapter**

In `tests/fakes.py`, implement:

```python
class ScriptedAdapter:
    def __init__(self, scripts: dict[str, str | Exception]) -> None:
        self.scripts = scripts
        self.invocations: list[ProfileInvocation] = []

    def complete(self, invocation: ProfileInvocation) -> str:
        self.invocations.append(invocation)
        value = self.scripts[invocation.profile]
        if isinstance(value, Exception):
            raise value
        return value
```

- [ ] **Step 2: Write a successful end-to-end pipeline test**

Build a consolidate request, configuration, requirements response, two findings responses, and synthesis response in `tests/test_pipeline.py`. Assert:

```python
outcome = run_review(config, request, adapter)

assert [call.profile for call in adapter.invocations][0] == "detail-hawk"
assert {call.profile for call in adapter.invocations[1:3]} == {
    "consistency-auditor",
    "edge-case-devil",
}
assert adapter.invocations[-1].profile == "synthesizer"
assert outcome.result["status"] == "changes_requested"
assert outcome.result["complete"] is True
assert [finding["id"] for finding in outcome.result["findings"]] == [
    "FND-001",
    "FND-002",
]
assert "Changes Requested" in outcome.markdown
```

Both reviewer scripts may emit `FND-001`; assert the pipeline renumbers merged findings in configured reviewer order and updates synthesis input to use the normalized IDs.

- [ ] **Step 3: Write failure-semantics pipeline tests**

Add tests proving:

- Missing plan for `plan_review` returns `insufficient_context`, includes one deterministic `missing_evidence` finding, and invokes no profiles.
- Missing evidence for `audit` behaves the same way.
- `consolidate` invokes extraction without plan or evidence sources.
- Extraction timeout, provider error, or invalid output returns `failed`, invokes no dependent role, and records the extractor failure.
- Optional reviewer failure in normal mode keeps successful findings, sets `complete` false, exposes the failure in Markdown, and computes status from successful findings.
- A reviewer configured `required: true` is visible as a partial failure in normal mode and makes the run `failed` in strict mode.
- Optional synthesizer failure uses deterministic rendering, sets `complete` false, and exposes the failure.
- `profiles.synthesizer: null` renders deterministically without a role failure.
- `requested_profiles` restricts reviewers to named configured profiles and rejects an unknown requested profile as a configuration failure before extraction.
- Reviewer execution never exceeds configured concurrency; use blocking events and an active-call counter, not timing assertions.
- Same validated inputs produce byte-identical result dictionaries and Markdown.

- [ ] **Step 4: Run pipeline tests and verify failure**

Run: `python -m pytest tests/test_pipeline.py -v`

Expected: collection fails because `round_table.pipeline` does not exist.

- [ ] **Step 5: Implement pipeline orchestration**

Implement private operations in `pipeline.py` for missing-context outcomes, exception-to-role-failure mapping, deterministic finding-ID normalization, reviewer payload construction, and synthesis payload construction. Keep `run_review` as the only public orchestrator; private helpers must return new dictionaries rather than mutate validated input artifacts.

Use `ThreadPoolExecutor(max_workers=config["execution"]["concurrency"])` only for reviewers. Preserve configured reviewer order when merging futures, regardless of completion order. Validate cross-artifact semantics before policy and again after synthesis. Create `complete` from empty `role_failures` and `omitted_sources`; do not let the model set it.

Map exceptions as follows:

```python
AdapterTimeoutError -> "timeout"
AdapterProviderError -> "provider_error"
AdapterResponseError -> "provider_error"
InvalidModelOutput -> "invalid_output"
ProfileLoadError or SemanticValidationError -> "configuration_error"
```

- [ ] **Step 6: Run pipeline and full protocol tests**

Run: `python -m pytest tests/test_pipeline.py tests/test_protocol.py tests/test_semantics.py -v`

Expected: all tests pass.

- [ ] **Step 7: Commit the pipeline**

```bash
git add src/round_table/pipeline.py tests/fakes.py tests/test_pipeline.py
git commit -m "feat: run fixed review pipeline"
```

---

### Task 7: Add The Neutral Review Command And Output Writes

**Files:**
- Create: `src/round_table/cli.py`
- Create: `tests/test_cli.py`
- Modify: `pyproject.toml`

**Interfaces:**
- Produces console script: `round-table = round_table.cli:main`
- Produces: `main(argv: Sequence[str] | None = None) -> int`
- Consumes command: `round-table review --config PATH --request PATH`
- Output names: `<request_id>.md` and, when retained, `<request_id>.json`

- [ ] **Step 1: Write failing command tests with adapter construction patched**

Call `main(argv)` directly with explicit argument lists and use `tmp_path` for config, request, and output. Patch `round_table.cli.OpenAICompatibleAdapter.from_settings` to return `ScriptedAdapter`. Cover:

- Successful review writes `<output.directory>/RUN-001.md`, prints that path, and returns `0`.
- `retain_json: true` writes normalized pretty JSON with a trailing newline.
- Normal partial result writes both configured outputs and returns `0`.
- Invalid YAML, invalid request JSON, non-object JSON, protocol-invalid request, missing credential, unsupported adapter type, extraction failure, strict required-role failure, and output write error return `2`, print one concise message to stderr, and do not print secrets.
- `--help` and missing subcommand follow `argparse` behavior.

- [ ] **Step 2: Run command tests and verify failure**

Run: `python -m pytest tests/test_cli.py -v`

Expected: collection fails because `round_table.cli` does not exist.

- [ ] **Step 3: Implement request loading, adapter construction, and atomic writes**

Register the console script:

```toml
[project.scripts]
round-table = "round_table.cli:main"
```

For output safety, create the configured directory, write each file to a sibling temporary path named `.<filename>.tmp`, and replace the destination with `Path.replace`. Prepare all configured temporary files before replacing any destination. If a replacement fails, report the output error and leave every pre-existing destination untouched unless its own replacement already succeeded; the command makes no cross-file transaction guarantee. Always clean up temporary files and never delete a pre-existing destination.

Support only `adapter.type == "openai-compatible"`. Build it with `OpenAICompatibleAdapter.from_settings(config["adapter"]["settings"], retries=config["execution"]["retries"])`.

- [ ] **Step 4: Run command tests**

Run: `python -m pytest tests/test_cli.py -v`

Expected: all tests pass.

- [ ] **Step 5: Verify the installed-style module entry point**

Run: `python -m round_table.cli --help`

Expected: help lists the `review` subcommand and exits zero.

- [ ] **Step 6: Commit the command**

```bash
git add pyproject.toml src/round_table/cli.py tests/test_cli.py
git commit -m "feat: add neutral review command"
```

---

### Task 8: Add End-To-End Examples, Documentation, And Release Proof

**Files:**
- Create: `examples/code-review/config.yaml`
- Create: `examples/code-review/request.json`
- Create: `examples/code-review/responses/requirements.json`
- Create: `examples/code-review/responses/consistency-auditor.json`
- Create: `examples/code-review/responses/edge-case-devil.json`
- Create: `examples/code-review/responses/synthesis.json`
- Create: `examples/event-plan/config.yaml`
- Create: `examples/event-plan/request.json`
- Create: `examples/event-plan/responses/requirements.json`
- Create: `examples/event-plan/responses/consistency-auditor.json`
- Create: `examples/event-plan/responses/edge-case-devil.json`
- Create: `examples/event-plan/responses/synthesis.json`
- Create: `tests/test_end_to_end_examples.py`
- Create: `docs/adapters.md`
- Modify: `README.md`
- Modify: `docs/protocol.md`
- Modify: `docs/roadmap.md`
- Modify: `tests/test_package.py`

**Interfaces:**
- Consumes: public `load_config`, `run_review`, and `ScriptedAdapter`
- Produces: two deterministic example runs, each ending in validated result data and Markdown
- Documents: generic OpenAI-compatible configuration and model-family recommendations without promising quotas or availability

- [ ] **Step 1: Write failing fixture-driven end-to-end tests**

Parameterize `tests/test_end_to_end_examples.py` over `examples/code-review` and `examples/event-plan`. Load each config, request, and response file; script responses by profile; run `run_review`; then assert:

```python
validate_artifact("result", outcome.result)
assert outcome.result["complete"] is True
assert outcome.result["status"] in {"approved", "changes_requested"}
assert outcome.markdown.startswith("# Round Table Review:")
assert "Role Failures" not in outcome.markdown
```

The code fixture must use `audit` with an `evidence` source. The event fixture must use `plan_review` with a `plan` source. Each must produce at least one canonical requirement and one finding referencing it.

- [ ] **Step 2: Run the example test and verify fixture failure**

Run: `python -m pytest tests/test_end_to_end_examples.py -v`

Expected: both cases fail because their files do not exist.

- [ ] **Step 3: Add complete deterministic example fixtures**

Use the same stable profile names as the package manifest. Keep provider settings syntactically runnable but explicitly non-live:

```yaml
adapter:
  type: openai-compatible
  settings:
    base_url: https://provider.example/v1
    api_key_env: ROUND_TABLE_API_KEY
```

Response files must individually validate against `requirements`, `findings`, or `synthesis`, and all IDs must resolve within their example run.

- [ ] **Step 4: Update public documentation**

Update README status from contract-only to usable MVP and document:

```bash
python -m venv .venv
.venv/bin/pip install -e ".[dev]"
export ROUND_TABLE_API_KEY="your-provider-key"
.venv/bin/round-table review \
  --config round-table.example.yaml \
  --request examples/audit/request.json
```

State that the example model IDs and base URL must match one compatible provider. Add a concise "What works" and "Deferred" section matching the approved design.

In `docs/adapters.md`, document `base_url`, `api_key_env`, one-adapter-per-run behavior, endpoint expectations, errors, retries, and this non-normative table:

| Role | Recommended family | Alternative |
| --- | --- | --- |
| Detail Hawk | DeepSeek V4 Flash | DeepSeek V4 Pro |
| Consistency Auditor | GLM 5.2 | MiniMax M3 |
| Edge-Case Devil | MiniMax M3 | GLM 5.2 |
| Synthesizer | MiMo v2.5 | DeepSeek V4 Flash |

Explain that users need one coherent lineup offered by their chosen endpoint. Do not document OpenCode free-model delegation as implemented.

Update protocol docs to include synthesis as presentation metadata and roadmap progress to mark portable profiles, pipeline, policy, renderer, reference adapter, and neutral command complete while leaving host integrations and richer adapters pending.

- [ ] **Step 5: Extend wheel resource assertions**

Update `tests/test_package.py` to load all six schemas and all four profiles through public resource APIs. Do not inspect repository-relative resource paths in this test.

- [ ] **Step 6: Run all tests and lint**

Run: `python -m pytest -v`

Expected: all tests pass.

Run: `python -m ruff check .`

Expected: `All checks passed!`

- [ ] **Step 7: Build distributions and verify clean-wheel resources**

Run: `rm -rf dist && python -m build`

Expected: source distribution and wheel build successfully.

Run in a temporary virtual environment outside the repository:

```bash
python -m venv /tmp/round-table-wheel-test
/tmp/round-table-wheel-test/bin/pip install --force-reinstall dist/round_table_review-0.1.0-py3-none-any.whl
/tmp/round-table-wheel-test/bin/python -c "from round_table.profiles import load_profile; from round_table.validation import load_schema; [load_schema(name) for name in ('config', 'request', 'requirements', 'findings', 'result', 'synthesis')]; [load_profile(name) for name in ('detail-hawk', 'consistency-auditor', 'edge-case-devil', 'synthesizer')]; print('wheel resources ok')"
```

Expected: prints `wheel resources ok`.

- [ ] **Step 8: Verify root drafts are absent and worktree scope is correct**

Run: `test ! -e detail-hawk.md && test ! -e consistency-auditor.md && test ! -e devil-advocate.md && test ! -e synthesizer.md`

Expected: exits zero.

Run: `git status --short`

Expected: only Task 8 documentation, examples, and tests are modified or untracked.

- [ ] **Step 9: Commit examples and release proof**

```bash
git add README.md docs/adapters.md docs/protocol.md docs/roadmap.md examples/code-review examples/event-plan tests/test_end_to_end_examples.py tests/test_package.py
git commit -m "docs: publish usable pipeline workflow"
```

---

## Final Verification

- [ ] Run: `python -m pytest -v`

Expected: all tests pass with no skips except an explicitly marked opt-in live-provider smoke test, if one is later added.

- [ ] Run: `python -m ruff check .`

Expected: `All checks passed!`

- [ ] Run: `python -m build`

Expected: both distribution formats build successfully.

- [ ] Run: `git status --short`

Expected: clean worktree.

- [ ] Perform the release gate outside this implementation session: clone into a neutral directory, install the wheel, configure one real compatible endpoint, run one review, and inspect both JSON and Markdown before creating tag `v0.1.0`.

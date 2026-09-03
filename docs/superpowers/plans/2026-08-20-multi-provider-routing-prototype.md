# Multi-Provider Routing Prototype Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Add deterministic per-profile routing across named OpenAI-compatible providers, with ordered fallback and per-provider concurrency limits.

**Architecture:** Keep each provider adapter as a transport-only `ModelAdapter`. Add a route executor between profile invocation and transport. It resolves named policies, enforces provider semaphores, classifies fallback, and returns selected-route metadata without changing review semantics.

**Tech Stack:** Python 3.11+, standard-library threading and concurrent futures, urllib, PyYAML, JSON Schema Draft 2020-12, pytest, Ruff, hatchling.

## Global Constraints

- Follow `docs/superpowers/specs/2026-08-20-multi-provider-routing-design.md`.
- Configuration protocol is `1.1`; result protocol remains `1.0`.
- Do not support the old single-adapter configuration in the prototype.
- Support only `openai-compatible` named providers.
- Preserve strict schema validation and one same-route repair attempt.
- Keep route order deterministic.
- Never log or persist credentials or authorization headers.
- Do not add model discovery, dynamic scheduling, voting, or provider-specific code.
- Do not modify or commit `.round-table/` or the nested `round-table/` repository.

---

### Task 1: Define Configuration 1.1

**Files:**
- Modify: `src/round_table/schemas/config.schema.json`
- Modify: `src/round_table/config.py`
- Modify: `tests/test_config.py`
- Modify: `round-table.example.yaml`

**Interfaces:**
- Produces: config mappings with `providers`, `policies`, and profile `policy` references.
- Produces: `validate_runtime_config(config: dict[str, Any]) -> None` validation for references and duplicate routes.
- Removes: top-level `adapter` and profile `model` from configuration `1.1`.

- [ ] **Step 1: Write failing schema tests**

Add fixtures for one valid provider/policy configuration. Test rejection of the
old `adapter` shape, unknown route providers, unknown profile policies, empty
routes, duplicate provider/model pairs, non-positive provider concurrency, and
generation keys `model` and `messages`.

- [ ] **Step 2: Verify the focused tests fail**

Run: `.venv/bin/python -m pytest tests/test_config.py -v`

Expected: new `1.1` configuration tests fail against the `1.0` schema.

- [ ] **Step 3: Implement the schema and runtime reference checks**

Use JSON Schema definitions shaped as:

```json
"providers": {
  "type": "object",
  "minProperties": 1,
  "additionalProperties": {"$ref": "#/$defs/provider"}
},
"policies": {
  "type": "object",
  "minProperties": 1,
  "additionalProperties": {"$ref": "#/$defs/policy"}
}
```

Set profile required keys to `prompt`, `policy`, and `required`. In
`validate_runtime_config`, resolve every route provider and profile policy and
reject duplicate `(provider, model)` route pairs with specific names.

- [ ] **Step 4: Update the example configuration**

Use placeholder provider aliases and models while preserving its intentionally
invalid onboarding role. Include two providers and one fallback policy so the
new shape is visible.

- [ ] **Step 5: Run focused tests**

Run: `.venv/bin/python -m pytest tests/test_config.py tests/test_examples.py -v`

Expected: PASS.

- [ ] **Step 6: Commit**

```bash
git add src/round_table/schemas/config.schema.json src/round_table/config.py tests/test_config.py round-table.example.yaml
git commit -m "feat: define named provider routing config"
```

---

### Task 2: Add Route Types And Executor

**Files:**
- Create: `src/round_table/routing.py`
- Modify: `src/round_table/adapters.py`
- Create: `tests/test_routing.py`
- Modify: `tests/fakes.py`

**Interfaces:**
- Produces: `Route(provider: str, model: str, index: int)` frozen dataclass.
- Produces: `RouteAttempt(provider, model, index, kind, message, status)` frozen dataclass.
- Produces: `RouteResponse(text: str, route: Route, attempts: tuple[RouteAttempt, ...])` frozen dataclass.
- Produces: `RoutesExhausted(attempts: tuple[RouteAttempt, ...])` exception.
- Produces: `RouteExecutor.complete(policy: str, invocation: ProfileInvocation, route: Route | None = None) -> RouteResponse`.
- Consumes: `dict[str, ModelAdapter]`, policy configuration, and provider concurrency values.

- [ ] **Step 1: Write route-order and classification tests**

Use provider-keyed scripted adapters. Assert `503`, timeout, network failure,
`429`, `404`, and `410` advance to the next route. Assert `400`, `401`, `403`,
and `422` stop on the first route. Assert route retries occur inside the adapter
before the executor receives the final error.

- [ ] **Step 2: Verify route tests fail**

Run: `.venv/bin/python -m pytest tests/test_routing.py -v`

Expected: import failure for `round_table.routing`.

- [ ] **Step 3: Add immutable route result types and failure conversion**

Implement a private classifier that permits fallback only for
`AdapterTimeoutError` and retryable `AdapterProviderError`, plus provider errors
with status `404` or `410`. Preserve bounded sanitized error details.

- [ ] **Step 4: Implement ordered route execution**

Clone `ProfileInvocation` with the route model using `dataclasses.replace`.
Acquire the named provider semaphore around each `adapter.complete` call. Append
one `RouteAttempt` after each eligible failure. Raise the original non-eligible
error immediately. Raise `RoutesExhausted` after all routes fail.

- [ ] **Step 5: Test concurrency and release behavior**

Use blocking fake adapters and `threading.Event`. Assert active calls never
exceed each provider limit. Assert an exception releases a slot and lets the
next waiting call run. Assert providers have independent limits.

- [ ] **Step 6: Run routing and adapter tests**

Run: `.venv/bin/python -m pytest tests/test_routing.py tests/test_adapters.py -v`

Expected: PASS.

- [ ] **Step 7: Commit**

```bash
git add src/round_table/routing.py src/round_table/adapters.py tests/test_routing.py tests/fakes.py
git commit -m "feat: execute ordered provider routes"
```

---

### Task 3: Build Named Provider Registry In CLI Preflight

**Files:**
- Modify: `src/round_table/cli.py`
- Modify: `tests/test_cli.py`

**Interfaces:**
- Produces: `_build_route_executor(config, progress) -> RouteExecutor`.
- Produces: preflight validation for every provider URL, credential, adapter type, placeholder, and route model.
- Consumes: `OpenAICompatibleAdapter.from_settings` once per named provider.

- [ ] **Step 1: Write failing preflight tests**

Assert every routed provider requires a present credential. Assert missing
fallback credentials fail before any adapter call. Assert malformed URLs,
unsupported adapter types, placeholders, and invalid concurrency fail with the
provider alias in the message.

- [ ] **Step 2: Verify CLI tests fail**

Run: `.venv/bin/python -m pytest tests/test_cli.py -v`

Expected: failures because CLI still reads `config["adapter"]`.

- [ ] **Step 3: Implement named provider preflight and registry creation**

Iterate providers in configuration order. Collect every present secret for CLI
redaction. Build one `OpenAICompatibleAdapter` per provider. Pass provider limits
and policy mappings to `RouteExecutor`.

- [ ] **Step 4: Verify secret redaction across providers**

Add one fake error containing each configured secret. Assert neither stderr,
Markdown, nor JSON contains either secret.

- [ ] **Step 5: Run focused tests**

Run: `.venv/bin/python -m pytest tests/test_cli.py tests/test_config.py -v`

Expected: PASS.

- [ ] **Step 6: Commit**

```bash
git add src/round_table/cli.py tests/test_cli.py
git commit -m "feat: build named provider registry"
```

---

### Task 4: Route Profile Invocation And Pin Repair

**Files:**
- Modify: `src/round_table/invocation.py`
- Modify: `tests/test_invocation.py`

**Interfaces:**
- Changes: `invoke_profile(executor: RouteExecutor, profile_config, payload, timeout_seconds, progress=None) -> ProfileResult`.
- Produces: `ProfileResult(value: dict[str, Any], route: Route, attempts: tuple[RouteAttempt, ...])` frozen dataclass.
- Consumes: profile `policy` instead of profile `model`.
- Pins: repair to the initial successful `Route` through `RouteExecutor.complete(..., route=selected_route)`.

- [ ] **Step 1: Write failing invocation routing tests**

Assert initial output can come from a fallback route. Assert valid initial output
makes no repair. Assert invalid output repairs on the same provider/model. Assert
invalid repaired output raises `InvalidModelOutput` and does not try another
route.

- [ ] **Step 2: Verify tests fail**

Run: `.venv/bin/python -m pytest tests/test_invocation.py -v`

Expected: failures because invocation accepts one adapter and requires `model`.

- [ ] **Step 3: Implement `ProfileResult` and routed invocation**

Keep schema messages, strict parsing, and one repair unchanged. Use the selected
route model in repair events and `InvalidModelOutput`. Carry prior route attempts
in `ProfileResult`.

- [ ] **Step 4: Run invocation and routing tests**

Run: `.venv/bin/python -m pytest tests/test_invocation.py tests/test_routing.py -v`

Expected: PASS.

- [ ] **Step 5: Commit**

```bash
git add src/round_table/invocation.py tests/test_invocation.py
git commit -m "feat: route profile invocation"
```

---

### Task 5: Integrate Routing With Pipeline Diagnostics

**Files:**
- Modify: `src/round_table/pipeline.py`
- Modify: `src/round_table/schemas/result.schema.json`
- Modify: `src/round_table/rendering.py`
- Modify: `tests/test_pipeline.py`
- Modify: `tests/test_protocol.py`
- Modify: `tests/test_rendering.py`

**Interfaces:**
- Changes: `run_review(config, request, executor: RouteExecutor, progress=None) -> RunOutcome`.
- Adds: optional `role_failure.route_attempts` to result schema `1.0`.
- Preserves: deterministic reviewer merge, strict mode, optional roles, policy status, and synthesis behavior.

- [ ] **Step 1: Write failing pipeline and protocol tests**

Cover fallback extraction success, fallback reviewer success, all extraction
routes failing, one reviewer exhausting routes, all reviewers failing, synthesis
failure, and deterministic finding IDs. Validate ordered route attempts in a
result artifact.

- [ ] **Step 2: Verify focused tests fail**

Run: `.venv/bin/python -m pytest tests/test_pipeline.py tests/test_protocol.py tests/test_rendering.py -v`

Expected: failures because the pipeline accepts one adapter and result schema
does not permit route attempts.

- [ ] **Step 3: Integrate `ProfileResult`**

Use `.value` for requirements, findings, and synthesis. Use selected route data
for progress. Convert `RoutesExhausted.attempts` to sanitized dictionaries in
`_failure`. Keep invalid-output failures on their selected provider/model.

- [ ] **Step 4: Extend result schema and report rendering**

Add optional route attempts with required `provider`, `model`, `route_index`,
`kind`, and `message`, plus optional integer `status`. Render attempted routes
under role failures without exposing response bodies beyond current bounded
diagnostics.

- [ ] **Step 5: Run focused tests**

Run: `.venv/bin/python -m pytest tests/test_pipeline.py tests/test_protocol.py tests/test_rendering.py -v`

Expected: PASS.

- [ ] **Step 6: Commit**

```bash
git add src/round_table/pipeline.py src/round_table/schemas/result.schema.json src/round_table/rendering.py tests/test_pipeline.py tests/test_protocol.py tests/test_rendering.py
git commit -m "feat: report provider fallback attempts"
```

---

### Task 6: Update Examples And Documentation

**Files:**
- Modify: `examples/providers/nvidia-stepfun.yaml`
- Create: `examples/providers/multi-provider.yaml`
- Modify: `README.md`
- Modify: `docs/adapters.md`
- Modify: `docs/roadmap.md`
- Modify: `tests/test_end_to_end_examples.py`

**Interfaces:**
- Produces: complete single-provider policy example for NVIDIA.
- Produces: placeholder multi-provider example that fails preflight until users set real model IDs and credentials.

- [ ] **Step 1: Write failing example tests**

Assert every example validates against configuration `1.1`. Assert the NVIDIA
fixture contains one named provider and one policy. Assert the multi-provider
fixture contains at least two providers and an ordered fallback.

- [ ] **Step 2: Verify example tests fail**

Run: `.venv/bin/python -m pytest tests/test_examples.py tests/test_end_to_end_examples.py -v`

Expected: existing examples fail the new schema.

- [ ] **Step 3: Convert examples and update documentation**

Document named providers, policies, fallback eligibility, retry-before-fallback,
per-provider concurrency, required fallback credentials, and external provider
risk. Remove statements that one endpoint serves every role.

- [ ] **Step 4: Run example and CLI tests**

Run: `.venv/bin/python -m pytest tests/test_examples.py tests/test_end_to_end_examples.py tests/test_cli.py -v`

Expected: PASS.

- [ ] **Step 5: Commit**

```bash
git add examples/providers/nvidia-stepfun.yaml examples/providers/multi-provider.yaml README.md docs/adapters.md docs/roadmap.md tests/test_end_to_end_examples.py
git commit -m "docs: explain multi-provider routing"
```

---

### Task 7: Full Verification And Prototype Acceptance

**Files:**
- Modify only files required to correct verified failures from Tasks 1-6.

**Interfaces:**
- Verifies all configuration, routing, invocation, pipeline, CLI, packaging, and documentation contracts.

- [ ] **Step 1: Run the full test suite**

Run: `.venv/bin/python -m pytest -q`

Expected: all tests pass.

- [ ] **Step 2: Run static checks and package build**

Run: `.venv/bin/python -m ruff check .`

Expected: PASS.

Run: `.venv/bin/python -m build`

Expected: source distribution and wheel build successfully.

- [ ] **Step 3: Check patch integrity**

Run: `git diff --check`

Expected: no whitespace errors.

- [ ] **Step 4: Run fake-provider acceptance scenarios**

Run the focused tests for primary success, transient fallback success,
unavailable-model fallback success, permanent failure stop, provider concurrency,
same-route repair, all-routes failure, and secret redaction.

Expected: every scenario passes without external network access.

- [ ] **Step 5: Inspect worktree scope**

Run: `git status --short`

Expected: only approved source, test, example, and documentation files are
modified. `.round-table/` and nested `round-table/` remain untracked and
untouched.

- [ ] **Step 6: Commit verification fixes if required**

Create a new commit only when verification required a code or documentation
change. Do not create an empty commit.

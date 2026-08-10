# Foundation And Protocol Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Create an MIT-licensed, installable Python repository that validates versioned Round Table configuration and protocol artifacts without invoking any model.

**Architecture:** This milestone establishes contracts before orchestration. JSON Schema Draft 2020-12 files are packaged with a small Python validation API; users author YAML configuration, while request, requirements, findings, failures, and results use JSON-compatible Python values internally. Public fixtures and tests prove the three review intents and cross-artifact references without committing to a provider adapter or pipeline implementation.

**Tech Stack:** Python 3.11+, hatchling, PyYAML 6.x, jsonschema 4.x, pytest 8.x, Ruff 0.12.x, JSON Schema Draft 2020-12

## Global Constraints

- Use ASCII in source and configuration files unless quoted source evidence requires Unicode.
- License the repository under MIT.
- Claim contract-level agent agnosticism only; do not claim universal drop-in compatibility.
- Users provide natural-language instructions; host integrations resolve conversation and workspace references.
- Use validated JSON-compatible values as the internal protocol and Markdown as the eventual default human-facing output.
- Keep phases fixed and profiles replaceable; do not add a general orchestration graph.
- Do not add model invocation, synthesis, a terminal CLI, autonomous remediation, or workspace discovery in this milestone.
- Preserve the four root prompt drafts until a later prompt-migration milestone has tested replacements.
- Treat `docs/superpowers/specs/2026-08-10-round-table-design.md` as the product source of truth.

---

## Planned File Structure

```text
round-table/
|-- .gitignore                         # Python artifacts and local AGENTS.md
|-- LICENSE                            # MIT license
|-- README.md                          # Public purpose, boundaries, and milestone status
|-- pyproject.toml                     # Package metadata, dependencies, pytest, and Ruff
|-- round-table.example.yaml           # Documented starter configuration
|-- src/round_table/
|   |-- __init__.py                    # Public package version
|   |-- config.py                      # YAML loading and config validation
|   |-- validation.py                  # Schema registry and artifact validation API
|   `-- schemas/
|       |-- config.schema.json
|       |-- request.schema.json
|       |-- requirements.schema.json
|       |-- findings.schema.json
|       `-- result.schema.json
|-- examples/
|   |-- consolidate/request.json
|   |-- plan-review/request.json
|   |-- audit/request.json
|   |-- shared/requirements.json
|   |-- shared/findings.json
|   `-- shared/result.json
|-- tests/
|   |-- test_package.py
|   |-- test_config.py
|   |-- test_protocol.py
|   `-- test_examples.py
`-- docs/
    |-- protocol.md
    `-- roadmap.md
```

`AGENTS.md` is intentionally absent from the tracked structure. If local build
instructions are useful during execution, create a root `AGENTS.md` after
`.gitignore` exists and confirm `git status --ignored --short AGENTS.md` reports
it as ignored.

---

### Task 1: Public Repository And Installable Package Skeleton

**Files:**
- Create: `.gitignore`
- Create: `LICENSE`
- Create: `README.md`
- Create: `pyproject.toml`
- Create: `src/round_table/__init__.py`
- Create: `src/round_table/schemas/__init__.py`
- Create: `tests/test_package.py`
- Create: `docs/roadmap.md`
- Preserve: `detail-hawk.md`
- Preserve: `consistency-auditor.md`
- Preserve: `devil-advocate.md`
- Preserve: `synthesizer.md`

**Interfaces:**
- Consumes: approved design at `docs/superpowers/specs/2026-08-10-round-table-design.md`
- Produces: importable package `round_table`; constant `round_table.__version__: str`; development commands `python -m pytest` and `python -m ruff check .`

- [ ] **Step 1: Initialize Git and inspect the starting point**

Run:

```bash
git init -b main
git status --short
```

Expected: Git initializes on `main`; status lists the four prompt
drafts and `docs/` as untracked. Do not stage or delete the prompt drafts.

- [ ] **Step 2: Write the failing package metadata test**

Create `tests/test_package.py`:

```python
import round_table


def test_package_exposes_version() -> None:
    assert round_table.__version__ == "0.1.0"
```

- [ ] **Step 3: Run the test to verify it fails**

Run:

```bash
python -m pytest tests/test_package.py -v
```

Expected: FAIL because pytest and/or `round_table` are not installed yet.

- [ ] **Step 4: Add package metadata and the minimal package**

Create `pyproject.toml`:

```toml
[build-system]
requires = ["hatchling>=1.27,<2"]
build-backend = "hatchling.build"

[project]
name = "round-table-review"
version = "0.1.0"
description = "Agent-agnostic contracts for multi-perspective artifact review"
readme = "README.md"
requires-python = ">=3.11"
license = { file = "LICENSE" }
authors = [{ name = "Round Table contributors" }]
dependencies = [
  "jsonschema>=4.23,<5",
  "PyYAML>=6.0.2,<7",
]

[project.optional-dependencies]
dev = [
  "build>=1.2,<2",
  "pytest>=8.3,<9",
  "ruff>=0.12,<0.13",
]

[tool.hatch.build.targets.wheel]
packages = ["src/round_table"]

[tool.hatch.build.targets.wheel.force-include]
"src/round_table/schemas/config.schema.json" = "round_table/schemas/config.schema.json"
"src/round_table/schemas/request.schema.json" = "round_table/schemas/request.schema.json"
"src/round_table/schemas/requirements.schema.json" = "round_table/schemas/requirements.schema.json"
"src/round_table/schemas/findings.schema.json" = "round_table/schemas/findings.schema.json"
"src/round_table/schemas/result.schema.json" = "round_table/schemas/result.schema.json"

[tool.pytest.ini_options]
addopts = "-ra"
testpaths = ["tests"]

[tool.ruff]
target-version = "py311"
line-length = 88

[tool.ruff.lint]
select = ["E", "F", "I", "UP", "B", "SIM"]
```

Create `src/round_table/__init__.py`:

```python
"""Round Table protocol contracts."""

__version__ = "0.1.0"
```

Create an empty `src/round_table/schemas/__init__.py` so the forced package
resource directory exists before the editable install.

Create `.gitignore`:

```gitignore
AGENTS.md
.venv/
__pycache__/
*.py[cod]
*.egg-info/
.pytest_cache/
.ruff_cache/
build/
dist/
```

Create `LICENSE`:

```text
Copyright (c) 2026 Round Table contributors

Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction, including without limitation the rights
to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software, and to permit persons to whom the Software is
furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all
copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
SOFTWARE.
```

- [ ] **Step 5: Add truthful public documentation for the current milestone**

Create `README.md` with these sections and claims:

```markdown
# Round Table

Round Table is a protocol-first framework for reviewing instructions, plans,
implementations, and other artifacts from multiple specialist perspectives.

## Status

Round Table is at the contract-design stage. This repository currently provides
the protocol and configuration foundation; model adapters and orchestration are
not implemented yet.

## Agent Agnosticism

Round Table targets compatibility at its data, profile, and adapter contracts.
It does not claim that one prompt or slash-command format runs unchanged in
every agent host.

## Intended Flow

1. A host resolves a natural-language instruction and referenced material.
2. An extractor creates a canonical requirements ledger.
3. Configured reviewers emit evidence-backed findings against that ledger.
4. Deterministic policy assigns status.
5. A renderer returns a prioritized Markdown report.

## Development

Requires Python 3.11 or newer.

```bash
python -m venv .venv
.venv/bin/pip install -e ".[dev]"
.venv/bin/python -m pytest
.venv/bin/python -m ruff check .
```

## Design

See `docs/superpowers/specs/2026-08-10-round-table-design.md` for the approved
design and `docs/roadmap.md` for milestone boundaries.

## License

MIT
```

Create `docs/roadmap.md` with these ordered milestones:

1. Foundation and protocol contracts, this plan.
2. Portable starter profiles and removal of the four root drafts.
3. Fixed-phase pipeline, deterministic policy, and Markdown renderer.
4. OpenAI-compatible reference adapter and partial-failure behavior.
5. Host skills for full-table and individual-role invocation.
6. Terminal CLI and additional compatibility adapters.

State explicitly that starter model selection is a pre-release configuration
decision, not a prompt contract.

- [ ] **Step 6: Install the project and run the test**

Run:

```bash
python -m venv .venv
.venv/bin/pip install -e ".[dev]"
.venv/bin/python -m pytest tests/test_package.py -v
.venv/bin/python -m ruff check .
```

Expected: one test passes and Ruff reports no errors.

- [ ] **Step 7: Verify local agent instructions cannot be committed accidentally**

Create a local root `AGENTS.md` containing only:

```markdown
# Local Build Instructions

Follow the approved design and the active plan under `docs/superpowers/`.
Do not delete the root prompt drafts until their portable replacements pass.
```

Run:

```bash
git status --ignored --short AGENTS.md
```

Expected: `!! AGENTS.md`, proving it is ignored. Do not force-add it.

- [ ] **Step 8: Commit the repository foundation**

Run:

```bash
git add .gitignore LICENSE README.md pyproject.toml src/round_table/__init__.py src/round_table/schemas/__init__.py tests/test_package.py docs/roadmap.md docs/superpowers detail-hawk.md consistency-auditor.md devil-advocate.md synthesizer.md
git commit -m "chore: establish round table package foundation"
```

Expected: one root commit containing the approved design, this plan, package
foundation, and the four root prompts preserved as migration source material.

---

### Task 2: Versioned Configuration Contract

**Files:**
- Create: `src/round_table/schemas/config.schema.json`
- Create: `src/round_table/validation.py`
- Create: `src/round_table/config.py`
- Create: `round-table.example.yaml`
- Create: `tests/test_config.py`

**Interfaces:**
- Consumes: package resource directory `round_table.schemas`
- Produces: `validate_artifact(schema_name: str, value: object) -> None`; `load_config(path: str | Path) -> dict[str, object]`
- Raises: `round_table.validation.ProtocolValidationError`; `round_table.config.ConfigLoadError`

- [ ] **Step 1: Write failing configuration tests**

Create `tests/test_config.py`:

```python
from pathlib import Path

import pytest

from round_table.config import ConfigLoadError, load_config
from round_table.validation import ProtocolValidationError


def test_loads_example_configuration() -> None:
    config = load_config(Path("round-table.example.yaml"))

    assert config["protocol_version"] == "1.0"
    assert config["adapter"]["type"] == "openai-compatible"
    assert config["profiles"]["extractor"]["required"] is True


def test_rejects_unknown_configuration_keys(tmp_path: Path) -> None:
    path = tmp_path / "round-table.yaml"
    path.write_text("protocol_version: '1.0'\nunknown: true\n", encoding="utf-8")

    with pytest.raises(ProtocolValidationError, match="unknown"):
        load_config(path)


def test_rejects_non_mapping_yaml(tmp_path: Path) -> None:
    path = tmp_path / "round-table.yaml"
    path.write_text("- not\n- a\n- mapping\n", encoding="utf-8")

    with pytest.raises(ConfigLoadError, match="mapping"):
        load_config(path)
```

- [ ] **Step 2: Run tests to verify they fail**

Run:

```bash
.venv/bin/python -m pytest tests/test_config.py -v
```

Expected: collection fails because `round_table.config` and
`round_table.validation` do not exist.

- [ ] **Step 3: Define the configuration schema**

Create `src/round_table/schemas/config.schema.json` using Draft 2020-12 with:

- `$id`: `https://round-table.dev/schemas/config/1.0`
- Required top-level properties: `protocol_version`, `adapter`, `profiles`,
  `execution`, `policy`, and `output`
- `additionalProperties: false` at every object controlled by the framework
- `protocol_version` fixed to `"1.0"`
- `adapter.type` as a non-empty string and `adapter.settings` as an open object
  whose provider-specific keys are preserved
- `profiles.extractor` as a required profile object
- `profiles.reviewers` as an array of profile objects
- `profiles.synthesizer` as an optional profile object or null
- Profile properties: `prompt`, `model`, `required`, and optional `generation`
- Execution properties: positive `timeout_seconds`, non-negative `retries`,
  positive `concurrency`, and Boolean `strict`
- Policy property `changes_requested_at` with enum `low`, `medium`, `high`, or
  `blocker`
- Output properties: `directory` and `retain_json`

Use `$defs.profile` for the shared profile structure. Keep `generation` open so
adapters can accept supported settings without changing the core schema.

- [ ] **Step 4: Implement schema validation**

Create `src/round_table/validation.py`:

```python
from importlib.resources import files
import json
from typing import Any

from jsonschema import Draft202012Validator


SCHEMA_NAMES = {
    "config",
    "request",
    "requirements",
    "findings",
    "result",
}


class ProtocolValidationError(ValueError):
    """Raised when a value violates a Round Table protocol schema."""


def load_schema(schema_name: str) -> dict[str, Any]:
    if schema_name not in SCHEMA_NAMES:
        raise ValueError(f"Unknown schema: {schema_name}")
    resource = files("round_table.schemas").joinpath(
        f"{schema_name}.schema.json"
    )
    return json.loads(resource.read_text(encoding="utf-8"))


def validate_artifact(schema_name: str, value: object) -> None:
    schema = load_schema(schema_name)
    validator = Draft202012Validator(schema)
    errors = sorted(validator.iter_errors(value), key=lambda error: list(error.path))
    if errors:
        details = "; ".join(
            f"{'/'.join(map(str, error.path)) or '<root>'}: {error.message}"
            for error in errors
        )
        raise ProtocolValidationError(details)
```

The empty `src/round_table/schemas/__init__.py` created in Task 1 makes this
directory a package resource.

- [ ] **Step 5: Implement safe YAML loading**

Create `src/round_table/config.py`:

```python
from pathlib import Path
from typing import Any

import yaml

from round_table.validation import validate_artifact


class ConfigLoadError(ValueError):
    """Raised when configuration cannot be parsed into a mapping."""


def load_config(path: str | Path) -> dict[str, Any]:
    config_path = Path(path)
    try:
        value = yaml.safe_load(config_path.read_text(encoding="utf-8"))
    except (OSError, yaml.YAMLError) as error:
        raise ConfigLoadError(str(error)) from error
    if not isinstance(value, dict):
        raise ConfigLoadError("Configuration root must be a mapping")
    validate_artifact("config", value)
    return value
```

- [ ] **Step 6: Add the example configuration**

Create `round-table.example.yaml`:

```yaml
protocol_version: "1.0"
adapter:
  type: openai-compatible
  settings:
    base_url_env: ROUND_TABLE_BASE_URL
    api_key_env: ROUND_TABLE_API_KEY
profiles:
  extractor:
    prompt: prompts/extractor.md
    model: replace-with-your-model
    required: true
    generation:
      temperature: 0
  reviewers:
    - prompt: prompts/reviewers/consistency-auditor.md
      model: replace-with-your-model
      required: false
    - prompt: prompts/reviewers/edge-case-devil.md
      model: replace-with-your-model
      required: false
  synthesizer:
    prompt: prompts/synthesizer.md
    model: replace-with-your-model
    required: false
execution:
  timeout_seconds: 120
  retries: 1
  concurrency: 3
  strict: false
policy:
  changes_requested_at: high
output:
  directory: .round-table/results
  retain_json: false
```

The paths intentionally point to files delivered by the next milestone. Add a
comment in `README.md` that configuration validation can be exercised now but
profile execution is not implemented in this milestone.

- [ ] **Step 7: Run configuration tests and lint**

Run:

```bash
.venv/bin/python -m pytest tests/test_config.py -v
.venv/bin/python -m ruff check src tests
```

Expected: all three configuration tests pass and Ruff reports no errors.

- [ ] **Step 8: Commit the configuration contract**

Run:

```bash
git add src/round_table/schemas src/round_table/validation.py src/round_table/config.py round-table.example.yaml tests/test_config.py README.md
git commit -m "feat: define versioned runtime configuration"
```

---

### Task 3: Request And Canonical Requirements Contracts

**Files:**
- Create: `src/round_table/schemas/request.schema.json`
- Create: `src/round_table/schemas/requirements.schema.json`
- Create: `tests/test_protocol.py`

**Interfaces:**
- Consumes: `validate_artifact(schema_name: str, value: object) -> None`
- Produces: request protocol `1.0`; canonical requirements ledger protocol `1.0`; stable `SRC-*` and `REQ-*` identifiers

- [ ] **Step 1: Write failing request and requirements tests**

Create `tests/test_protocol.py`:

```python
import pytest

from round_table.validation import ProtocolValidationError, validate_artifact


REQUEST = {
    "protocol_version": "1.0",
    "request_id": "RUN-001",
    "intent": "plan_review",
    "instruction": "Review the plan against the supplied brief.",
    "sources": [
        {
            "id": "SRC-001",
            "kind": "instruction",
            "label": "User brief",
            "content": "The plan must include rollback steps.",
        },
        {
            "id": "SRC-002",
            "kind": "plan",
            "label": "Proposed plan",
            "content": "Deploy the change after tests pass.",
        },
    ],
    "requested_profiles": [],
}

REQUIREMENTS = {
    "protocol_version": "1.0",
    "request_id": "RUN-001",
    "requirements": [
        {
            "id": "REQ-001",
            "statement": "The plan includes rollback steps.",
            "type": "constraint",
            "provenance": [
                {
                    "source_id": "SRC-001",
                    "quote": "must include rollback steps",
                }
            ],
            "ambiguity": None,
            "conflicts_with": [],
        }
    ],
}


def test_validates_request_and_requirements() -> None:
    validate_artifact("request", REQUEST)
    validate_artifact("requirements", REQUIREMENTS)


def test_plan_review_requires_a_plan_source() -> None:
    invalid = {**REQUEST, "sources": REQUEST["sources"][:1]}

    with pytest.raises(ProtocolValidationError, match="sources"):
        validate_artifact("request", invalid)


def test_requirement_ids_use_canonical_format() -> None:
    invalid_requirement = {**REQUIREMENTS["requirements"][0], "id": "item-1"}
    invalid = {**REQUIREMENTS, "requirements": [invalid_requirement]}

    with pytest.raises(ProtocolValidationError, match="REQ-"):
        validate_artifact("requirements", invalid)
```

- [ ] **Step 2: Run tests to verify they fail**

Run:

```bash
.venv/bin/python -m pytest tests/test_protocol.py -v
```

Expected: tests fail because request and requirements schemas are absent.

- [ ] **Step 3: Define the request schema**

Create `src/round_table/schemas/request.schema.json` using Draft 2020-12 with:

- `$id`: `https://round-table.dev/schemas/request/1.0`
- Required properties: `protocol_version`, `request_id`, `intent`,
  `instruction`, `sources`, and `requested_profiles`
- `request_id` pattern `^RUN-[A-Za-z0-9][A-Za-z0-9._-]*$`
- Intent enum `consolidate`, `plan_review`, and `audit`
- Non-empty natural-language `instruction`
- Unique source IDs matching `^SRC-[A-Za-z0-9][A-Za-z0-9._-]*$`
- Source kinds `instruction`, `clarification`, `plan`, `standard`, `evidence`,
  and `other`
- Every source requires `id`, `kind`, `label`, and non-empty `content`
- Optional source `location` string for file or conversational provenance
- `requested_profiles` as unique non-empty strings
- Conditional validation: `plan_review` requires at least one `plan` source;
  `audit` requires at least one `evidence` source; `consolidate` has no plan or
  evidence requirement
- `additionalProperties: false` for framework-owned objects

- [ ] **Step 4: Define the requirements ledger schema**

Create `src/round_table/schemas/requirements.schema.json` using Draft 2020-12
with:

- `$id`: `https://round-table.dev/schemas/requirements/1.0`
- Required `protocol_version`, `request_id`, and `requirements`
- Requirement IDs matching `^REQ-[0-9]{3,}$`
- Types `behavior`, `constraint`, `acceptance_criterion`, `quality`, and `other`
- Non-empty normalized `statement`
- At least one provenance item containing a `source_id` and non-empty `quote`
- Optional provenance `location`
- `ambiguity` as null or a non-empty string
- `conflicts_with` as unique `REQ-*` IDs
- An empty requirements array is valid because an extractor may truthfully find
  no explicit requirements; downstream behavior will handle that result later

JSON Schema alone will not enforce uniqueness by nested `id` or validate that
source and conflict references exist. Record those semantic checks in
`docs/protocol.md` for the pipeline milestone instead of pretending the schema
can express them portably.

- [ ] **Step 5: Run protocol tests and lint**

Run:

```bash
.venv/bin/python -m pytest tests/test_protocol.py -v
.venv/bin/python -m ruff check src tests
```

Expected: all three protocol tests pass and Ruff reports no errors.

- [ ] **Step 6: Commit request and requirement contracts**

Run:

```bash
git add src/round_table/schemas/request.schema.json src/round_table/schemas/requirements.schema.json tests/test_protocol.py
git commit -m "feat: add request and requirements contracts"
```

---

### Task 4: Findings, Failures, And Result Contracts

**Files:**
- Create: `src/round_table/schemas/findings.schema.json`
- Create: `src/round_table/schemas/result.schema.json`
- Modify: `tests/test_protocol.py`

**Interfaces:**
- Consumes: request ID `RUN-*`, requirement IDs `REQ-*`, source IDs `SRC-*`
- Produces: finding IDs `FND-*`; typed reviewer failures; deterministic status values `approved`, `changes_requested`, `insufficient_context`, `failed`; result completeness flag

- [ ] **Step 1: Add failing findings and result tests**

Append to `tests/test_protocol.py`:

```python
FINDINGS = {
    "protocol_version": "1.0",
    "request_id": "RUN-001",
    "profile": "consistency-auditor",
    "findings": [
        {
            "id": "FND-001",
            "type": "observed",
            "severity": "high",
            "confidence": "high",
            "claim": "The plan omits rollback steps.",
            "evidence": [
                {
                    "source_id": "SRC-002",
                    "quote": "Deploy the change after tests pass.",
                }
            ],
            "source_profile": "consistency-auditor",
            "requirement_ids": ["REQ-001"],
            "recommendation": "Add explicit rollback and recovery steps.",
        }
    ],
}

RESULT = {
    "protocol_version": "1.0",
    "request_id": "RUN-001",
    "status": "changes_requested",
    "complete": False,
    "findings": FINDINGS["findings"],
    "role_failures": [
        {
            "profile": "edge-case-devil",
            "kind": "timeout",
            "message": "The reviewer exceeded 120 seconds.",
            "required": False,
        }
    ],
    "omitted_sources": [],
}


def test_validates_findings_and_partial_result() -> None:
    validate_artifact("findings", FINDINGS)
    validate_artifact("result", RESULT)


def test_speculative_finding_may_have_no_requirement_id() -> None:
    speculative = {
        **FINDINGS["findings"][0],
        "type": "speculative",
        "requirement_ids": [],
    }
    validate_artifact("findings", {**FINDINGS, "findings": [speculative]})


def test_observed_finding_requires_evidence() -> None:
    invalid_finding = {**FINDINGS["findings"][0], "evidence": []}

    with pytest.raises(ProtocolValidationError, match="non-empty"):
        validate_artifact("findings", {**FINDINGS, "findings": [invalid_finding]})


def test_complete_result_cannot_contain_role_failures() -> None:
    invalid = {**RESULT, "complete": True}

    with pytest.raises(ProtocolValidationError, match="role_failures"):
        validate_artifact("result", invalid)
```

- [ ] **Step 2: Run the new tests to verify they fail**

Run:

```bash
.venv/bin/python -m pytest tests/test_protocol.py -v
```

Expected: the existing request tests pass; new tests fail because findings and
result schemas are absent.

- [ ] **Step 3: Define the findings schema**

Create `src/round_table/schemas/findings.schema.json` using Draft 2020-12 with:

- `$id`: `https://round-table.dev/schemas/findings/1.0`
- Required envelope properties `protocol_version`, `request_id`, `profile`, and
  `findings`
- Finding IDs matching `^FND-[0-9]{3,}$`
- Type enum `observed`, `missing_evidence`, and `speculative`
- Severity enum `low`, `medium`, `high`, and `blocker`
- Confidence enum `low`, `medium`, and `high`
- Required non-empty `claim` and `source_profile`
- `evidence` items containing `source_id`, non-empty `quote`, and optional
  `location`
- Unique `requirement_ids` matching `REQ-*`; an empty array is valid for risks
  not derived from an explicit requirement
- `recommendation` as null or non-empty string
- Conditional validation: `observed` requires at least one evidence item;
  `speculative` may have none but must still state a concrete claim

- [ ] **Step 4: Define the final result schema**

Create `src/round_table/schemas/result.schema.json` using Draft 2020-12 with:

- `$id`: `https://round-table.dev/schemas/result/1.0`
- Required `protocol_version`, `request_id`, `status`, `complete`, `findings`,
  `role_failures`, and `omitted_sources`
- Status enum `approved`, `changes_requested`, `insufficient_context`, and
  `failed`
- Inline or `$defs` finding objects matching the findings item contract exactly
- Role failure kinds `timeout`, `provider_error`, `invalid_output`, and
  `configuration_error`
- Every role failure requires `profile`, `kind`, `message`, and `required`
- Omitted-source entries require `source_id` and `reason`
- Conditional validation: when `complete` is true, `role_failures` and
  `omitted_sources` must both have `maxItems: 0`
- Conditional validation: `insufficient_context` requires at least one finding
  of type `missing_evidence`

Do not place Markdown or emoji in this contract. Rendering belongs to a later
milestone.

- [ ] **Step 5: Run all protocol tests and lint**

Run:

```bash
.venv/bin/python -m pytest tests/test_protocol.py -v
.venv/bin/python -m ruff check src tests
```

Expected: all request, requirements, findings, and result tests pass; Ruff
reports no errors.

- [ ] **Step 6: Commit findings and result contracts**

Run:

```bash
git add src/round_table/schemas/findings.schema.json src/round_table/schemas/result.schema.json tests/test_protocol.py
git commit -m "feat: define findings and result contracts"
```

---

### Task 5: Protocol Documentation And Cross-Domain Fixtures

**Files:**
- Create: `docs/protocol.md`
- Create: `examples/consolidate/request.json`
- Create: `examples/plan-review/request.json`
- Create: `examples/audit/request.json`
- Create: `examples/shared/requirements.json`
- Create: `examples/shared/findings.json`
- Create: `examples/shared/result.json`
- Create: `tests/test_examples.py`
- Modify: `README.md`

**Interfaces:**
- Consumes: all five version `1.0` schemas and `validate_artifact`
- Produces: inspectable valid fixtures for all review intents; documented host/core boundary; semantic reference invariants for later orchestration

- [ ] **Step 1: Write a failing fixture-validation test**

Create `tests/test_examples.py`:

```python
import json
from pathlib import Path

import pytest

from round_table.validation import validate_artifact


EXAMPLES = [
    ("request", "examples/consolidate/request.json"),
    ("request", "examples/plan-review/request.json"),
    ("request", "examples/audit/request.json"),
    ("requirements", "examples/shared/requirements.json"),
    ("findings", "examples/shared/findings.json"),
    ("result", "examples/shared/result.json"),
]


@pytest.mark.parametrize(("schema_name", "path"), EXAMPLES)
def test_example_matches_protocol(schema_name: str, path: str) -> None:
    value = json.loads(Path(path).read_text(encoding="utf-8"))
    validate_artifact(schema_name, value)
```

- [ ] **Step 2: Run the fixture test to verify it fails**

Run:

```bash
.venv/bin/python -m pytest tests/test_examples.py -v
```

Expected: six failures because the fixture files do not exist.

- [ ] **Step 3: Add three request fixtures**

Create valid request fixtures with these distinct domains:

- `examples/consolidate/request.json`: a wedding plan brief containing an
  instruction source and clarifications, with no plan or evidence source.
- `examples/plan-review/request.json`: a software implementation brief plus a
  plan source whose rollback coverage can be reviewed.
- `examples/audit/request.json`: a repository-packaging instruction plus
  standards and evidence sources representing files already produced.

Every fixture must include concrete prose, stable `RUN-*` and `SRC-*` IDs, and
only source kinds allowed by the schema. Do not use placeholder text such as
"example requirement" or ellipses.

- [ ] **Step 4: Add linked requirements, findings, and result fixtures**

Use one shared request ID across `examples/shared/requirements.json`,
`examples/shared/findings.json`, and `examples/shared/result.json`. Include:

- At least two canonical requirements with exact source quotes.
- One observed high-severity finding citing a requirement and source evidence.
- One speculative medium-severity edge-case finding with no requirement ID.
- A `changes_requested` result containing both findings.
- One optional timeout role failure, making `complete` false.
- No omitted sources.

The result status represents already-computed policy output; this milestone does
not implement policy calculation.

- [ ] **Step 5: Document protocol ownership and semantic invariants**

Create `docs/protocol.md` with:

- Protocol versioning rule: additive optional fields require a minor version;
  removed, renamed, or newly required fields require a major version.
- Host responsibilities: resolve natural-language references, obtain permission
  to read sources, preserve source content and provenance, and report omissions.
- Core responsibilities: validate artifacts, enforce phase preconditions, check
  semantic references, compute status, and surface failures.
- Profile responsibilities: return schema-valid artifacts, cite inspected
  evidence, distinguish observed/missing/speculative findings, and avoid
  provider-specific fields.
- Semantic invariants not fully expressible in JSON Schema: IDs are unique within
  an artifact; all requirement, source, and finding references resolve; request
  IDs agree across one run; source profile agrees with the producing envelope;
  required profile failure affects strict-mode status.
- Intent requirements for consolidate, plan review, and audit.
- A statement that JSON is internal interchange and Markdown rendering is a
  later layer.
- Links to all fixtures.

Update `README.md` with a "Protocol Examples" section linking to
`docs/protocol.md`, the three request fixtures, and `round-table.example.yaml`.
Keep the status section explicit that orchestration is not implemented.

- [ ] **Step 6: Run fixture tests, complete suite, lint, and package build**

Run:

```bash
.venv/bin/python -m pytest -v
.venv/bin/python -m ruff check .
.venv/bin/python -m build
python -m zipfile -l dist/round_table_review-0.1.0-py3-none-any.whl
```

Expected: all tests pass; Ruff reports no errors; source and wheel distributions
build; the wheel listing includes `round_table/schemas/*.schema.json`.

- [ ] **Step 7: Verify the installed wheel can load every schema**

Run in a clean temporary virtual environment:

```bash
python -m venv /tmp/round-table-wheel-test
/tmp/round-table-wheel-test/bin/pip install dist/round_table_review-0.1.0-py3-none-any.whl
/tmp/round-table-wheel-test/bin/python -c "from round_table.validation import load_schema; [load_schema(name) for name in ('config', 'request', 'requirements', 'findings', 'result')]"
```

Expected: command exits with status 0 and no traceback.

- [ ] **Step 8: Commit the documented protocol milestone**

Run:

```bash
git add README.md docs/protocol.md examples tests/test_examples.py
git commit -m "docs: publish protocol examples and boundaries"
git status --short
```

Expected: tracked worktree is clean. The four original prompt drafts may still
exist as tracked files; that is intentional until the next migration plan.

---

## Milestone Verification

Before declaring this plan complete, run:

```bash
.venv/bin/python -m pytest -v
.venv/bin/python -m ruff check .
.venv/bin/python -m build
git log --oneline --decorate -5
git status --short
```

Verify all of the following manually:

- The README does not claim that orchestration, model calls, or slash commands
  already work.
- All schema `$id` values and artifact `protocol_version` values use `1.0`.
- No canonical contract includes provider response fields, Markdown layout, or
  emoji semantics.
- Configuration can replace all models and profile prompt paths.
- Plan Review rejects requests without a plan source.
- Audit rejects requests without an evidence source.
- Consolidate accepts instructions without plan or evidence sources.
- Observed findings require evidence.
- Speculative findings may exist without requirement IDs.
- Complete results cannot include failures or omitted sources.
- Schemas are present in the built wheel and load after installation.
- The four root prompt drafts still exist and have not been rewritten or
  deleted.

## Follow-Up Plans

After this milestone is reviewed, write separate implementation plans for:

1. Portable starter profiles, profile manifests, and removal of root drafts.
2. Semantic cross-reference validation, fixed-phase pipeline, deterministic
   policy, and Markdown rendering.
3. OpenAI-compatible model adapter, retries, timeout handling, and partial or
   strict failure behavior.
4. `/round-table` and individual-role host skills.
5. Terminal CLI and additional host/provider compatibility work.

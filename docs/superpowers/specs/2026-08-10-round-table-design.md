# Round Table Design

## Status

Approved starting-point design, 2026-08-10.

This document replaces the temporary Claude, Gemini, and Grok reviews that
informed the design. It defines the intended product and the constraints for
future implementation. It does not claim that the target package described
below has already been implemented.

## Goal

Round Table will be an MIT-licensed, protocol-first review framework and
eventual Python package. A user gives a host agent an ordinary natural-language
instruction and points it at relevant conversation context, files, directories,
plans, standards, or outputs. The host resolves those references, and Round
Table runs a configurable set of specialist reviews before returning a
prioritized Markdown report.

The framework must be useful for software and non-software reviews. For
example, it should be able to compare an implementation against a plan, audit a
repository for packaging readiness, or stress-test a wedding plan against its
requirements and supporting documents.

Agent agnosticism means that Round Table exposes stable data, profile, and
adapter contracts. It does not promise that one unmodified prompt file will run
inside every agent product or that every provider uses the same invocation
syntax.

## Product Principles

1. Users provide natural-language instructions, not hand-authored protocol
   payloads.
2. Hosts resolve conversational references and workspace paths; the core does
   not guess what "my previous prompt" or "the current output" means.
3. JSON is the validated internal protocol. Markdown is the default
   human-facing output.
4. Review phases are fixed and understandable; reviewer profiles and models are
   replaceable.
5. Findings are evidence-bounded. Observed defects, missing evidence, and
   speculative risks are different finding types.
6. Program logic determines status from validated findings and configured
   policy. A language model does not decide the final status.
7. Partial failures are visible. A synthesizer may explain results but may not
   hide failed roles, change severity, or invent evidence.
8. One useful run is the primary workflow. Reviewing a revised plan is a new,
   stateless invocation rather than a framework-managed feedback loop.

## Current Starting Point

The repository currently contains four role prompt drafts:

- Detail Hawk checks fidelity to user requirements and clarifications.
- Consistency Auditor checks coverage, drift, and project conventions.
- Edge-Case Devil searches for failure modes and regression risks.
- Synthesizer combines findings into a prioritized report.

These drafts prove the value of specialist review, but they are not yet a
portable package. Their current limitations are architectural, not merely
presentational:

- OpenCode-specific frontmatter controls model selection and permissions.
- Provider and model identifiers are embedded in role definitions.
- Private AGY terminology, paths, and routing syntax leak into prompts.
- Every critic independently extracts requirements and creates incompatible
  identifiers.
- The synthesizer must guess which independently generated findings overlap.
- Numeric scores have no shared calibration rubric.
- Missing inputs, malformed model output, timeouts, and partial results have no
  defined behavior.
- Markdown headings are described as machine-parseable without a schema or
  validator.
- Mode-specific prompts sometimes require artifacts that cannot exist in that
  mode.
- There is no public entry point, package metadata, adapter contract, fixture
  set, or end-to-end example.

## Review Conclusions

Three external reviews agreed that the current prompts are coupled to one
runtime and private workflow. Their useful conclusions are preserved here so
the temporary review files can be removed.

### Accepted Findings

- Remove AGY terminology, private paths, hardcoded agent handles, runtime
  frontmatter, and model assignments from canonical prompts.
- Add public documentation, licensing, input and output contracts, examples,
  tests, failure handling, and a reference orchestrator.
- Require modes to declare their needed evidence and return an insufficient
  context result when it is absent.
- Establish one canonical requirements ledger so all findings share stable
  requirement identities.
- Replace uncalibrated scores with typed severity, confidence, evidence, and
  deterministic policy.
- Validate internal model responses instead of relying on exact Markdown
  formatting.
- Account for long inputs, truncation, malformed responses, timeouts, and
  partial reviewer failure before claiming production readiness.

### Rejected Or Qualified Advice

- Replacing hardcoded values with prompt placeholders is not enough. A portable
  system requires explicit contracts and validation, not only templated prose.
- Named specialist roles do not violate agent agnosticism. The roles may ship as
  optional starter profiles as long as the engine does not require their names,
  model choices, or prose.
- Strict output contracts are useful when enforced through schemas and repair
  or failure behavior. Unvalidated exact Markdown is the brittle part.
- An arbitrary agent dependency graph is out of scope. Round Table has a fixed
  review pipeline with configurable profiles, not a general orchestration DAG.
- Automatic workspace discovery by the core is unsafe and cannot reliably
  resolve conversational references. Context resolution belongs to the host.

## What To Keep

- Specialist separation between extraction, consistency review, edge-case
  review, and synthesis.
- Consolidate, Plan Review, and Audit as supported review intents.
- Full-pipeline invocation and focused individual-role invocation.
- Requirement-to-evidence mapping and prioritized findings.
- Read-only reviewer behavior.
- Adversarial review mandates, rewritten in evidence-first language without
  theatrical certainty or insults.
- Red, yellow, and green presentation where helpful, while storing severity as
  plain protocol values.

## What To Discard Or Replace

- Remove `AGY`, `@synthesizer`, `cli-shared-context/requests/`, and assumptions
  about private handoff workflows.
- Remove OpenCode-specific frontmatter from canonical prompts.
- Move provider IDs, models, temperatures, timeouts, and output paths into
  validated configuration.
- Stop every reviewer from independently extracting requirements.
- Remove uncalibrated `X/10` scores.
- Replace model-selected verdicts with deterministic policy.
- Replace universal risk checklists with relevant, profile-directed review.
- Replace instructions that demand unavailable artifacts with explicit
  mode-specific requirements.
- Replace emoji machine semantics with enumerated values.
- Replace Markdown-only interchange with a validated JSON protocol.
- Remove the temporary external review files after this document preserves
  their conclusions.
- Remove the four root prompt drafts after their useful content has been
  migrated into portable starter profiles. They remain temporarily as source
  material.

## Architecture

Round Table uses fixed phases with flexible profiles.

### 1. Ingest

The host resolves the user's instruction and references into a request manifest.
The manifest records the review intent, source content or accessible content
references, provenance, requested profiles, and configuration. Missing optional
artifacts are represented explicitly rather than inferred.

Users do not construct this manifest manually. An agent integration may build it
from conversation history and selected workspace files. A future terminal CLI
may build it from flags, paths, and standard input.

### 2. Extract

Detail Hawk is the starter canonical extraction profile. It reads the complete
source bundle and produces a requirements ledger. Each atomic ledger item
contains:

- A stable ID such as `REQ-001`.
- A normalized requirement or constraint.
- An exact source quote where available.
- Source provenance and location.
- A requirement type.
- Ambiguity or conflict markers.

The extractor must preserve user details rather than silently generalize them.
It may identify contradictions and missing decisions, but it may not invent a
requirement.

Extraction is a required phase contract. Detail Hawk is a replaceable starter
profile implementing that contract, not a name hardcoded into the engine.

### 3. Review

Zero or more configured reviewer profiles inspect the instruction, relevant
evidence, and canonical ledger. The initial starter profiles include Consistency
Auditor and Edge-Case Devil. Future profiles may be added without changing the
pipeline.

Findings cite canonical requirement IDs when applicable. A finding contains:

- A stable finding ID.
- A finding type: `observed`, `missing_evidence`, or `speculative`.
- Severity and confidence enums.
- A concise claim.
- Evidence and provenance.
- The source profile.
- Related requirement IDs when applicable.
- A recommended correction when one is supported.

Profiles may report concerns not explicitly stated in the user prompt, which is
essential to edge-case review. Such concerns must be labeled speculative and
grounded in inspected artifacts, or explicitly identified as hypotheses needing
confirmation.

### 4. Validate And Decide

The Python core validates extraction and reviewer responses against versioned
JSON Schemas. It records invalid output and role failures without asking the
synthesizer to infer whether a response was valid.

The core computes final status using configured severity thresholds and role
requirements. Given the same validated findings and policy, status must be
reproducible. Presentation choices cannot alter it.

### 5. Synthesize And Render

A configurable synthesizer deduplicates and explains validated findings. It
produces a concise report ordered by priority and suitable for either a human or
the calling agent. It cannot:

- Change the deterministic status.
- Change validated severity silently.
- Omit role failures.
- Manufacture evidence or findings.

The default persisted result is Markdown. Normalized JSON may be retained for
diagnostics, automation, and protocol testing.

## Review Intents

The initial product preserves three intents without duplicating separate mode
logic inside every prompt.

### Consolidate

Reviews instructions and source material before a plan or implementation
exists. It extracts requirements and identifies ambiguity, contradiction,
missing decisions, and prospective risks. It must not require a plan or diff.

### Plan Review

Reviews a proposed plan against the canonical requirements and supplied project
standards. A plan is required. Implementation evidence is optional and not
assumed.

### Audit

Reviews implementation or other completed output against requirements, the plan
when available, and relevant standards. Implementation evidence is required.

The same architecture can review non-code artifacts because the request and
evidence contracts do not assume a Git diff.

## Configuration

Users edit `round-table.yaml`. A versioned JSON Schema validates and documents
it, and the core normalizes it to internal JSON.

Configuration owns:

- Adapter selection and adapter settings.
- Model assignment per profile.
- Enabled profiles and required versus optional roles.
- Temperature or other provider-supported generation settings.
- Timeouts, retries, and concurrency.
- Strict versus partial-result behavior.
- Severity thresholds and status policy.
- Output and optional diagnostic artifact paths.

The first reference adapter will use an OpenAI-compatible HTTP contract because
many hosted and local providers expose it. The adapter boundary must not leak
OpenAI-specific response structures into profile or pipeline contracts.

Candidate starter models, including GLM and MiniMax families, will be evaluated
before release. Model selection is configuration, not part of a profile's
identity.

## Invocation

The first target invocation surfaces are:

- `/round-table` or an equivalent host command for the complete pipeline.
- Individual installable skills or role commands for focused extraction,
  consistency review, or edge-case review.

The repository must document the semantic invocation contract instead of
claiming that all hosts use slash commands identically. Host-specific adapters
or installation instructions translate that contract into each environment.

A direct terminal command, for example `round-table review --path .`, is a later
milestone. It will enable CI, scripts, and use without an agent host, but it does
not block the first skill-based release.

## Failure Semantics

- Missing evidence required by the selected intent returns
  `INSUFFICIENT_CONTEXT`; reviewers must not invent absent artifacts.
- Canonical extraction failure prevents dependent review phases from running.
- In normal mode, an optional reviewer timeout, provider error, or invalid
  response produces an explicitly incomplete report that identifies the failed
  role.
- In strict mode, failure of a configured required role fails the run.
- The synthesizer cannot conceal partial results or validation failures.
- Long-input behavior must be explicit. Truncation must never be silent;
  chunking, limits, and omitted sources must be reported.

## Target Repository Shape

The following is a target shape, not a requirement to create every file in one
implementation pass:

```text
round-table/
|-- README.md
|-- LICENSE
|-- pyproject.toml
|-- round-table.yaml
|-- schemas/
|   |-- config.schema.json
|   |-- request.schema.json
|   |-- requirements.schema.json
|   |-- findings.schema.json
|   `-- result.schema.json
|-- prompts/
|   |-- extractor.md
|   |-- reviewers/
|   |   |-- consistency-auditor.md
|   |   `-- edge-case-devil.md
|   `-- synthesizer.md
|-- profiles/
|   `-- starter-profiles.yaml
|-- src/round_table/
|   |-- contracts/
|   |-- pipeline/
|   |-- adapters/
|   |-- policy/
|   `-- rendering/
|-- examples/
|   |-- consolidate/
|   |-- plan-review/
|   `-- audit/
|-- tests/
`-- docs/
    |-- protocol.md
    |-- adapters.md
    `-- roadmap.md
```

A root `AGENTS.md` may be gitignored and used for temporary local build
instructions. It must not be the only source of product requirements or public
contributor guidance.

## Delivery Sequence

1. Establish the public repository with a README, MIT license, Git history,
   package metadata, and explicit compatibility language.
2. Define and test versioned configuration, request, requirements, findings,
   failure, and result schemas before implementing orchestration.
3. Migrate current prompt content into portable starter profiles and delete the
   obsolete root prompt files.
4. Implement the minimal Python pipeline, deterministic policy, Markdown
   renderer, and OpenAI-compatible reference adapter.
5. Add full-pipeline and individual-role host integration instructions.
6. Add fixtures for all review intents, including software and non-software
   examples.
7. Add a terminal CLI after the host-invoked workflow is proven.
8. Evaluate and document starter model choices before the first public release.

## Acceptance Criteria

The first public release is ready when:

- A new user can understand the product and run or adapt one complete example
  from the README.
- No canonical prompt requires a specific provider, model, agent handle, private
  CLI, output path, or frontmatter dialect.
- A host can pass a natural-language instruction and resolved references without
  requiring the user to write JSON.
- The extraction phase emits a canonical ledger with stable requirement IDs.
- Every applicable reviewer finding cites those IDs.
- Invalid role output is detected and reported.
- Missing context, partial failure, and strict failure have tested behavior.
- Deterministic status is reproducible from the same findings and policy.
- The default Markdown report is useful to both humans and calling agents.
- Starter profiles and model assignments can be replaced without engine or
  schema changes.
- At least one code-oriented and one domain-neutral fixture pass end to end.
- The repository is MIT licensed.
- Documentation claims contract-level agnosticism rather than universal drop-in
  compatibility.

## Non-Goals For The First Release

- A general-purpose multi-agent orchestration DAG.
- Built-in iterative remediation or autonomous implementation.
- Universal compatibility with every slash-command or agent-file dialect.
- Automatic interpretation of all workspace and conversation context by the
  core package.
- A web interface.
- Model benchmarking beyond selecting credible starter defaults.

## Final Outcome

A user can install or adapt Round Table, invoke the complete review or one
specialist with an ordinary instruction and relevant references, replace every
configured model, and receive a reproducible prioritized report. The framework
remains useful for code, plans, documents, and other artifact comparisons
without depending on OpenCode, AGY, a specific provider, or a fixed reviewer
lineup.

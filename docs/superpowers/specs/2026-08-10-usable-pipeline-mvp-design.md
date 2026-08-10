# Usable Pipeline MVP Design

## Status

Approved in conversation on 2026-08-10. This design narrows the next Round
Table release to the smallest neutral, end-to-end workflow that a user can
clone, configure, run, and inspect before host-specific or multi-provider work.

## Goal

Deliver a usable Round Table pipeline that migrates the four root prompt drafts
into provider-neutral starter profiles, invokes those profiles through one
OpenAI-compatible adapter per run, validates every model artifact, computes a
deterministic result, and renders a Markdown report. A clean clone must be
testable from an ordinary Python environment regardless of whether the user
works through OpenCode, Claude Code, or a terminal.

The four root prompt drafts may be deleted only after their portable
replacements and migration tests pass.

## Release Boundary

The MVP includes:

- Portable Detail Hawk, Consistency Auditor, Edge-Case Devil, and Synthesizer
  prompts without runtime frontmatter, provider IDs, model IDs, agent handles,
  private paths, numeric scores, or host-specific instructions.
- A packaged starter profile manifest that maps fixed pipeline phases to prompt
  resources while keeping model assignment in user configuration.
- One adapter for an entire run.
- An OpenAI-compatible HTTP adapter configured with a base URL, model IDs, and
  an API key read from an environment variable.
- A fixed extract, review, validate, decide, synthesize, and render pipeline.
- Deterministic policy based on validated findings and required-role failures.
- A Markdown report plus optional retained JSON diagnostics.
- A minimal neutral command that accepts a configuration file and a validated
  request manifest so the pipeline can be exercised outside an agent host.
- A fake adapter and deterministic fixtures for automated tests; tests do not
  call live providers.
- One code-oriented and one domain-neutral end-to-end example.

The MVP excludes:

- Multiple adapters or providers in one run.
- Provider fallback or automatic model routing.
- OpenCode subagent delegation and free-model integration.
- Claude Code, OpenCode, or other host installation assets.
- A catalog of BYOK provider recipes beyond the single generic
  OpenAI-compatible example needed to run the MVP.
- Provider-specific adapters that do not implement the reference contract.
- Automatic conversation or workspace context discovery.
- Iterative remediation, arbitrary agent graphs, and a general-purpose CLI.

These exclusions are later add-ons. They must not complicate the first working
pipeline.

## Portable Profiles

The role prompts are protocol participants, not runtime configuration. Each
prompt describes its inputs, responsibilities, prohibited behavior, and exact
JSON output contract. Prompts refer to protocol field names and schema
semantics, not to a provider's response format.

### Detail Hawk

Detail Hawk is the required extractor. It converts resolved source material
into the canonical requirements ledger, assigns stable `REQ-*` IDs in source
order, preserves exact quotations and provenance where available, and marks
ambiguity or conflict without inventing requirements.

It does not score fidelity, review an implementation, or emit findings. This
replaces the original prompt's overlapping extraction and audit behavior.

### Consistency Auditor

Consistency Auditor compares the canonical ledger with the artifacts relevant
to the selected intent. It identifies omissions, contradictions, drift,
partial coverage, and violations of supplied standards. Findings cite canonical
requirement IDs when applicable and distinguish observed defects from missing
evidence.

It does not independently re-extract or renumber requirements. Missing optional
standards are reported only when their absence prevents a supported conclusion;
their absence is not automatically a defect.

### Edge-Case Devil

Edge-Case Devil stress-tests only risks relevant to the supplied artifacts. It
examines assumptions, failure paths, boundary conditions, regressions, scale,
state, permissions, and accessibility when those categories apply. It does not
force universal software checklists onto domain-neutral reviews.

Risks not directly demonstrated by evidence are labeled `speculative` and state
what would confirm or refute them. The profile cannot present a hypothesis as
an observed defect.

### Synthesizer

Synthesizer receives the deterministic status, validated findings, omitted
sources, and role failures. It may deduplicate and explain findings for a human,
but it cannot create findings, change severity, change status, hide failures,
or omit incomplete-run information.

The program remains capable of rendering a complete report without a successful
synthesizer. Synthesis improves wording and grouping; it is not the authority
for protocol correctness or final status.

## Profile Manifest And Configuration

The packaged manifest identifies each starter profile by a stable name, phase,
prompt resource, and expected output schema. It contains no provider or model
assignment. User configuration continues to assign one model and generation
settings to each enabled profile.

The existing one-adapter configuration shape remains authoritative:

```yaml
adapter:
  type: openai-compatible
  settings:
    base_url: https://example.invalid/v1
    api_key_env: ROUND_TABLE_API_KEY
```

All profiles in that run use this adapter. Model IDs are interpreted by that
adapter's provider and are never embedded in canonical prompts or the manifest.
Secrets are read at execution time from the named environment variable and are
never accepted in request or result artifacts.

Recommended model families are documentation guidance, not normative defaults:

| Role | Recommended family | Alternative | Rationale |
| --- | --- | --- | --- |
| Detail Hawk | DeepSeek V4 Flash | DeepSeek V4 Pro | Efficient, precise extraction over substantial source material |
| Consistency Auditor | GLM 5.2 | MiniMax M3 | Broad-context comparison and structured cross-document reasoning |
| Edge-Case Devil | MiniMax M3 | GLM 5.2 | Adversarial reasoning from a model family distinct from the extractor |
| Synthesizer | MiMo v2.5 | DeepSeek V4 Flash | Economical structured writing over bounded validated inputs |

Because one provider may not offer every recommended family, examples must use
a coherent lineup actually available from their configured endpoint. Round
Table does not silently substitute unavailable models.

## Adapter Contract

The pipeline depends on a narrow internal adapter interface that receives a
profile invocation and returns model text. A profile invocation contains the
profile identity, model ID, rendered prompt messages, generation settings, and
timeout. Provider response objects do not cross this boundary.

The OpenAI-compatible implementation sends chat-completion requests to the
configured base URL, authenticates with the environment-provided key, and
extracts one textual assistant response. It distinguishes timeout, HTTP or
provider failure, malformed provider response, and empty model output so the
pipeline can apply existing failure semantics.

The implementation uses a bounded retry count from configuration. It does not
retry validation failures because repeating the same malformed semantic output
is not a transport recovery strategy in this MVP.

## Pipeline And Data Flow

1. Load and validate configuration and the host-resolved request manifest.
2. Load the configured extractor prompt and invoke it with all relevant source
   material.
3. Parse the extractor's JSON text and validate it as a requirements envelope.
   Extraction failure stops dependent phases.
4. Invoke enabled reviewers with the instruction, source material, canonical
   ledger, and intent. Reviewers may run concurrently up to the configured
   concurrency limit.
5. Parse and validate each findings envelope. Record invalid output, timeout,
   provider failure, or skipped dependency as a role failure.
6. Compute status deterministically from validated findings, configured
   severity threshold, intent preconditions, strictness, and required-role
   failures.
7. Invoke the optional synthesizer with only validated findings and the
   program-computed result context.
8. Render Markdown from validated data. If synthesis fails in normal mode, use
   deterministic finding text and expose the synthesizer failure.
9. Write the Markdown report and, when configured, the normalized JSON result.

The pipeline is stateless between runs. It never resolves conversational
references or discovers workspace files; the calling host or user supplies a
complete request manifest.

## Status And Failure Behavior

Intent preconditions remain those defined by protocol version `1.0`:

- `plan_review` requires a `plan` source.
- `audit` requires an `evidence` source.
- `consolidate` requires neither.

Missing required intent evidence produces `insufficient_context` without model
invocation. Canonical extraction failure prevents review and synthesis.

In normal mode, optional reviewer or synthesizer failure produces a visible
partial result. Valid findings from successful roles still participate in
policy. In strict mode, failure of any configured required role fails the run.
The exact mapping to existing result status values must remain deterministic and
covered by table-driven tests.

No source truncation is silent. If the adapter or configured model cannot accept
the assembled prompt, the MVP records a role failure and omitted source details;
automatic chunking is deferred.

## Minimal Command

The package exposes one command for neutral end-to-end testing:

```text
round-table review --config round-table.yaml --request request.json
```

It validates both files before invocation, writes the configured output files,
prints the Markdown report path, and exits nonzero for invalid input, missing
credentials, extraction failure, strict required-role failure, or output write
failure. A normal-mode partial result is written successfully and exits zero
because the report explicitly communicates incompleteness.

This command is intentionally not a context-building interface. Paths, stdin,
Git diffs, conversation history, interactive setup, and provider selection
wizards remain later CLI work.

## Packaging And Removal

Prompts and the starter manifest are package resources and must be present in
both the source distribution and wheel. Resource loading must work after a clean
wheel installation without relying on the repository layout.

The root files `detail-hawk.md`, `consistency-auditor.md`,
`devil-advocate.md`, and `synthesizer.md` are deleted in the same change that
adds and tests their portable replacements. The migration retains useful role
intent while deliberately removing private AGY language, OpenCode frontmatter,
hardcoded models, rigid Markdown interchange, theatrical claims, universal
checklists, and numeric scores.

## Testing Strategy

Tests use a scripted fake adapter keyed by profile identity. This proves prompt
selection, phase ordering, validation, policy, failure handling, synthesis
fallback, and rendering without network access or nondeterministic model output.

Required coverage includes:

- Packaged profile manifest and prompts load from a built wheel.
- Canonical prompts contain no forbidden host, provider, model, path, score, or
  frontmatter coupling inherited from the drafts.
- A consolidate fixture completes without plan or evidence sources.
- A plan-review fixture requires and consumes a plan source.
- An audit fixture requires and consumes an evidence source.
- Reviewer findings retain canonical requirement references.
- Invalid JSON and schema-invalid output become explicit role failures.
- Extraction failure stops dependent roles.
- Optional reviewer and synthesizer failures yield visible partial reports in
  normal mode.
- Required-role failure produces the specified strict-mode failure.
- Deterministic policy returns the same status for the same validated inputs.
- Missing credentials, provider errors, timeouts, malformed responses, and
  output write failures produce stable command failures.
- One code-oriented and one domain-neutral fixture pass end to end.

One opt-in live smoke test may be documented for maintainers, but it is not part
of the default test suite or release proof.

## Documentation

The README must state exactly what works in this release and provide the neutral
clone, install, configure, and review path. Adapter documentation explains the
generic OpenAI-compatible settings and environment-based credential handling.
Examples use placeholder endpoints and model IDs unless they are explicitly
verified against one provider at publication time.

Documentation may mention the replaceable model-family recommendations above.
It must not promise free quotas, permanent model availability, or universal
OpenAI compatibility.

OpenCode free-model delegation, OpenCode and Claude Code installation guides,
provider-specific BYOK recipes, and multi-provider configuration are recorded as
later roadmap work, not presented as current capabilities.

## Acceptance Criteria

The MVP is complete when:

- A clean clone can install the package and run the neutral command against a
  compatible endpoint using one environment-provided API key.
- The complete fixed pipeline produces a schema-valid result and useful
  Markdown report.
- A fake-adapter test proves the same workflow without network access.
- Profile prompts and the manifest load correctly from the built wheel.
- No portable prompt embeds a provider, model, host command, private path,
  runtime frontmatter dialect, numeric score, or model-selected verdict.
- All findings and requirements crossing phase boundaries validate against
  protocol `1.0` schemas.
- Status is computed by program logic and synthesis cannot alter it.
- Missing context, malformed output, timeout, provider failure, partial mode,
  strict mode, and output failure have deterministic tested behavior.
- The code and domain-neutral examples pass end to end with the fake adapter.
- The four obsolete root prompt drafts are absent.
- Tests, Ruff, source distribution build, wheel build, and clean-wheel resource
  loading pass.

The package remains version `0.1.0` during development. Release tagging waits
until these criteria pass and the workflow has been exercised from a neutral
clean clone.

## Deferred Work

After the MVP is proven, independent additions may provide:

1. OpenCode skills and instructions that delegate roles to OpenCode-managed
   free or configured models while translating outputs into the same protocol.
2. Claude Code and other host integration instructions.
3. Provider-specific BYOK examples and verified model lineups.
4. Per-profile adapters, multi-provider runs, fallback routing, and richer
   credential configuration.
5. Context-building CLI features, automatic chunking, and additional adapters.

These additions must preserve the portable profile and protocol contracts so
the working single-adapter pipeline remains the simple default.

# Reliable Review Workflow Design

## Goal

Make the existing single-adapter Round Table workflow reliable and diagnosable
when used with real OpenAI-compatible providers. A fresh user must be able to
configure one provider, run a complete review, understand progress and failures,
and inspect an artifact even when a required role fails.

The implementation remains provider-neutral. NVIDIA with
`stepfun-ai/step-3.7-flash` is the initial live acceptance fixture because it
exposed the current structured-output and diagnostic failures; it is not a
product-level dependency or privileged provider.

## Scope

This release covers:

- Exact output contracts in every profile invocation.
- One automatic repair attempt for malformed or schema-invalid model output.
- Provider-neutral progress and actionable failure messages.
- Explicit transport retry classification and bounded backoff.
- Failed-run Markdown and optional JSON artifacts.
- Local preflight validation before model calls.
- A literal fresh-clone walkthrough with one verified provider configuration.
- Repeated live acceptance runs through the complete pipeline.

This release does not add named providers, provider-specific adapters,
per-profile routing, fallback providers, model discovery, automatic context
discovery, or automatic chunking. One run continues to use exactly one
`ModelAdapter` and one endpoint.

## Considered Approaches

### Prompt-only correction

Improve the four profile prompts and continue rejecting any invalid response.
This is the smallest change, but prompt adherence varies by model and provider.
It would leave otherwise recoverable formatting failures fatal and would not
meet the reliability goal.

### Silent normalization

Map familiar incorrect fields and values into the canonical protocol before
validation. This could recover more responses without another model call, but
it requires Round Table to infer model intent. Renaming `canonical_id` to `id`,
mapping an unknown requirement type, or converting `null` to an array can hide
semantic errors and weaken the protocol boundary.

### Strict validation plus one repair attempt

Present the exact contract up front, strictly validate the response, and make
one constrained repair call if parsing or schema validation fails. Accept only
a repaired response that passes the same canonical validation. This adds one
possible model call but retains an auditable protocol boundary and handles
common structured-output failures without guessing.

This is the selected approach.

## Invocation Contract

Each invocation contains:

- The packaged role prompt.
- The role input payload.
- The complete JSON Schema named by the profile manifest.
- A compact valid output example for that schema.
- An instruction to return one JSON value only, with no Markdown or commentary.

The schema remains the source of truth for field names, required properties,
enums, array shapes, nullability, identifier formats, and additional-property
rules. Examples illustrate the schema but do not override it.

Round Table may remove one surrounding Markdown code fence before JSON parsing.
That operation changes presentation only. It will not rename fields, map enum
values, reshape objects, replace nulls, invent identifiers, or otherwise
normalize semantic content.

The invocation logic stays behind the existing `ModelAdapter` boundary. The
adapter transports messages and returns text; provider-neutral orchestration
owns contract construction, parsing, validation, and repair.

## Repair Flow

When the first response cannot be parsed as JSON or fails canonical schema
validation, Round Table makes at most one repair invocation. The repair input
contains:

- The original invalid response.
- Exact parse or validation errors.
- The complete expected JSON Schema.
- Instructions to preserve supported meaning, correct only representation and
  contract violations, add no new findings, and return corrected JSON only.

The repaired response follows the same fence removal, parsing, schema
validation, and existing semantic validation as an initial response. A valid
repair continues the phase. An invalid repair ends that role with an
`invalid_output` failure. There is no second repair attempt.

Transport retries and output repair are separate. A transport retry obtains the
response that an invocation failed to deliver; a repair call is a new,
constrained invocation after a delivered response fails validation.

## Progress And Diagnostics

The CLI reports phase-level progress to stderr while preserving the generated
report on disk. Pipeline and adapter progress use an optional injected event
callback so tests and non-CLI callers do not depend on terminal output. The CLI
renders those structured events as safe, single-line messages. Messages
identify the profile and configured model where that context is useful.
Expected events include:

- Configuration and request preflight.
- Requirements extraction.
- Invalid-output repair.
- Concurrent reviewer execution and completion.
- Synthesis.
- Report writing.
- Retry delay and next attempt.

Fatal errors include the failure category plus available safe context:

- Profile and phase.
- Configured model.
- HTTP status or timeout category.
- Provider response message when safe to display.
- Retry decision and delay.
- JSON parse error or schema validation paths.
- Whether the first response or repair response failed.

Authorization headers, API keys, and full request headers are never logged or
written to artifacts. Provider response text is treated as untrusted diagnostic
text. Rendering replaces terminal control characters and line breaks so that a
provider cannot inject additional terminal lines or escape sequences.

## Retry Policy

Transport behavior is explicit and provider-neutral:

- HTTP `400`, `401`, `403`, `404`, `410`, and `422` fail immediately.
- HTTP `429` is retried after a valid `Retry-After` value or bounded backoff.
- HTTP `500`, `502`, `503`, and `504` use bounded backoff.
- Connection failures and read timeouts use bounded backoff.
- Other HTTP statuses fail unless deliberately classified as transient.

The existing `execution.retries` setting owns the number of retries. Backoff is
exponential at one, two, and four seconds and capped at eight seconds for any
additional attempts. A valid `Retry-After` delay replaces exponential backoff
but is also capped at eight seconds. This release does not add retry timing
configuration or change config protocol version `1.0`. Diagnostics report each
retry without exposing credentials. The adapter receives injected sleep and
progress functions so tests do not sleep in real time.

## Failed-Run Artifacts

Once a valid request and output destination are known, a fatal pipeline failure
still writes a report. The report is explicitly incomplete and includes:

- Request identity and intent.
- `status: failed` and `complete: false`.
- Failed phase, profile, and model.
- Failure category and safe diagnostic detail.
- Any successfully completed role outputs that are valid protocol artifacts.

When JSON output is enabled, the machine-readable artifact carries equivalent
failure metadata under the result schema. Protocol version remains `1.0`; the
`role_failure` definition gains optional `phase`, `model`, `attempt`, and
`validation_errors` fields while retaining `profile`, `kind`, `message`, and
`required`. `validation_errors` contains stable JSON paths and messages, not the
entire provider response. Existing valid result artifacts remain valid. The
terminal prints artifact paths before exiting nonzero.

Failures before a valid request or output destination exists, such as malformed
CLI arguments or an unreadable configuration file, may terminate without an
artifact but must still produce an actionable CLI error.

## Preflight

Before the first model call, Round Table validates:

- Configuration and request artifacts against their schemas.
- Required intent evidence under existing pipeline rules.
- Absence of unchanged example placeholders.
- Presence of the environment variable named by `api_key_env`.
- A structurally valid HTTP or HTTPS base URL.
- Existing profile names and phase compatibility.
- Non-empty model identifiers.
- Generation settings that do not override `model` or `messages`.

Preflight is local and deterministic. A provider-specific model-list endpoint or
authentication probe is not required because OpenAI-compatible providers do not
offer a uniform discovery contract. The documented live review is the external
compatibility check.

## Onboarding

The README starts with a provider-neutral explanation of the single-adapter
contract, followed by a literal POSIX-shell fresh-clone path using `python3` and
a linked, complete configuration that has passed live acceptance. It explains:

1. Clone and enter the repository.
2. Confirm Python 3.11 or newer.
3. Create and activate a virtual environment.
4. Install Round Table.
5. Set the provider API-key environment variable.
6. Use a complete provider configuration with no placeholders.
7. Run the included audit request as one shell command.
8. Open the generated report.
9. Create a custom request from a documented template.

The tested configuration lives with provider examples rather than defining the
README's product narrative. The walkthrough states that it is one acceptance
fixture, not a required or preferred service. Generic adapter documentation
explains how to substitute any compatible endpoint, key variable, and available
model. It also states that all request source text is sent to the configured
provider, a review makes multiple model calls, live runs may take several
minutes, and fake-adapter tests do not prove provider compatibility.

Troubleshooting covers shell continuation prompts, missing `python`, missing
credentials, unchanged placeholders, permanent model errors, rate limits,
timeouts, invalid output after repair, and artifact locations.

## Testing

Automated tests cover:

- Exact schema and valid example inclusion for every profile invocation.
- A valid first response performing no repair.
- Fence removal without semantic normalization.
- Parse and schema failures triggering exactly one repair.
- A valid repair continuing the phase.
- An invalid repair becoming a visible role failure.
- Permanent HTTP errors receiving no retry.
- Rate-limit, server, network, and timeout failures using bounded retries.
- Failed required roles writing incomplete diagnostic artifacts.
- Optional-role success remaining visible after a later fatal failure.
- CLI diagnostics containing role, model, category, and safe details.
- API keys and authorization data remaining absent from output and artifacts.
- Placeholder configurations failing before adapter invocation.
- Complete approval being impossible when all reviewers fail.

Live acceptance starts from a fresh public clone and follows only documented
steps. The initial fixture is NVIDIA's OpenAI-compatible endpoint with
`stepfun-ai/step-3.7-flash`. Acceptance requires three consecutive complete
reviews, not only a successful chat response. A repair may occur and still count
as a complete review. Each run records command shape, model, duration, final
status, completeness, artifact validation, and whether any role used repair.
Credentials are never recorded.

A fixture failure caused by provider availability or quota is reported
separately from a Round Table protocol failure. It does not justify adding
provider-specific behavior to the core.

## Acceptance Criteria

- All automated tests, Ruff checks, and package builds pass.
- A fresh user can follow the README without correcting commands or replacing
  unexplained placeholders.
- Every model role receives its exact output contract.
- Invalid output is accepted only after one repair response passes canonical
  validation; no semantic normalization is introduced.
- Permanent provider failures stop promptly, while transient failures retry
  within configured bounds.
- Fatal pipeline failures expose actionable diagnostics and write incomplete
  artifacts whenever the output destination is available.
- Three consecutive full live reviews complete through extraction, review,
  synthesis, policy, and report writing with the current acceptance fixture.
- Core runtime behavior contains no NVIDIA-specific branches, identifiers, or
  dependencies.

## Future Provider Work

A later design may introduce named provider definitions, per-profile provider
references, multiple adapters in one run, provider-specific authentication and
capabilities, model discovery where available, per-provider concurrency and
rate limits, and an interactive setup workflow. Those are configuration and
runtime protocol changes and are deliberately excluded from this reliability
release.

# Multi-Provider Routing Prototype Design

## Goal

Remove the single-provider failure domain from Round Table. A run can use
different providers and models for each profile, and each profile can fall back
through an explicit ordered route policy.

## Approved Defaults

- Providers are reusable named definitions.
- Route policies are reusable named ordered route lists.
- Each profile references one policy.
- The first route is primary. Later routes are fallbacks.
- The first prototype supports only the existing `openai-compatible` adapter.
- Old single-adapter configuration is not supported by configuration protocol
  `1.1`.
- Result artifacts retain protocol version `1.0` through additive optional
  diagnostics.
- Configuration uses protocol version `1.1`.
- Fallback occurs after timeouts, network failures, HTTP `429`, HTTP `500`,
  HTTP `502`, HTTP `503`, HTTP `504`, HTTP `404`, and HTTP `410`.
- Fallback stops after HTTP `400`, HTTP `401`, HTTP `403`, HTTP `422`, local
  configuration errors, and invalid output after one repair attempt.
- Invalid model output does not trigger fallback in the first prototype.
- Repair stays on the route that returned the invalid output.
- Every failed route is recorded in sanitized result diagnostics.
- Every provider credential referenced by a route must exist at preflight.
- A global role concurrency limit and per-provider request concurrency limits
  apply together.
- Routing is deterministic. The runtime does not discover models or reorder
  routes from latency, cost, or health data.

## Configuration Contract

Configuration `1.1` replaces the top-level `adapter` with named `providers` and
adds named `policies`:

```yaml
protocol_version: "1.1"

providers:
  openai:
    type: openai-compatible
    settings:
      base_url: https://api.openai.com/v1
      api_key_env: OPENAI_API_KEY
      max_concurrency: 2

  nvidia:
    type: openai-compatible
    settings:
      base_url: https://integrate.api.nvidia.com/v1
      api_key_env: NVIDIA_API_KEY
      max_concurrency: 1

policies:
  reliability-first:
    routes:
      - provider: openai
        model: gpt-5.5
      - provider: nvidia
        model: z-ai/glm-5.2

profiles:
  extractor:
    prompt: detail-hawk
    policy: reliability-first
    required: true
  reviewers:
    - prompt: consistency-auditor
      policy: reliability-first
      required: true
    - prompt: edge-case-devil
      policy: reliability-first
      required: true
  synthesizer:
    prompt: synthesizer
    policy: reliability-first
    required: true
```

Provider and policy names use non-empty mapping keys. A route contains exactly
`provider` and `model`. A policy must contain at least one route and cannot
repeat the same provider/model pair. Each referenced provider and policy must
exist. Each provider must have a positive `max_concurrency`.

Profile `generation` remains profile-wide and applies to every route. It cannot
override `model` or `messages`.

## Runtime Architecture

`OpenAICompatibleAdapter` remains the transport implementation behind the
existing `ModelAdapter.complete(ProfileInvocation) -> str` interface. A new
`RouteExecutor` owns named adapters, policy resolution, provider semaphores,
route order, and fallback classification.

The pipeline invokes a profile through `RouteExecutor`. The executor returns
the response text plus the selected provider, model, route index, and prior
failed route attempts. Invocation parsing and repair remain in `invocation.py`.
If repair is required, invocation pins the repair call to the selected route.

Provider semaphores guard each individual transport call. Retries and repair
calls reacquire the same provider semaphore. A semaphore is always released in
a `finally` path. The existing global thread pool continues to limit active
review profiles.

## Failure And Fallback Semantics

Each adapter error keeps its current transport classification. The route
executor adds provider and model context without exposing credentials.

Fallback eligibility is fixed for the prototype:

- Eligible: timeout, network failure, HTTP `429`, `500`, `502`, `503`, `504`,
  `404`, and `410`.
- Not eligible: HTTP `400`, `401`, `403`, `422`, adapter configuration failure,
  profile configuration failure, and invalid output after repair.

Transport retries finish within a route before fallback begins. A route that
succeeds after a retry does not use a fallback. When all eligible routes fail,
the final role failure contains every sanitized route attempt in order.

Extraction remains fatal when no route succeeds. Reviewer and synthesis failure
semantics remain governed by the existing required/strict policy. Fallback does
not change finding order or status calculation.

## Diagnostics

Progress events add `provider` while retaining profile and model. New event
kinds include `route_started`, `route_failed`, and `fallback_started`.

Result role failures gain an optional `route_attempts` array. Each item contains
provider, model, route index, failure kind, message, and optional HTTP status.
Successful route metadata is not added to findings in this prototype because
findings already identify the source profile. The Markdown report states when
fallback was used and identifies the selected route through progress output.

All provider response details remain bounded and sanitized. CLI redaction uses
all configured provider secrets. No API key, authorization header, or complete
request header is written to output.

## Preflight

Before any model call, preflight validates:

- Configuration schema `1.1`.
- Provider adapter type, URL, credential variable, and concurrency value.
- Presence of every credential used by any route.
- Policy route count and duplicate route pairs.
- Every route provider reference.
- Every profile policy reference.
- Existing profile names and phase compatibility.
- Non-empty model identifiers.
- Placeholder values across all providers and routes.
- Generation settings that do not override transport keys.

Preflight validates all configured routes, including fallbacks. This prevents a
run from discovering a broken fallback only after the primary route fails.

## Testing

Automated tests use fake adapters and injected semaphores or blocking events.
They cover route order, fallback classification, retry-before-fallback,
same-route repair, all-routes failure, provider concurrency, slot release after
exceptions, global concurrency interaction, partial reviewer success, fatal
extraction, synthesis failure, deterministic finding order, configuration
references, duplicate routes, missing credentials, diagnostics, and secret
redaction.

The prototype acceptance test uses fake providers. Live multi-provider tests are
manual because service availability, credentials, model access, quota, and cost
are external conditions.

## Out Of Scope

- Automatic model discovery or selection.
- Dynamic health, latency, quota, or cost scheduling.
- Circuit breakers or persisted provider health.
- Multiple simultaneous models for one role, voting, or consensus.
- Provider-specific adapter types.
- Streaming, chunking, credential rotation, or external rate-limit state.

## Acceptance Criteria

- A profile can use a primary provider/model and one or more ordered fallbacks.
- Different profiles can use different policies and providers in one run.
- Temporary and unavailable-model failures fall back only after route retries.
- Authentication, request, configuration, and invalid-output failures do not
  silently fall back.
- Provider concurrency limits hold under concurrent reviewer execution.
- Failed routes appear in sanitized diagnostics.
- Existing review status, strictness, repair, and deterministic merge behavior
  remain unchanged.
- Unit tests, Ruff, build, and `git diff --check` pass.

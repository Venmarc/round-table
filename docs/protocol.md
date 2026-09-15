# Round Table Protocol 1.0

Round Table uses JSON-compatible artifacts for internal interchange. Human-facing
Markdown rendering is a separate deterministic presentation layer.

## Versioning

Artifacts declare `protocol_version`. Adding optional fields requires a minor
version. Removing or renaming fields, or making new fields required, requires a
major version.

## Ownership

Hosts resolve natural-language references, obtain permission to read sources,
preserve source content and provenance, and report omitted sources.

The core validates artifacts, enforces phase preconditions, checks semantic
references, computes deterministic status, and surfaces profile failures.

Profiles return schema-valid artifacts, cite inspected evidence, distinguish
observed, missing-evidence, and speculative findings, and avoid provider-specific
fields in protocol artifacts.

## Intent Preconditions

- `consolidate` accepts instructions and clarifications without a plan or
  evidence source.
- `plan_review` requires at least one `plan` source.
- `audit` requires at least one `evidence` source.

## Task Briefings

Hosts may add an optional `task_briefings` object to a request. Keys are profile
names and values are task-specific guidance for those profiles:

```json
{
  "task_briefings": {
    "consistency-auditor": "Compare the plan with the brief line by line.",
    "edge-case-devil": "Probe rollback, recovery, and hidden assumptions."
  }
}
```

An omitted profile key uses a deterministic fallback built from request metadata,
source labels and kinds, the canonical requirement count, and the active role.
Task briefings may direct attention but are not evidence. Workspace material must
be included as an identified request source before it can support a finding.

Results may include `briefing_provenance`, which records only each invoked
profile and whether its briefing source was `host` or `fallback`. Full briefing
text is not retained in the result.

## Semantic Invariants

JSON Schema validates individual artifact shapes but does not enforce every
cross-artifact relationship. The fixed-phase pipeline must enforce these rules:

- IDs are unique within an artifact, including nested source, requirement, and
  finding IDs.
- Every source, requirement, and finding reference resolves within the run.
- Request IDs agree across all artifacts in one run.
- Each finding's `source_profile` agrees with its producing findings envelope.
- A required profile failure affects strict-mode status.

## Synthesis

The optional synthesis artifact supplies summary text, finding order, and group
headings. It is presentation metadata only. The program owns status, completion,
finding severity, evidence, and all final result fields.

## Examples

- [Consolidate request](../examples/consolidate/request.json)
- [Plan review request](../examples/plan-review/request.json)
- [Audit request](../examples/audit/request.json)
- [Canonical requirements](../examples/shared/requirements.json)
- [Reviewer findings](../examples/shared/findings.json)
- [Partial final result](../examples/shared/result.json)

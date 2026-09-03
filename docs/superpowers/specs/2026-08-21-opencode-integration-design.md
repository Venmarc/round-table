# OpenCode Delegated Review Integration

## Goal

Provide an installable OpenCode skill for delegated Round Table reviews. The
skill translates an agent's approved review request into the existing Round
Table request and result artifact workflow. The core engine remains responsible
for schema validation, provider execution, retries, redaction, status, and
diagnostics.

## Scope

This slice supports one workflow:

1. An agent receives a review instruction and approved source references.
2. The agent requires an explicit Round Table configuration path.
3. The agent creates a retained request artifact.
4. The agent invokes the installed `round-table` command.
5. The agent reads the generated Markdown report and reports its result.

This slice does not add automatic configuration discovery, automatic context
discovery, direct individual-profile commands, OpenCode-managed subagent
orchestration, a new CLI input mode, provider credentials, or live provider
testing.

## Selected Approach

The integration is a repository skill under
`integrations/opencode/round-table-review/`. The user can copy or link this
directory into an OpenCode skills directory. The skill uses the existing CLI
as its process boundary.

The skill keeps the generated request under
`.round-table/requests/<request-id>.json`. The configured core output directory
continues to own Markdown and optional JSON result artifacts. The request ID is
the correlation key across all artifacts and command messages.

The skill does not add a Python orchestration wrapper. A wrapper would duplicate
CLI validation and create a second source of truth for result semantics. The
skill documentation can express the host behavior, while contract tests protect
the required instructions and paths.

## Request Contract

The skill creates a request that satisfies the existing request schema. It must
include:

- `protocol_version`
- a unique `request_id` using the existing `RUN-...` convention
- the user's `intent`
- the user's review `instruction`
- approved `sources`
- `requested_profiles`

The skill must preserve source IDs, source paths, source content, and profile
names. It must not invent source content or silently omit an approved source.
The core CLI remains the authority for final schema validation.

The explicit configuration path is a required input. The skill stops with a
clear setup message when the path is missing. It does not search project or home
directories and does not select a provider configuration.

## Execution Contract

The skill invokes exactly:

```bash
round-table review --config <config-path> --request <request-path>
```

The skill treats exit code `0` as a complete command result and exit code `2` as
an incomplete or failed review that may still have useful artifacts. Other
non-zero codes are command failures. The skill reads the Markdown report when
it exists, even after exit code `2`.

The skill reports a missing report as an integration failure. It includes the
request path, expected result path, exit code, and available stderr without
claiming that the review completed.

## Result Contract

The agent returns:

1. A short status summary with request ID, status, completeness, and artifact
   paths.
2. Any role failures or omitted sources visible in the JSON result artifact.
3. The complete Markdown report when its size permits.

When the report is too large for the host response, the agent gives the artifact
path and a concise summary. It must not replace a failed or incomplete result
with a success statement.

## Security And Approval

- API keys stay in environment variables named by the selected configuration.
- The skill never asks the user to paste an API-key value into chat.
- The skill never writes credentials to request files, logs, or reports.
- Source material is sent only after the user has approved the provider and
  endpoint for that material.
- Setup and installation checks stop before live provider calls.
- The skill reports exact failures and does not hide or retry outside the core
  CLI's defined behavior.
- The skill must not print environment values or include them in generated
  artifacts.

## Prototype Verdict

A throwaway terminal prototype exercised the host-owned state model without
provider calls. It verified that the retained request artifact survives every
case, missing configuration stops before command execution, exit code `2` can
still produce an incomplete report, and a missing report is distinguishable
from a partial review. The prototype was deleted after verification.

## Testing

Contract tests will verify the repository skill shape and required instructions.
They will assert the explicit configuration rule, retained request path, exact
CLI command, result handling, failure handling, and credential safety language.

The existing CLI tests remain the execution proof for request validation,
artifact writing, exit codes, diagnostics, and secret redaction. A fake-adapter
acceptance check will cover the integration's documented end-to-end paths without
network calls or provider credentials.

## Acceptance Criteria

- The skill is discoverable from the documented repository integration path.
- An agent knows where to install or link the skill.
- The skill requires an explicit configuration path.
- The skill retains request artifacts under `.round-table/requests/`.
- The skill uses the existing CLI command without a parallel execution path.
- The skill reads reports after both successful and incomplete runs.
- The skill reports missing reports and command failures clearly.
- The skill preserves request IDs and artifact paths.
- The skill documents API-key and source-approval rules.
- Contract, CLI, lint, build, and diff checks pass.

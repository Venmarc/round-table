---
name: round-table-review
description: Use when an OpenCode user asks for a delegated Round Table review of approved files, text, plans, or other source material.
---

# Round Table Review

Run the installed Round Table pipeline for a user-approved instruction and
source set. Keep OpenCode responsible for resolving host context. Keep the core
CLI responsible for validation, model calls, policy, redaction, and artifacts.

The delegated flow is: collect the review instruction and approved source
material, write a request artifact, run `round-table review`, then read and
return the synthesized report from the Markdown report and JSON artifact.

## Required Inputs

Before execution, identify:

- The review instruction and intent.
- The exact source material approved for provider access.
- The requested profiles, or an empty list for the configured lineup.
- An explicit configuration path supplied by the user or project instructions.

Do not search home or project directories for a configuration. Do not guess a
provider, endpoint, model, or profile lineup. Stop and explain the missing setup
when no explicit configuration path is available.

Confirm that the user has approved the provider and endpoint to receive the
selected source material. Do not silently add conversation content or workspace
files.

## Create The Request

Create the request artifact at `.round-table/requests/<request-id>.json` from the existing request
schema. Use a unique `RUN-...` request ID and retain the file for audit and
reruns. Include these fields:

```json
{
  "protocol_version": "1.0",
  "request_id": "RUN-...",
  "intent": "consolidate",
  "instruction": "...",
  "sources": [],
  "requested_profiles": []
}
```

Preserve source IDs, source paths, source content, and profile names exactly.
Do not invent source content. Do not silently omit an approved source. The CLI
performs final schema validation.

## Run The Review

Invoke this existing command from the user's project directory:

```bash
round-table review --config <config-path> --request <request-path>
```

Do not read or print API-key values. The CLI reads each credential from the
environment variable named by the configuration.

Interpret command results as follows:

- Exit code `0`: inspect and return the generated report.
- Exit code `2`: the review is incomplete or failed, but diagnostic Markdown
  and JSON artifacts can still exist. Inspect them before responding.
- Any other non-zero code: report a command failure and include sanitized
  stderr.

Always read the Markdown report when it exists, including after exit code `2`.
Read the JSON artifact when retained. Use it to report status, completeness,
role failures, and omitted sources. If the expected report does not exist,
report a missing report with the request path, expected result path, exit code,
and available sanitized stderr. Do not claim completion.

## Return The Result

Return a short summary that includes:

- Request ID.
- Status and completeness.
- Request, Markdown, and available JSON artifact paths.
- Role failures and omitted sources.

Then include the complete synthesized report from the Markdown report when its size permits. For a report
that does not fit, provide a concise summary and its path. Never describe an
incomplete or failed result as successful.

## Security Rules

- Never ask the user to paste an API-key value into chat.
- Never write credentials to configuration, request, log, or report files.
- Do not print environment values or authorization headers.
- Do not send private, regulated, or secret source material until the user has
  approved the provider and endpoint.
- Stop setup verification before live provider calls unless the user explicitly
  approves a live review.
- Preserve the core CLI's sanitized failure details. Do not add external retries
  or hide failures.

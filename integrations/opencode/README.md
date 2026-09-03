# OpenCode Integration

The [`round-table-review`](round-table-review/) skill lets an OpenCode agent run
an installed Round Table review through the existing terminal command. The skill
creates a retained request artifact, invokes the core CLI, and returns the
synthesized report with its completion state.

This integration also provides three direct profile skills:

- [`detail-hawk`](round-table-detail-hawk/)
- [`consistency-auditor`](round-table-consistency-auditor/)
- [`edge-case-devil`](round-table-edge-case-devil/)

Direct skills use the OpenCode host model and return natural-language findings
for approved source material. Each direct skill runs one profile only. It is
not a complete Round Table review and does not invoke the full Round Table CLI.

Direct skills require provider and endpoint approval before sending source
material. Never provide an API key in chat or store it in a skill, project file,
log, or report.

OpenCode-managed subagent orchestration remains a separate future slice.

Skill installation into a host's native skills directory remains a future
roadmap item. See the delegated skill README for its configuration details.

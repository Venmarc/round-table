# Product Goals

## End Goal

Round Table lets a user or an agent send a review to a structured panel and
receive a useful synthesized result. The same role prompts and protocol rules
support command-line execution, host-managed subagents, and direct profile use.

## User Paths

### Delegated Installed Review

The user installs Round Table and configures a provider API key. Their agent
delegates a complete review to the installed `round-table` command. Round Table
runs extraction, concurrent reviews, deterministic policy, optional synthesis,
and report rendering. The agent receives the synthesized output and can explain
the result to the user.

Acceptance criteria:

- A supported host can discover and call the installed command.
- The host passes a complete request without manual file construction.
- Round Table returns the report path and machine-readable result when enabled.
- The host can return the synthesized result and visible partial-failure details.

### Agent-Native Round Table

The user or agent can run a review without delegating model calls to the Round
Table process. The host delegates separate subagents with the Detail Hawk,
Consistency Auditor, and Edge-Case Devil prompts. The host validates their
artifacts, applies the Round Table protocol, delegates synthesis, and returns a
final report.

Acceptance criteria:

- Each role has a host-ready prompt and clear input and output contract.
- The host preserves requirement IDs, finding evidence, and profile identity.
- The host cannot let synthesis change status, severity, or failure metadata.
- The host handles missing, invalid, or failed subagent output explicitly.

### Direct Profile Use

The user can invoke one profile in a normal conversation. For example:

> Act like a Detail Hawk and extract all the points from the rambling I just did
> above.

The agent loads the selected profile, uses the available conversation context,
and returns a readable extraction. It does not claim to inspect unavailable
sources or invent missing requirements.

Acceptance criteria:

- The user can invoke each supported profile by name.
- The agent states when context is missing or ambiguous.
- The response is readable without requiring protocol knowledge.
- Structured output remains available when another workflow needs it.

### Agent-Assisted Setup

The README provides a copy-and-paste setup prompt for users who do not want to
perform a manual installation. The user's agent clones or locates Round Table,
installs it, runs local checks, creates or selects a configuration, and explains
the one remaining user action: entering an API key.

The setup prompt must instruct the agent to:

- Never request, print, commit, or store the API key in project files.
- Ask the user to set the documented environment variable themselves.
- Use placeholder or user-approved provider and model values.
- Run tests and report exact failures instead of hiding them.
- Stop before live provider calls unless the user explicitly approves them.
- Leave a repeatable command for the first review.

Acceptance criteria:

- A new user can paste one prompt into a supported agent.
- The agent completes local setup without unexplained manual edits.
- The user enters the API key separately.
- The agent verifies installation before asking for a live review.

## Delivery Order

1. Package the first host integration for installed delegated reviews.
2. Add direct profile commands for individual conversational use.
3. Add host-managed subagent orchestration using the same protocol artifacts.
4. Add the README setup prompt and test its safety and repeatability.
5. Run clean-install, host, and provider acceptance checks.

OpenCode is the recommended first host because this project already uses
OpenCode-style profile and subagent concepts. Other hosts should reuse the same
portable prompts and protocol rather than create separate role definitions.

## Current Boundary

The neutral `round-table review` command, packaged profiles, protocol schemas,
synthesis rules, provider routing, and fallback behavior exist. Host integration,
direct conversational wrappers, agent-native orchestration, and the copy-paste
setup prompt remain the next product work.

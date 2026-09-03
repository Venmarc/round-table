# Roadmap

1. Foundation and protocol contracts. Complete.
2. Portable starter profiles and removal of the four root drafts. Complete.
3. Fixed-phase pipeline, deterministic policy, and Markdown renderer. Complete.
4. OpenAI-compatible reference adapter and partial-failure behavior. Complete.
5. OpenCode delegated review skill is complete. Direct profile skills are
   complete.
   OpenCode-managed subagent orchestration and individual-role orchestration
   remain pending.
6. Neutral terminal command is complete; additional adapters remain pending.
7. Named provider routing, per-profile ordered fallback policies, and
   per-provider concurrency are complete.

Automatic context discovery and automatic chunking remain pending. Additional
adapter types also remain pending.

Native host skill installation remains pending. It should install the supported
skills into the host's native skills directory without relying on symlinks or
platform-specific shortcuts. The initial bundle should include `round-table`,
`consistency-auditor`, `detail-hawk`, and `devil-advocate`.

The [product goals](product-goals.md) define the remaining product milestone:
agent-native subagent reviews and a copy-paste setup prompt. The delegated and
direct OpenCode host integrations are complete. Native orchestration and
onboarding remain pending.

Starter model selection is a pre-release configuration decision, not a prompt
contract.

# OpenCode Direct Profile Skills Design

## Status

Approved design direction: option 1, host adapter around each packaged prompt.

## Goal

Add three independently discoverable OpenCode skills for direct, conversational
use of the supported Round Table profiles:

- `detail-hawk`
- `consistency-auditor`
- `edge-case-devil`

Each skill uses the OpenCode host model directly and returns readable,
natural-language findings for user-approved source material.

Direct profile use is a narrower workflow. It must not claim to be a complete
Round Table panel review.

## Existing Boundary

The full Round Table CLI remains responsible for extraction, panel review,
synthesis, provider routing, retries, policy, structured findings, and report
artifacts.

The direct OpenCode skills do not invoke the CLI. They do not add a CLI command,
provider adapter, credential flow, persistence layer, or structured direct
profile schema.

The existing packaged prompts remain the source material for the role mapping:

| Direct skill | Packaged prompt |
|---|---|
| `detail-hawk` | `src/round_table/profiles/detail-hawk.md` |
| `consistency-auditor` | `src/round_table/profiles/consistency-auditor.md` |
| `edge-case-devil` | `src/round_table/profiles/edge-case-devil.md` |

The `synthesizer` prompt remains internal to the full pipeline. `detail-hawk`
extraction remains internal to the full pipeline as a canonical JSON operation.

## Direct Skill Behavior

Each skill will:

1. Trigger only when the user requests its named profile.
2. Reference exactly one packaged profile prompt.
3. Apply the role with the host model directly.
4. Review only source material approved for the current host or provider.
5. Return natural-language findings rather than canonical JSON.
6. Include source paths, source IDs, or exact quotes when available.
7. State uncertainty, ambiguity, and missing context.
8. State that the result is a single-profile review.
9. State that the result is not a complete Round Table panel review.
10. Avoid invented evidence, citations, confidence, source content, or
    requirement IDs.
11. Avoid API-key handling and avoid printing or storing credentials.
12. Avoid sending private, regulated, or secret material without provider and
    endpoint approval.

The skills will instruct the host to preserve evidence semantics from the
packaged profile while adapting the conversational result to prose.

## Detail Hawk Adaptation

The packaged `detail-hawk.md` prompt defines the full pipeline extraction role.
That role returns a canonical requirements object and remains unchanged.

The direct `detail-hawk` skill will use the same prompt mapping and extraction
discipline as role guidance, but its host-facing result will be readable prose.
It will not create or claim to create a canonical requirements ledger. It will
not invent canonical requirement IDs when the source context has no ledger.

This keeps the direct output contract consistent across all three skills without
changing the full pipeline contract.

## Output Contract

Each direct skill will ask the host to return:

1. A clear single-profile review label.
2. Findings in natural language.
3. Evidence for each finding, using a source path, source ID, or exact quote
   when available.
4. Uncertainty and missing context.
5. A short statement that the result is not a full panel synthesis.

The response will not require protocol knowledge from the user. The response
will not claim deterministic status, final severity policy, synthesis, or full
panel coverage.

## Source And Security Rules

The user or project instructions must identify the source material for review.
The host must not silently add conversation content or workspace files that the
user did not approve.

The host must confirm approval for the provider and endpoint before sending
private, regulated, or secret source material. The skills must never ask for,
read, print, or store API-key values. Credentials must remain outside skill
files, chat, project files, logs, and reports.

When source context is empty, unavailable, or insufficient, the skill must say
so and limit the result. It must not manufacture findings or evidence.

## Testing

Contract tests will read the skill files and integration documentation. They
will verify:

- all three expected skill files exist;
- frontmatter uses the local `name` and `description` convention;
- each description begins with `Use when`;
- each skill maps to exactly one expected packaged prompt;
- no skill maps to extractor or synthesizer prompts as a direct operation;
- each skill requests prose findings, evidence, uncertainty, and source
  references;
- each skill distinguishes direct output from a complete panel review;
- each skill requires approved sources and protects credentials;
- each skill forbids invented evidence and requirement IDs;
- the integration documentation names all three skills and their narrower scope.

The implementation will run the focused contract tests, documentation tests,
the complete test suite, Ruff, the package build, and `git diff --check`.

## Prototype Verdict

A throwaway, offline prototype verified four states before production skill
files were added:

- supported profile maps to its exact packaged prompt and direct-review label;
- unknown profile produces an explicit unsupported-profile state;
- empty sources produce an insufficient-context state;
- an approved source appears in the review input state.

The prototype made no network calls, persisted no data, handled no credentials,
and added no production helpers. It was deleted after the observed states were
recorded.

## Scope

The implementation will add the three OpenCode skill files, focused contract
tests, and the required integration, root README, roadmap, and design-spec
updates. It will preserve unrelated dirty-worktree changes and will not create
a commit unless explicitly requested.

# OpenCode Direct Profile Skills Implementation Plan

> **For agentic workers:** Use the test-driven-development workflow. Complete each task in order. Do not edit production files before the relevant failing test exists and has failed for the expected reason.

**Goal:** Add three direct OpenCode skills that run one packaged review profile against approved source material and return natural-language findings.

**Architecture:** Keep direct profile execution in the OpenCode host. Each skill binds to one existing portable prompt and uses the host model directly. Do not add a second Round Table runtime path or a new CLI command. The full Round Table CLI remains responsible for extraction, panel review, synthesis, provider routing, retries, structured findings, and report artifacts.

**Tech Stack:** OpenCode skill Markdown, packaged Markdown prompts, Python pytest contract tests, existing documentation and lint tooling.

## Global Constraints

- Expose only `detail-hawk`, `consistency-auditor`, and `edge-case-devil`.
- Keep `detail-hawk` extraction and `synthesizer` internal to the full pipeline.
- Return natural-language findings, not canonical JSON.
- Require user-approved source material.
- Do not invent requirement IDs when no extraction ledger exists.
- Do not claim a direct profile result is a complete Round Table review.
- Keep API keys out of chat, skill files, project files, logs, and reports.
- Do not send private, regulated, or secret material without provider and endpoint approval.
- Preserve unrelated dirty-worktree changes.
- Do not commit unless the user explicitly requests a commit.

## File Map

- Create `integrations/opencode/round-table-detail-hawk/SKILL.md`: direct Detail Hawk skill.
- Create `integrations/opencode/round-table-consistency-auditor/SKILL.md`: direct Consistency Auditor skill.
- Create `integrations/opencode/round-table-edge-case-devil/SKILL.md`: direct Edge-Case Devil skill.
- Create README files beside each skill only when installation or discovery needs profile-specific guidance.
- Create `tests/test_opencode_profiles.py`: skill frontmatter, prompt mapping, safety, and output-contract tests.
- Create `docs/superpowers/specs/2026-08-23-opencode-direct-profile-skills-design.md`: approved design and prototype verdict.
- Modify `integrations/opencode/README.md`: document the three direct skills and distinguish them from the full review skill.
- Modify `README.md`: link the direct profile skills and explain their narrower result contract.
- Modify `docs/roadmap.md`: mark direct profile use complete only after all tests pass.

## Task 1: Confirm Existing Profile Contracts

**Files:**
- Read: `src/round_table/profiles/manifest.json`
- Read: `src/round_table/profiles/detail-hawk.md`
- Read: `src/round_table/profiles/consistency-auditor.md`
- Read: `src/round_table/profiles/edge-case-devil.md`
- Read: `integrations/opencode/round-table-review/SKILL.md`
- Read: nearest `AGENTS.md` files and project documentation

**Interfaces:**
- Consumes the existing packaged profile names and prompt files.
- Produces the exact profile-to-prompt mapping used by Task 2.

- [ ] **Step 1: Verify the manifest names**

Run:

```bash
.venv/bin/python -c 'import json; print(json.load(open("src/round_table/profiles/manifest.json")))'
```

Expected: the manifest contains `detail-hawk`, `consistency-auditor`, and
`edge-case-devil`, each with a packaged prompt path.

- [ ] **Step 2: Verify the prompt files exist**

Run:

```bash
test -f src/round_table/profiles/detail-hawk.md
test -f src/round_table/profiles/consistency-auditor.md
test -f src/round_table/profiles/edge-case-devil.md
```

Expected: all commands exit successfully.

- [ ] **Step 3: Check OpenCode discovery assumptions**

Inspect existing local OpenCode skill conventions if available. Do not invent
frontmatter fields that the repository cannot verify. Use the same minimal
`name` and `description` frontmatter already used by the delegated skill.

## Task 2: Prototype Profile Selection And Evidence Rules

**Files:**
- Create temporarily: `integrations/opencode/prototype_direct_profile.py`
- Modify after prototype: `docs/superpowers/specs/2026-08-23-opencode-direct-profile-skills-design.md`
- Delete after prototype: `integrations/opencode/prototype_direct_profile.py`

**Interfaces:**
- Consumes profile names, prompt paths, and source records.
- Produces a visible state trace for profile selection, missing source context,
  and direct-review labeling.

- [ ] **Step 1: Write the throwaway prototype**

The prototype must exercise these cases without network calls:

```text
requested profile -> matching prompt path -> direct-review label
unknown profile -> explicit unsupported-profile state
empty sources -> insufficient-context state
approved source -> source ID/path appears in the review input state
```

Print the full state after each case. Do not add persistence, provider calls,
or production helpers.

- [ ] **Step 2: Run the prototype**

Run:

```bash
.venv/bin/python integrations/opencode/prototype_direct_profile.py
```

Expected: each state is printed and assertions pass.

- [ ] **Step 3: Record the prototype verdict**

Write the observed mapping and evidence rules into the design specification.
State that the prototype is throwaway and delete it after recording the result.

- [ ] **Step 4: Delete the prototype**

Use `apply_patch` to remove the temporary file. Confirm it is absent:

```bash
test ! -e integrations/opencode/prototype_direct_profile.py
```

## Task 3: Add Failing Profile Contract Tests

**Files:**
- Create: `tests/test_opencode_profiles.py`

**Interfaces:**
- Tests read skill files from `integrations/opencode/`.
- Tests treat the packaged prompt paths as the source-of-truth mapping.

- [ ] **Step 1: Write the failing tests**

Add tests for these behaviors:

```python
def test_three_direct_profile_skills_have_valid_frontmatter():
    # Assert each expected SKILL.md exists, has the expected name, and has a
    # description beginning with "Use when".
    ...


def test_each_skill_binds_to_exactly_one_packaged_prompt():
    # Assert each skill names exactly one expected profile prompt and does not
    # bind to extractor or synthesizer prompts.
    ...


def test_direct_profile_skills_define_natural_language_findings():
    # Assert each skill requests prose findings, evidence, uncertainty, and
    # source paths or quotes.
    ...


def test_direct_profile_skills_distinguish_single_profile_from_full_review():
    # Assert each skill says it is not a complete Round Table panel review.
    ...


def test_direct_profile_skills_require_approved_sources_and_protect_credentials():
    # Assert each skill requires approved source material, forbids API-key
    # handling, and forbids invented requirement IDs or evidence.
    ...


def test_opencode_docs_link_the_direct_profile_skills():
    # Assert the integration README names all three skills and explains their
    # narrower scope.
    ...
```

Use the existing YAML dependency and test style from

- [ ] **Step 2: Run the focused tests to verify RED**

Run:

```bash
.venv/bin/python -m pytest -q tests/test_opencode_profiles.py
```

Expected: failure because the three direct skill files and documentation do
not yet exist. Fix test setup errors before continuing. Do not implement the
skills before observing this expected failure.

## Task 4: Implement The Three Direct Skills

**Files:**
- Create: `integrations/opencode/round-table-detail-hawk/SKILL.md`
- Create: `integrations/opencode/round-table-consistency-auditor/SKILL.md`
- Create: `integrations/opencode/round-table-edge-case-devil/SKILL.md`

**Interfaces:**
- Each skill is independently discoverable by OpenCode.
- Each skill binds to one packaged prompt.
- Each skill returns direct natural-language findings.

- [ ] **Step 1: Add common direct-review rules to each skill**

Each skill must state:

```text
Use the host model to apply the named profile to approved source material.
This is a direct single-profile review, not a complete Round Table review.
Do not run the full Round Table CLI for this skill.
Do not ask for, read, print, or store API keys.
Do not send source material without provider and endpoint approval.
```

- [ ] **Step 2: Bind each skill to one prompt**

Use these exact mappings:

```text
detail-hawk -> src/round_table/profiles/detail-hawk.md
consistency-auditor -> src/round_table/profiles/consistency-auditor.md
edge-case-devil -> src/round_table/profiles/edge-case-devil.md
```

Do not expose `synthesizer.md` or treat `detail-hawk` as a standalone
extraction ledger unless the source context already includes one.

- [ ] **Step 3: Define the direct output**

Each skill must instruct the agent to return:

```text
1. A clear single-profile review label.
2. Findings in natural language.
3. Evidence with source path, source ID, or exact quote when available.
4. Uncertainty and missing context.
5. A short statement that the result is not a full panel synthesis.
```

The skill must instruct the agent not to invent evidence, citations,
requirement IDs, confidence, or source content.

- [ ] **Step 4: Run focused tests**

Run:

```bash
.venv/bin/python -m pytest -q tests/test_opencode_profiles.py
```

Expected: all profile contract tests pass.

## Task 5: Update Integration Documentation

**Files:**
- Modify: `integrations/opencode/README.md`
- Modify: `README.md`
- Modify: `docs/roadmap.md`
- Create or modify: `tests/test_documentation.py`

**Interfaces:**
- Documentation describes the direct profile skills without changing the full
  delegated-review contract.
- Roadmap status reflects only behavior that has passed verification.

- [ ] **Step 1: Add direct profile documentation tests first**

Assert that the integration documentation names all three skills, describes
natural-language findings, states the full-review boundary, and preserves
credential and source-approval rules.

- [ ] **Step 2: Run the documentation tests**

Run:

```bash
.venv/bin/python -m pytest -q tests/test_documentation.py -k 'profile or opencode'
```

Expected: RED until the documentation is updated.

- [ ] **Step 3: Update the integration README**

Document the three direct skills and distinguish them from

- [ ] **Step 4: Update the root README**

Link the OpenCode integration and state that users can invoke one of the three
direct review profiles. Retain the existing full-review installation and
credential guidance.

- [ ] **Step 5: Update the roadmap**

Mark direct profile use complete only after all focused and full tests pass.
Keep agent-native subagent reviews and the copy-paste setup prompt pending.

- [ ] **Step 6: Run documentation tests**

Run:

```bash
.venv/bin/python -m pytest -q tests/test_documentation.py
```

Expected: all documentation tests pass.

## Task 6: Full Verification

**Files:**
- Read: all changed files
- Do not modify unrelated files during verification.

- [ ] **Step 1: Run the complete test suite**

```bash
.venv/bin/python -m pytest -q
```

Expected: all tests pass.

- [ ] **Step 2: Run lint**

```bash
.venv/bin/python -m ruff check .
```

Expected: `All checks passed!`

- [ ] **Step 3: Build the package**

```bash
.venv/bin/python -m build
```

Expected: source archive and wheel build successfully.

- [ ] **Step 4: Check the diff**

```bash
```

Expected: no whitespace errors. Report unrelated dirty-worktree files without
modifying them.

- [ ] **Step 5: Review scope**

Confirm that no new CLI command, provider adapter, credential handling,
structured direct-profile schema, or full-pipeline claim was added.

## Completion Report

The completion response must include:

- The three direct skills added.
- The exact prompt mappings.
- The direct-review versus full-review boundary.
- Prototype result and deletion status.
- Focused and full verification results.
- Any unresolved OpenCode discovery limitation.
- Every changed file and its reason.

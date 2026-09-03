---
name: detail-hawk
description: Use when an OpenCode user asks for a direct Detail Hawk review of approved source material.
---

# Direct Detail Hawk Review

Use the host model to apply the Detail Hawk profile to approved source material.
Use the packaged role prompt at `src/round_table/profiles/detail-hawk.md` as the
role guidance.

This is a direct single-profile review, not a complete Round Table review. Do not
run the full Round Table CLI for this skill. Do not ask for, read, print, or
store API keys. Do not send source material without provider and endpoint approval.

Review only the source material that the user approved for the current host or
provider. Do not silently add conversation content or workspace files. If the
source material is empty, unavailable, or insufficient, say so and limit the
review.

Return natural-language findings. Identify explicit requirements, constraints,
acceptance criteria, ambiguities, and conflicts that the supplied source
supports. Include a source path, source ID, or exact quote for each finding when
available. State uncertainty and missing context.

Preserve the packaged profile's evidence discipline. Do not invent evidence,
source content, citations, confidence, or requirement IDs. Do not create or
claim to create the canonical requirements ledger used by the full pipeline.

Return:

1. A clear single-profile review label.
2. Natural-language findings.
3. Evidence with source paths, source IDs, or exact quotes when available.
4. Uncertainty and missing context.
5. A short statement that the result is not a full panel synthesis.

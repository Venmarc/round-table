# Legacy Workflow Comparison and Task Briefing Design

## Purpose

Record what the August 15 PC screenshots reveal about the earlier AGY/OpenCode
round-table workflow, contrast that workflow with the current portable Round
Table package, and preserve the useful behavior that may have been lost during
packaging.

This document approves one design direction: a host or controller agent should
normally author the task-specific briefing given to specialist reviewers. Round
Table should accept that briefing explicitly and provide a deterministic
fallback when a host does not supply one.

This is an evidence and design document. It does not authorize runtime changes
by itself.

## Evidence Scope

The comparison is based on the chronological screenshots in
`/home/venmarc/.tmp`, from:

- `Screenshot From 2026-08-15 01-46-05.png`
- through `Screenshot From 2026-08-15 01-58-24.png`

The screenshots under `/home/venmarc/.tmp/later` were not inspected. The
screenshots show one actual review session and therefore establish demonstrated
behavior, not every behavior the old system may have supported.

Current Round Table behavior was checked against:

- `src/round_table/pipeline.py`
- `src/round_table/invocation.py`
- `src/round_table/profiles/*.md`
- `src/round_table/schemas/*.schema.json`
- `docs/superpowers/specs/2026-08-11-reliable-review-workflow-design.md`
- `docs/superpowers/plans/2026-08-11-reliable-review-workflow.md`

The active reliability design deliberately excludes automatic context
discovery. The differences described below are therefore not all regressions;
some are consequences of the current package boundary.

## Observed PC Workflow

### Controller preparation

The parent agent first resolved and read the user's referenced files. It formed
an interpretation of how the vault questions document, design document, and
implementation plan related to one another. It then planned three specialist
reviews followed by synthesis and final publication.

Before launching the specialists, the parent agent authored task-specific
instructions for each one. These instructions sat on top of the specialist's
role identity. They included:

- The documents under review and a summary of their contents.
- The purpose of this particular review.
- The specialist perspective to apply.
- Concrete questions or areas to inspect.
- Expected report structure and status vocabulary.
- The later handoff expectation: a synthesizer would consume the report.

This was not merely a static role prompt. The parent translated the user's
request and the discovered source relationships into an investigation brief.

### Specialist execution

Three specialists ran concurrently:

- Detail Hawk audited requirement fidelity line by line.
- Consistency Auditor checked conventions, architecture, integration, and
  future maintenance conflicts.
- Devil Advocate probed failure modes, edge cases, regressions, and hidden
  assumptions.

Each specialist received substantial source context and then independently used
workspace tools. The agents read files beyond the three initial documents,
including `AGENTS.md`, `BRAIN.md`, `index.md`, `LINT-REPORT.md`, relevant
directories, and current vault state. They checked whether planned paths and
files existed and compared plan assumptions with real content and structure.

Their outputs preserved extensive rationale. Examples included requirement
mapping tables, exact omissions, implementation assumptions, severity-ranked
issues, failure-mode tables, scores, and concrete changes. The numeric scores
were reviewer judgments such as fidelity or robustness scores; they were not
finding identifiers.

### Synthesis and handoff

The controller waited for all three independent reports before starting the
synthesizer. The synthesizer received the reviewers' full prose reports, not
only normalized finding records. It manually deduplicated overlaps, attributed
sources, reprioritized findings, selected a decision, and wrote a readable
review containing:

- Summary.
- Merged and prioritized findings.
- Severity and reviewer attribution.
- Requirement references.
- Decision.
- Required changes.
- Blocking issues.

The intended output was `cli-shared-context/requests/plan-review.md`, followed
by a readiness sentinel. When the synthesizer attempted to use an unavailable
write tool, it recovered by returning the complete Markdown for the parent to
persist.

The surrounding protocol also documented recovery from stale sentinels, format
mismatches, missing files, and deadlocks.

## Current Portable Round Table

### Invocation construction

Every current model invocation contains two messages:

1. A system message containing the packaged role prompt, complete JSON Schema,
   and a valid output example.
2. A user message containing a sorted JSON payload.

For a reviewer, the payload contains the original request and canonical
requirements extracted in the first phase. The request includes a global
natural-language `instruction` and the supplied source text.

This is strong contract packaging, but it is not a controller-authored task
briefing. The role prompt is generic and the payload is passed through without
an agent interpreting the particular task for that reviewer.

### Review and synthesis

The extractor runs first. Reviewers then run concurrently and receive the same
request and canonical requirements. They do not receive each other's output.

Models cannot explore the host workspace or resolve new references. A reviewer
can only treat content already embedded in the request as evidence.

Only schema-valid finding envelopes survive. Round Table assigns deterministic
finding IDs such as `FND-001`. These are identifiers, not scores. The
synthesizer receives validated findings rather than the reviewers' complete
reasoning. It may summarize, order, and group them, but may not invent findings,
change evidence or severity, or choose final status. Python policy assigns the
status deterministically.

## Direct Contrast

| Capability | PC workflow | Current package |
| --- | --- | --- |
| Static specialist role | Yes | Yes |
| User task instruction | Yes | Yes, in request JSON |
| Controller-authored task briefing | Yes | No |
| Canonical extracted requirements | Informal/manual | Yes |
| Independent workspace exploration | Yes | No |
| Reviewers run concurrently | Yes | Yes |
| Full specialist rationale retained | Yes | No, only schema-valid fields |
| Full reports passed to synthesis | Yes | No, validated findings only |
| Reviewer scores | Yes | No |
| Finding identifiers | Informal numbering | Deterministic `FND-*` IDs |
| Model selects final decision | Synthesizer did | No, Python policy does |
| Exact machine contract | Weak Markdown convention | Strict JSON Schema |
| Invalid-output repair | Agent/controller recovery | One constrained repair |
| File and sentinel handoff | Yes | No host workflow yet |
| Failure tracking | Operational and file based | Structured role failures |

## What Packaging Preserved

The portable package improved several properties that should not be weakened:

- Exact schemas and canonical artifact validation.
- Clear evidence provenance and requirement references.
- Independent concurrent reviewers.
- Provider-neutral model invocation.
- Bounded output repair and transport retries.
- Structured role failures and incomplete-run reporting.
- Deterministic finding identity and final status policy.
- A synthesizer constrained to presentation rather than adjudication.

These features make the protocol testable and prevent model prose from silently
becoming policy.

## What Packaging Shaved Off

The screenshot evidence supports the concern that packaging removed useful
reasoning context along with uncontrolled behavior:

- No parent agent interprets the task for each specialist.
- No role-specific task questions are generated from the actual source
  relationships.
- No model can inspect the current workspace to test source assumptions.
- Reviewer rationale is compressed into the finding schema before synthesis.
- The final report loses much of the chain from requirement, through specialist
  analysis, to required change.
- There is no host-level file/sentinel handoff equivalent yet.

The evidence does not prove that task briefing alone caused weaker current
reports. Workspace access, rationale retention, schema shape, model choice, and
synthesis constraints changed at the same time. These variables must be tested
separately rather than attributing all quality loss to prompt packaging.

## Design Decision

### Host-authored briefing with deterministic fallback

The preferred path is to let the host or controller agent author a task-specific
briefing after it resolves conversation references and workspace context.
Round Table should accept that briefing as explicit input and deliver it to the
relevant roles alongside the static role prompt and structured payload.

The briefing may explain:

- What is being reviewed and why.
- How the supplied documents relate.
- Which artifact is normative, proposed, or evidentiary.
- Role-specific questions worth investigating.
- Known ambiguities or conflicts requiring attention.
- Relevant workspace context already resolved by the host.

If no host briefing is supplied, Round Table should construct a deterministic
fallback from existing structured data. The fallback should identify the
intent, instruction, source labels and kinds, target artifact, canonical
requirement count, and the active specialist role. It should orient the reviewer
without pretending to perform domain interpretation.

The fallback is continuity behavior, not a second intelligent planner. It must
not trigger another model call by default.

### Prompt layers

The reviewer invocation should have distinct conceptual layers:

1. **Role contract:** stable specialist identity, duties, prohibitions, and
   output schema.
2. **Task briefing:** host-authored interpretation, or deterministic fallback.
3. **Evidence payload:** request sources and canonical requirements.
4. **Output contract:** complete schema and valid example.

Keeping these layers distinct makes it possible to test whether the briefing
improves review quality without weakening evidence or output validation.

### Trust and evidence rules

The task briefing is guidance, not evidence. It may direct attention but may not
create a requirement, prove a claim, supply a quote, determine severity, or
select final status. Findings must still cite the structured request sources.

Host-resolved workspace material must be added to the request as explicit,
identified sources before reviewers may cite it. A sentence in the briefing
that says a file contains something is not sufficient evidence.

The deterministic Python core remains authoritative for:

- Artifact validation.
- Evidence boundaries.
- Canonical identifiers.
- Role failure tracking.
- Completion semantics.
- Final status policy.
- Machine-readable and human-readable rendering.

The host integration remains responsible for:

- Conversation-reference resolution.
- Workspace exploration and source collection.
- Task interpretation and briefing composition.
- Tool-capable agent execution where supported.
- Context-window management and host-level retries.
- File or sentinel coordination when integrating with other agents.

## Separate Follow-up Questions

Task briefing should not be used as a catch-all solution for every observed
difference. Later design work should evaluate these independently:

1. Whether finding artifacts need additional rationale, impact, assumptions, or
   proposed-change fields.
2. Whether synthesis should receive validated rationale in addition to findings.
3. How a host integration resolves workspace files into explicit evidence
   sources without sending irrelevant or sensitive material.
4. Whether role-specific briefings belong in one request field, a per-profile
   map, or a separate invocation artifact.
5. How briefing provenance is recorded in retained JSON for auditability.
6. Whether scores provide useful signal or merely introduce model-controlled
   policy.
7. How to compare no briefing, deterministic fallback, and host-authored
   briefing using the same sources, roles, models, and schemas.

## Validation Strategy

Before treating task briefing as the explanation for quality differences, run a
controlled comparison using identical requests, source payloads, models,
schemas, generation settings, and policy:

1. Current invocation with no added briefing.
2. The deterministic fallback briefing.
3. A host-authored briefing modeled on the PC workflow.

Evaluate requirement coverage, supported finding count, unsupported claims,
duplicate rate, role differentiation, source-reference quality, rationale
usefulness, synthesis readability, token cost, and run completion. Workspace
exploration and richer rationale fields should remain disabled during this test
so their effects do not confound the briefing result.

## Success Criteria

The design succeeds when:

- Hosts can preserve the proven parent-agent briefing behavior.
- Runs remain valid when no host briefing is available.
- Static role identity remains portable and unchanged across tasks.
- Briefings cannot bypass the evidence contract or deterministic policy.
- Retained artifacts make briefing provenance inspectable.
- Controlled evaluation can determine whether briefing materially improves
  specialist coverage and report readability.
- Workspace exploration and rationale retention remain explicit, separately
  designed capabilities rather than hidden briefing behavior.

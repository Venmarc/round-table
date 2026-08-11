# Round Table

Round Table is a protocol-first framework for reviewing instructions, plans,
implementations, and other artifacts from multiple specialist perspectives.

## Status

Round Table provides a usable single-adapter MVP: portable profiles, validated
model artifacts, concurrent review orchestration, deterministic policy, and
Markdown output.

## Agent Agnosticism

Round Table targets compatibility at its data, profile, and adapter contracts.
It does not claim that one prompt or slash-command format runs unchanged in
every agent host.

## Intended Flow

1. A host resolves a natural-language instruction and referenced material.
2. An extractor creates a canonical requirements ledger.
3. Configured reviewers emit evidence-backed findings against that ledger.
4. Deterministic policy assigns status.
5. A renderer returns a prioritized Markdown report.

## Development

Requires Python 3.11 or newer.

```bash
python -m venv .venv
.venv/bin/pip install -e ".[dev]"
.venv/bin/python -m pytest
.venv/bin/python -m ruff check .
```

## Run A Review

```bash
export ROUND_TABLE_API_KEY="your-provider-key"
.venv/bin/round-table review \
  --config round-table.example.yaml \
  --request examples/audit/request.json
```

Replace the example base URL and every model ID with values offered by one
OpenAI-compatible provider. See [adapter configuration](docs/adapters.md).

## What Works

- One OpenAI-compatible endpoint per run.
- Portable extractor, reviewer, and synthesizer profiles.
- Validated JSON artifacts, deterministic status, partial failures, and Markdown.

## Deferred

OpenCode delegation, host-specific installation, provider fallback, per-profile
adapters, automatic context discovery, and automatic chunking are deferred.

## Design

See `docs/superpowers/specs/2026-08-10-round-table-design.md` for the approved
design and `docs/roadmap.md` for milestone boundaries.

The example configuration uses stable packaged profile names.

## Protocol Examples

See the [protocol boundary](docs/protocol.md), the
[consolidate request](examples/consolidate/request.json),
[plan review request](examples/plan-review/request.json), and
[audit request](examples/audit/request.json). Runtime settings are documented in
[`round-table.example.yaml`](round-table.example.yaml).

## License

MIT

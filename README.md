# Round Table

Round Table is a protocol-first framework for reviewing instructions, plans,
implementations, and other artifacts from multiple specialist perspectives.

## Status

Round Table is at the contract-design stage. This repository currently provides
the protocol and configuration foundation; model adapters and orchestration are
not implemented yet.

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

## Design

See `docs/superpowers/specs/2026-08-10-round-table-design.md` for the approved
design and `docs/roadmap.md` for milestone boundaries.

The example configuration can be loaded and validated now. Its profile paths
refer to files planned for the next milestone; profile execution is not yet
implemented.

## Protocol Examples

See the [protocol boundary](docs/protocol.md), the
[consolidate request](examples/consolidate/request.json),
[plan review request](examples/plan-review/request.json), and
[audit request](examples/audit/request.json). Runtime settings are documented in
[`round-table.example.yaml`](round-table.example.yaml).

## License

MIT

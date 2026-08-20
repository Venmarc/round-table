# Round Table

Round Table runs a structured review through one OpenAI-compatible provider
endpoint. An extractor creates canonical requirements, reviewers produce
evidence-backed findings, and an optional synthesizer organizes the final
report. Every role in a run must use a model exposed by that same endpoint.

The runtime is provider-neutral. Provider-specific configurations live under
[`examples/providers`](examples/providers) and do not change core behavior.

## Fresh Clone

Requires Python 3.11 or newer. On systems where `python` is unavailable, use
`python3` as shown:

```bash
git clone https://github.com/Venmarc/round-table
cd round-table
python3 -m venv .venv
.venv/bin/pip install -e ".[dev]"
.venv/bin/python -m pytest -q
```

Choose a complete provider configuration and set only its documented credential
environment variable. For the included NVIDIA Stepfun acceptance fixture:

```bash
export NVIDIA_API_KEY="your-provider-key"
.venv/bin/round-table review --config examples/providers/nvidia-stepfun.yaml --request examples/audit/request.json
```

The included NVIDIA fixture uses one endpoint with separate allowed models for
the roles: `minimaxai/minimax-m3` for extraction and
`z-ai/glm-5.2` for review and synthesis. NVIDIA model availability and quota
can change independently of this package; use the fixture's exact model IDs
and inspect the generated diagnostic artifact when a provider call fails.

The command writes `.round-table/results/RUN-AUDIT-001.md` and, when
`retain_json` is enabled, `.round-table/results/RUN-AUDIT-001.json`.

`round-table.example.yaml` is an intentionally invalid template. Replace its
example hostname, API-key environment name, and every
`replace-with-your-model` value before running it. Preflight rejects unchanged
placeholders before any provider call.

## Custom Requests

Copy the shape of [`examples/audit/request.json`](examples/audit/request.json)
and use a unique `RUN-...` request ID. Source `content` is sent to the configured
provider, so do not include private, regulated, or secret material unless that
provider and endpoint are approved to receive it. Credentials are read only
from the environment variable named by `api_key_env`; never put keys in YAML or
request JSON.

Each review performs multiple model calls: extraction, reviewers (concurrently),
and synthesis. A run can therefore take several minutes even when individual
calls are healthy. The CLI prints phase, retry, and repair progress to stderr.
If a shell displays `>`, it is waiting for a closing quote or continuation;
press `Ctrl-C` and re-enter the one-line command above.

## Reliability

Provider HTTP `400`, `401`, `403`, `404`, `410`, and `422` responses fail
immediately. Rate limits, selected server failures, network errors, and timeouts
use bounded retries according to `execution.retries`, with delays capped at
eight seconds. A numeric `Retry-After` header replaces that delay, also capped
at eight seconds.

Model output is accepted only when it matches the complete canonical JSON
schema. One surrounding Markdown JSON fence may be removed. Invalid output gets
one automatic repair request containing the schema and exact errors; an invalid
repair is rejected without field renaming or reshaping.

Failed reviews return exit code `2` but still write incomplete Markdown and JSON
diagnostic artifacts when the request and output destination are valid. Check
stderr and the reported artifact paths for the failed profile, phase, model,
attempt, and schema errors. Missing credentials, malformed URLs, placeholders,
and invalid configuration fail during preflight and do not create artifacts.

## Development

```bash
.venv/bin/python -m pytest -q
.venv/bin/python -m ruff check .
.venv/bin/python -m build
```

See [adapter configuration](docs/adapters.md), the
[protocol boundary](docs/protocol.md), and [roadmap](docs/roadmap.md).

## Scope

Round Table currently supports one adapter and one endpoint per run. Provider
fallback, per-profile adapters, automatic context discovery, and automatic
chunking remain outside this release.

## License

MIT

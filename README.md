# Round Table

Round Table runs a structured review through named OpenAI-compatible providers.
An extractor creates canonical requirements, reviewers produce evidence-backed
findings, and an optional synthesizer organizes the final report. Each profile
uses its own ordered provider/model routes and can fall back to the next route.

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

Provider HTTP `400`, `401`, `403`, and `422` responses fail immediately.
Rate limits, selected server failures, network errors, timeouts, `404`, and
`410` use bounded retries according to `execution.retries`, with delays capped
at eight seconds. Transport retries finish before route fallback. A numeric
`Retry-After` header replaces that delay, also capped at eight seconds.

Model output is accepted only when it matches the complete canonical JSON
schema. One surrounding Markdown JSON fence may be removed. Invalid output gets
one automatic repair request containing the schema and exact errors. Content
repair remains on the selected route. An invalid repair is rejected without
field renaming or reshaping.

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
[protocol boundary](docs/protocol.md), [product goals](docs/product-goals.md),
the [OpenCode integration](integrations/opencode/), and
[roadmap](docs/roadmap.md).

The OpenCode `round-table-review` skill requires an explicit configuration path
and keeps request artifacts under `.round-table/requests/`. Credentials remain
in the environment variable named by the selected configuration.

OpenCode also provides direct profile skills for [`detail-hawk`](integrations/opencode/round-table-detail-hawk/),
[`consistency-auditor`](integrations/opencode/round-table-consistency-auditor/),
and [`edge-case-devil`](integrations/opencode/round-table-edge-case-devil/).
These skills use the host model and return natural-language findings for
approved source material. A direct profile result is not a complete Round Table
review. Provider and endpoint approval is required before sending source
material. Never provide an API key in chat or store it in project files.

## Scope

Round Table supports named providers, ordered provider/model routes per profile,
and a separate concurrency limit for each provider. Automatic context discovery
and automatic chunking remain outside this release.

## License

MIT

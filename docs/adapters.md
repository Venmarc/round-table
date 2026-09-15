# OpenAI-Compatible Adapter

Round Table uses one adapter endpoint for an entire run. Configure an endpoint
that implements `POST <base_url>/chat/completions` with an OpenAI-compatible
request and response shape.

`base_url` is the endpoint prefix. `api_key_env` names the environment variable
containing the credential; the credential itself must not appear in
configuration. All extractor, reviewer, and synthesizer model IDs must be
available from this one endpoint.

```yaml
adapter:
  type: openai-compatible
  settings:
    base_url: https://api.your-provider.example/v1
    api_key_env: YOUR_PROVIDER_API_KEY
```

`round-table.example.yaml` is a template and intentionally fails preflight until
its placeholders are replaced. Complete provider fixtures are kept separately
under `examples/providers/`; they demonstrate availability observed during
acceptance, not a permanent availability or quota promise.

## Generation

Each profile may provide OpenAI-compatible generation parameters such as
`temperature`. A profile cannot override the transport-owned `model` or
`messages` fields through `generation`.

## Retries

`execution.retries` is the number of additional transport attempts. HTTP `429`,
`500`, `502`, `503`, and `504`, network failures, and timeouts retry while
attempts remain. HTTP `400`, `401`, `403`, `404`, `410`, and `422` fail
immediately. Delays are 1, 2, then 4 seconds and are capped at 8 seconds. A
numeric `Retry-After` header replaces the calculated delay and is also capped at
8 seconds.

Transport retries do not repair content. After a delivered response fails JSON
parsing or strict schema validation, Round Table makes at most one separate
repair call. Provider response bodies, authorization headers, and API keys are
not written to progress diagnostics.

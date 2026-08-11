# OpenAI-Compatible Adapter

Round Table uses one adapter endpoint for an entire run. Configure an endpoint
that implements `POST <base_url>/chat/completions` with an OpenAI-compatible
request and response shape.

`base_url` is the endpoint prefix. `api_key_env` names the environment variable
containing the credential; credentials are never read from configuration files.
Timeout and provider errors are retried according to `execution.retries`.
Malformed provider responses and schema-invalid model output are not retried.

All configured role model IDs must be available from the same endpoint.

| Role | Recommended family | Alternative |
| --- | --- | --- |
| Detail Hawk | DeepSeek V4 Flash | DeepSeek V4 Pro |
| Consistency Auditor | GLM 5.2 | MiniMax M3 |
| Edge-Case Devil | MiniMax M3 | GLM 5.2 |
| Synthesizer | MiMo v2.5 | DeepSeek V4 Flash |

These are non-normative family recommendations, not availability or quota
promises. Use one coherent lineup offered by your chosen compatible endpoint.

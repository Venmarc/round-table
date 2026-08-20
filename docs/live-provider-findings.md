# Live Provider Findings

Tested from a fresh-user workflow on 2026-08-20 using the README command,
`examples/audit/request.json`, and the NVIDIA OpenAI-compatible endpoint.
Credentials were loaded from the documented environment variable and were not
written to configuration, logs, or artifacts.

## Initial Failure

The first fresh-user attempt failed during preflight:

```text
environment variable OPENCODE_GO_API_KEY is not set
```

The README instructed users to export `NVIDIA_API_KEY`, while the working tree's
provider fixture had been changed to the OpenCode Go endpoint and credential
name. The fixture was restored to NVIDIA:

```yaml
base_url: https://integrate.api.nvidia.com/v1
api_key_env: NVIDIA_API_KEY
```

## Model Tests

All tests used the same NVIDIA endpoint, request, concurrency, retry, and
strictness settings. Prohibited frontier models and DeepSeek V4 Flash were not
used.

| Configuration | Result | Evidence |
| --- | --- | --- |
| `stepfun-ai/step-3.7-flash` for every role | Failed | Extraction completed once, but the required consistency reviewer timed out after retry; a later run also timed out during extraction. |
| `stepfun-ai/step-3.7-flash` extractor, `z-ai/glm-5.2` reviewer, `minimaxai/minimax-m3` edge reviewer | Failed | Extraction timed out on the first separated-model attempt. |
| `z-ai/glm-5.2` extractor, `z-ai/glm-5.2` reviewer, `minimaxai/minimax-m3` edge reviewer | Failed | Extraction timed out. |
| `minimaxai/minimax-m3` extractor, `z-ai/glm-5.2` reviewer, `minimaxai/minimax-m3` edge reviewer | Passed for the audit request | Extraction, requested reviewer, and synthesis completed; artifact was complete with no role failures. |
| Same separated configuration with both reviewers requested concurrently | Passed on verification rerun | Exit code `0`, `complete=true`, `role_failures=0`; both reviewers and synthesis completed. |

One concurrent attempt received HTTP `429 Too Many Requests` for
`z-ai/glm-5.2` while the other reviewer and synthesis completed. The adapter
preserved that provider diagnostic in the incomplete artifact. The immediate
verification rerun completed successfully, confirming this was transient rate
limiting rather than a deterministic orchestration or schema failure.

## Root Cause And Workaround

The single-model hypothesis was directionally correct, but the decisive issue
was model/provider latency and transient quota behavior, not simply the number
of source files. The required extraction and reviewer calls can have different
prompt sizes and output demands, so one model timing out in one phase does not
predict the behavior of another model in that phase.

The working configuration assigns `minimaxai/minimax-m3` to extraction and
`z-ai/glm-5.2` to review and synthesis. It keeps the one-endpoint contract
intact while avoiding the unreliable single-model assignment.

## Final Verification

The successful full request run reported:

```text
exit=0
status=insufficient_context complete=True failures=0 findings=4
```

`insufficient_context` is the expected review conclusion for the sample
request, which states a rollback requirement but supplies no rollback evidence.
It does not indicate a failed model run.

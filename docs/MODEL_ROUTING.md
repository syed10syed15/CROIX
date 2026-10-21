# Providers and task routing — 3.3

The LLM is a component inside XENO. The evidence ledger, learner state, graph, verifier and action constraints are owned by backend services.

| Task | Preferred route with `LLM_PROVIDER=router` | Fallback |
|---|---|---|
| Pedagogical content and bounded candidate advice | Groq `openai/gpt-oss-120b` | Gemini structured content |
| Intent, target and evidence proposals; diagnostic-generation schema | Groq `qwen/qwen3.8-27b` | Groq GPT-OSS, then Gemini |
| Unstructured reasoning / instruction compatibility calls | Groq GPT-OSS | Gemini chat |
| Image, audio and PDF normalization | Gemini `gemini-3.8-flash` | Return 503 if unavailable; no automatic scoring |
| Exact math and generated-answer verification | Restricted deterministic SymPy service | Abstain; do not trust a model's confidence |

All three Gemini configuration roles use the user's requested `gemini-3.8-flash`. These are configurable identifiers, not a claim of current public/account availability. No live provider execution was possible for this release because no credentials were present. Historical user-reported passes do not substitute for testing this code with that account.

OpenAI API access is **optional**. It is added only if a backend key is configured. An explicitly selected provider (`groq`, `gemini`, `openai`, `xeno_local`) is prioritized. `router` preserves role specialization. A router with no configured provider raises a clear service failure; it does not silently become mock.

## Cost and failure handling

Deterministic intent/verification/planning and parameter generation avoid model calls when sufficient. Structured extraction is skipped for already handled work and context-only actions. Existing session modes are sticky without repeated model classification. The optional reasoning advisor runs only for close, safe alternatives with stored evidence; it can be disabled with `PLANNER_ADVISOR_ENABLED=false` and has a 12-second default deadline.

Providers retry only transient HTTP 408/429/5xx or transport conditions within bounded attempts. Retry-After delays are capped. Invalid structured output is schema-validated and routed to a fallback. Authentication/bad-request failures do not waste adapter retries. Text and structured calls have 65-second per-route-call and 100-second overall default bounds; Gemini's 60-second timeout is no longer truncated by the old 35-second outer limit. The remainder of an overall route deadline can still shorten a fallback call.

Generation, usage and route metadata include provider/model and safe failure types. Duplicate identical routes are removed. Direct streaming falls back only before any bytes are emitted. Chat SSE deliberately waits for transaction commit and then sends the saved response. If all required generation routes fail, HTTP 503 rolls back the whole turn and the client can retry the same request ID.

The configured monthly budget is informational, not an enforced billing cap. Token usage is recorded where available; known-price estimates are partial assumptions rather than invoices. Use account-level limits and observability before deployment. There is no general response cache, distributed inference queue, full circuit breaker or production cost optimization benchmark in this release.

## Files to inspect in VS Code

- `apps/api/app/ai/providers/base.py`: provider interface and generation/route metadata.
- `apps/api/app/ai/providers/mock.py`: deterministic offline fixtures.
- `apps/api/app/ai/providers/groq.py`, `gemini.py`, `retry.py`: real adapters and transient retries.
- `apps/api/app/ai/model_router.py`: task profiles, route ordering, schema validation and deadlines.
- `apps/api/app/planning/advisor.py`, `content.py`: constrained pedagogical calls.
- `apps/api/app/diagnostics/generation.py`: checked problem proposals.
- `apps/api/app/config.py`: backend settings.
- `scripts/live_provider_smoke.py`: explicit live checks.

## Local XENO / QLoRA

`ai/providers/xeno_local.py` remains compatible with an OpenAI-style HTTP serving endpoint. This API format does not require an OpenAI account. Local-model activation requires the existing adapter registry, artifact hashes, saved evaluated predictions and review gate. The Qwen2.5-Math-7B-Instruct / QLoRA configuration and grouped-data tooling remain in `ml/`. No training, weights, new model benchmark or GPU serving has been performed. A CPU-only laptop can use the remote providers without this optional infrastructure.

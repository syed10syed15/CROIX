# Mock and real providers — Windows guide

Always start the backend and smoke script from the **project root**. Settings read the root `.env` in that working directory. `apps/api/.env.example` is a compatibility template for users who deliberately run from that directory; do not maintain two conflicting configurations.

## What the mock does

Open **`apps/api/app/ai/providers/mock.py`** in VS Code. `MockProvider.generate_text` selects a short fixture by mode. `generate_structured` returns conservative schema fixtures (no accepted evidence); its teaching-content response is generic. Streaming yields fixture words. Multimodal returns a label saying that no content was interpreted. It makes **no API calls** and has no model weights.

The real database, planner, parameter generator, verifier, evidence rules, authentication and UI still run with mock language. This makes software tests repeatable. A working mock conversation cannot establish the quality of arbitrary explanations, OCR, structured extraction by real models or student learning.

## Connect the real models

From the new extracted root in PowerShell:

```powershell
Copy-Item .env.example .env
notepad .env
```

Only run the copy on first setup; it would replace an existing local configuration. Enter your keys privately into these backend fields:

```dotenv
LLM_PROVIDER=router
GROQ_API_KEY=
GEMINI_API_KEY=
OPENAI_API_KEY=
GROQ_REASONING_MODEL=openai/gpt-oss-120b
GROQ_STRUCTURED_MODEL=qwen/qwen3.8-27b
GEMINI_CHAT_MODEL=gemini-3.8-flash
GEMINI_CLASSIFIER_MODEL=gemini-3.8-flash
GEMINI_MULTIMODAL_MODEL=gemini-3.8-flash
GEMINI_TIMEOUT_SECONDS=60
GEMINI_THINKING_LEVEL=low
MODEL_CALL_TIMEOUT_SECONDS=65
MODEL_ROUTE_TIMEOUT_SECONDS=100
```

The empty key values above are placeholders. Set Groq and Gemini to your account's credentials; leave OpenAI empty. Keep frontend API keys absent. Restart the backend after editing settings; the configuration object is cached per process. Provider access/model IDs are account configuration and are not inferred from successful software tests.

## Explicit live smoke

```powershell
.\.venv\Scripts\python.exe scripts/live_provider_smoke.py --run-live --output artifacts/live-provider-smoke.json
```

The `--run-live` flag is mandatory. This command uses your provider quota. It does not send learner records: it uses tiny fixed arithmetic and image fixtures.

### Gemini 3.8 Flash reliability note

Gemini 3.8 Flash uses thinking by default. XENO sets `GEMINI_THINKING_LEVEL=low` for its fallback, structured, and multimodal adapter and gives the response a larger output budget. This avoids a failure mode where a small `maxOutputTokens` limit can be consumed by thought tokens before visible text is emitted. The setting can be raised to `medium` or `high` after validation if you deliberately prefer more Gemini reasoning latency.

If the live smoke still fails, read the sanitized `error` field in `artifacts/live-provider-smoke.json`:

- `HTTP 401` / `HTTP 403`: key or project authorization problem;
- `HTTP 429 (RESOURCE_EXHAUSTED)`: quota/rate-limit problem; wait, reduce calls, or inspect Google AI Studio usage;
- `HTTP 400`: request/model/project precondition problem;
- `timeout`: local network/provider latency problem.

The report never prints API keys or request headers.

| Check | What a pass means |
|---|---|
| Groq reasoning | Direct configured reasoning adapter returns an independently checked arithmetic answer |
| Groq structured | Direct configured structured adapter satisfies schema and correct fixture answer |
| Groq streaming | Direct configured reasoning model yields a valid checked streamed answer |
| Gemini multimodal | The configured multimodal endpoint accepts a tiny image and returns text; **not OCR accuracy** |
| Cross-provider fallback | Injected Groq failure reaches real Gemini and returns the checked answer |

No missing key is counted as a pass. Reports include actual provider/model and safe error types; they never print key values. Use `LLM_PROVIDER=router` for this harness. A failed smoke is a configuration/provider/correctness failure requiring investigation, not a reason to label fallback or mock output as Groq success.

The current packaged report has `all_passed=false` and `not_run_missing_key` for all five checks. Your earlier reported live result is historical; this upgrade has not been independently checked against live services. Ordinary pytest tests force empty credentials and fakes. Real model accuracy, tutoring quality, handwriting recognition, latency under load and learning efficacy require separate evaluated datasets/trials.

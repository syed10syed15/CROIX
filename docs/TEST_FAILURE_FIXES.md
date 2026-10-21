# XENO v3.3 terminal-test fixes

This patch addresses the two backend failures observed in a Windows full-suite run and improves diagnosis of the two failed Gemini live-smoke checks.

## 1. Intermittent generated-probe / Curious verification failures

The failing assertions were not reproducible when the same cases were run in isolation: the deterministic addition probe (`7+7 -> 14`) verifies correctly, and the same Curious-mode distributive turn later reported `exact_repeated_group_identity` as verified. Both paths call the isolated SymPy verifier, which launches a fresh Python worker for every check.

The verifier previously enforced a hard five-second parent wall deadline on every platform. On Windows, process creation can occasionally exceed that deadline during a long test run (especially under Defender/OneDrive activity), turning valid mathematics into a `timeout` result.

The verifier remains isolated and bounded, but now uses a ten-second ceiling on Windows and the existing five-second ceiling on Unix-like systems. Explicitly smaller caller timeouts still win. This is a reliability fix, not a relaxation of mathematical grading rules.

## 2. Gemini 3.8 Flash empty/failing responses

Gemini 3.x models think by default and thought tokens count against `maxOutputTokens`. The previous adapter used small limits (700-1200 tokens) without setting a thinking level. Under some requests that can produce a truncated or empty visible response.

The Gemini adapter now:

- sets a configurable `GEMINI_THINKING_LEVEL` (default `low`) for Gemini 3.x;
- uses a 2048-token output ceiling for text, structured, streaming, and multimodal calls;
- preserves the existing bounded retries/timeouts;
- reports sanitized HTTP status categories in live-smoke failures;
- uses a small readable image fixture instead of a 1x1 blank pixel for the multimodal connectivity smoke.

If Gemini still returns `HTTP 429 (RESOURCE_EXHAUSTED)`, that is an account quota/rate-limit condition rather than a software-test failure. If it returns `HTTP 401/403`, replace/check the Gemini API key/project access.

## Re-run on Windows

```powershell
.\.venv\Scripts\python.exe -m pytest -q tests/backend
.\.venv\Scripts\python.exe -m pytest -q tests/backend/test_planning_contracts_v33.py tests/backend/test_acceptance_v33.py
npm --prefix apps/web test
npm --prefix apps/web run lint
npm --prefix apps/web run build
.\.venv\Scripts\python.exe scripts/run_system_benchmarks.py
.\.venv\Scripts\python.exe scripts/run_planner_benchmarks.py
.\.venv\Scripts\python.exe scripts/run_benchmark.py --data benchmarks/xeno_math_v2.jsonl --output artifacts/legacy-verifier.json --fail-on-regression
.\.venv\Scripts\python.exe scripts/run_proof_benchmark.py
.\.venv\Scripts\python.exe scripts/smoke_local.py
.\.venv\Scripts\python.exe scripts/live_provider_smoke.py --run-live --output artifacts/live-provider-smoke.json
```

The ordinary pytest suite forces mock/empty provider credentials; the final command is the only command above that intentionally consumes live provider quota.

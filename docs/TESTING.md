> Historical reference. Current CROIX 4.4 candidate status is in the root `TEST_REPORT.md`, `KNOWN_LIMITATIONS.md` and `docs/ACCEPTANCE_MATRIX_V44.md`.

# Executed validation — XENO 3.3 final release

These results were executed in this recovery session on 15 September 2026, using the recovered v3.3 workspace. The reported historical 162 backend / 12 frontend / 41 scenarios / 9 HTTP figures were not reused as current results. Before these final safeguards, this recovered workspace independently passed 165 backend tests; that run is labeled `artifacts/recovery-baseline-tests.txt`.

The final application was tested with Python 3.12.14, Node 24.19.0 and npm 11.9.0 on Linux. Existing declared dependencies were available. Windows PowerShell commands are supplied, but Windows itself was not executed here.

## Actual final results

| Gate | Result | Scope |
|---|---|---|
| Complete backend | **204 collected, 204 passed, 0 failed, 0 errors, 0 skipped; 113.28 s** | Real API/DB/estimator/planner/verifier code; offline providers |
| Dedicated grading safeguard module | **39 passed**, included in the 204 | Task completion, provenance, assistance, correction, transfer, invalid evidence, independent items, one-observation uncertainty, restarted persistence |
| Mode/adversarial/exhaustion/cross-session module | **6 passed**, included in the 204 | Curious, Exam, Rescue, adversarial expertise, exhausted bank and saved-evidence report |
| Frontend unit/component tests | **12 collected, 12 passed, 0 failed, 0 skipped; 3.33 s** | 2 files in jsdom; unknown progress, goal/focus/Why, session reset, retry and confirmed upload |
| Frontend lint | **Passed; 0 lint errors/warnings** | Configured ESLint JavaScript/JSX correctness rules |
| Frontend production build | **Passed; 4.42 s** | Vite production compilation; 1,936 modules |
| Synthetic subsystem benchmark | **29/29 passed** | Verification, graph, evidence, estimation, memory, forgetting, misconceptions, teaching policy and review |
| Synthetic planner benchmark | **12/12 passed** | Real turn service with fresh synthetic SQLite learner per case |
| Combined synthetic scenarios | **41/41 passed in this run** | Software cases; no live model predictions or students |
| Retained verifier regression benchmark | **140 items; 100% reference acceptance and known-wrong rejection** | Not model accuracy or proof that arbitrary mathematics is supported |
| Derivation benchmark | **6/6 passed** | Expected valid/invalid outcomes within bounded SymPy derivation scope |
| Real API + Vite HTTP checks | **14/14 passed** | Actual child processes, temporary synthetic database, real HTTP requests |
| SQLite migration / persistence | **Passed inside backend suite** | Fresh/populated/unversioned migration, backup, retained accepted evidence, foreign keys; file-backed engine close/reopen without chat replay |
| Provider routing/fallback | **Passed with fakes/mocked HTTP inside backend suite** | Role specialization, 429, timeout, invalid output, cross-provider fallback and streaming semantics |
| Training pipeline dry run | **DRY_RUN_OK** | Existing configuration, message format and disjoint split groups; no training/inference |
| Configuration files | **4 YAML files parsed; 5 wiring assertions passed** | Compose, Render and CI source checks; no deployment |
| Live Groq reasoning / structured / streaming | **UNRUN — credentials unavailable** | Live harness explicitly invoked; all three report `not_run_missing_key` |
| Live Gemini multimodal / fallback | **UNRUN — credentials unavailable** | Same harness; both report `not_run_missing_key` |

The live harness returned exit code 2 because five credentials-dependent checks were unrun. Zero live-provider passes are claimed. Missing keys are not converted to mocked live successes. One Starlette/AnyIO deprecation warning remains in backend output; React Router future notices and an environment npm proxy-setting notice are non-failing tooling warnings.

## Exact commands executed here

Working directory was the recovered `Xeno-Math-Multi-Engine-v3.3-Planner` source; the final clean folder is named `Xeno-Math-Multi-Engine-v3.3`. Output logs were redirected to `../v33-final-validation/` and selected final reports copied into `artifacts/`.

```bash
../xeno-env/bin/python -m pytest -q tests/backend --junitxml=../v33-final-validation/backend.xml
npm --prefix apps/web test
npm --prefix apps/web run lint
npm --prefix apps/web run build
../xeno-env/bin/python scripts/run_system_benchmarks.py --output ../v33-final-validation/system-benchmarks.json
../xeno-env/bin/python scripts/run_planner_benchmarks.py --output ../v33-final-validation/planner-benchmarks.json
../xeno-env/bin/python scripts/run_benchmark.py --data benchmarks/xeno_math_v2.jsonl --output ../v33-final-validation/legacy-verifier.json --fail-on-regression
../xeno-env/bin/python scripts/run_proof_benchmark.py
../xeno-env/bin/python scripts/smoke_local.py --output ../v33-final-validation/runtime-smoke.json
../xeno-env/bin/python ml/scripts/train_sft.py --config ml/configs/xeno_math_qlora.yaml --dry-run
LLM_PROVIDER=router ../xeno-env/bin/python scripts/live_provider_smoke.py --run-live --output ../v33-final-validation/live-provider-smoke.json
```

`artifacts/backend.xml` preserves all test identities and per-case times. `artifacts/release-verification.json` records commands, counts and limitations; individual JSON benchmark/HTTP/live reports preserve each check. Historical input reports under `docs/audit*`, `artifacts/historical-v3.2` and `benchmarks/*latest*` do not describe this execution.

## Reproduce on Windows PowerShell

Install first using the root README, then run from the final extracted root:

```powershell
.\.venv\Scripts\python.exe -m pytest -q tests/backend --junitxml=artifacts/backend.xml
.\.venv\Scripts\python.exe -m pytest -q tests/backend/test_grading_safeguards_v33.py tests/backend/test_acceptance_v33.py
npm --prefix apps/web test
npm --prefix apps/web run lint
npm --prefix apps/web run build
.\.venv\Scripts\python.exe scripts/run_system_benchmarks.py
.\.venv\Scripts\python.exe scripts/run_planner_benchmarks.py
.\.venv\Scripts\python.exe scripts/run_benchmark.py --data benchmarks/xeno_math_v2.jsonl --output artifacts/legacy-verifier.json --fail-on-regression
.\.venv\Scripts\python.exe scripts/run_proof_benchmark.py
.\.venv\Scripts\python.exe scripts/smoke_local.py
```

The ordinary tests explicitly use offline providers, temporary synthetic users and databases. The HTTP script starts and stops its own API (8132) and Vite (5132); keep those ports free. Unit/component tests do not perform full browser layout or accessibility verification.

For a deliberately live check with your backend keys and `LLM_PROVIDER=router` in the root `.env`:

```powershell
.\.venv\Scripts\python.exe scripts/live_provider_smoke.py --run-live --output artifacts/live-provider-smoke.json
```

## Failures found and fixed while finalizing recovery

The first new safeguard tests failed on problem echoes, unsolved equations, unverified generated-record acceptance and full restatements bypassing hint assistance. Those paths were fixed rather than suppressing assertions. Additional cases reject invalid confidence/assistance/difficulty, ensure unknown concepts stay rejected and keep supported correction separate from independent performance.

A further regression test reproduced a correct free-text quadratic root set being recorded as negative; root alternatives are now checked as one solution set. The new compact observability field initially assumed every verification was a dictionary; curated items use a legacy string marker, so that compatibility path was corrected. The full suite was rerun after these changes and produced the final 204-pass result above. The HTTP and planner benchmarks were also rerun after the final application changes.

## Explicitly unrun and unestablished

No current live provider/model benchmark, real-student experiment, trained adapter inference, new GPU training, dependency vulnerability scan, Docker/PostgreSQL/Redis/email deployment, hosted CI execution, production load test, restore drill, native Windows test or full browser visual/accessibility audit was performed. Automatic approval previously rejected the external npm dependency audit because it would submit dependency metadata to a public registry; it was not bypassed.

No new instrumented coverage percentage is claimed. The tests establish the stated software behaviors on synthetic examples, not general understanding, calibrated mastery probabilities, optimal pedagogy, long-term retention gains, AGI or readiness for unsupervised high-stakes educational deployment. See `IMPLEMENTATION_STATUS.md` for the evidence still required.

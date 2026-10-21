# XENO 3.3 — changes from the supplied v3.2

The original input is preserved. The new release has its own ZIP and top-level folder. The complete pre-change source inventory and exact failure reproduction are in `docs/audit-v33/`.

## Why the old Curious turn failed

The initial Curious phase returned a redundant self-assessment even when the learner already asked a specific why question. On the next turn, a generic recommendation could rank historical multiplication evidence above the distribution goal. With the only multiplication item used, `select_question` returned a conceptual sentinel; the mode engine converted it into a static `coverage_limit` response. Static replies bypassed generation, so the reasoning model could not recover. In the controlled reproduction the goal was still locked to distribution: the *focus*, rather than the stored goal, had drifted. Prior historical evidence was necessary to reproduce the exact multiplication selection; a fresh learner instead received an unhelpful distribution drill.

## Architectural upgrade

- The three engine entry points now share a typed, evidence-constrained planner and executor. Action, alternatives, focus, target, confidence scope, rationale and inputs are stored.
- Explicit conceptual need can trigger teaching without waiting for mastery evidence. Self-report is persisted separately and never earns mastery.
- Curated exhaustion now goes through parameter/model generation, independent mathematical verification, provenance and an actual attempt. Unsupported generation continues teaching without scoring.
- Narrow concrete mathematical assertions and repeated-group explanations can earn scoped evidence; correction, hints, transfer and recall are distinguished. Wrong intermediate work cannot be hidden by a correct endpoint.
- Exam gains a contrast diagnostic, demonstrated-gap prioritization, reported-time policy and retest. Rescue gains a nearby foundation check and box-to-symbol bridge. Curious honors why and fresh challenges.
- New migration `c33planner01` adds context and generated-probe tables without discarding accepted v3.2 evidence.
- Groq/Gemini role specialization, local-model adapter and optional OpenAI compatibility remain. Gemini timeout, thought filtering, transient retry handling and model metadata are strengthened. Live smoke now calls each named provider directly and checks actual fallback.
- The existing UI gains a learning-plan panel; goal and focus remain separate, minutes can be supplied, transcription confirmation has provenance, and saved Why metadata survives history reload.
- New adversarial, acceptance, subsystem and frontend tests plus planner benchmarks extend the baseline gates. No learner or model efficacy result is invented.

## Major changed files

The recovered v3.3 checkpoint was the baseline for finalization; it was not replaced with v3.2. Finalization closes task-completion loopholes, verifies stored generated-probe provenance at grading time, preserves assistance/corrective/transfer dimensions, rejects invalid evidence inputs, prevents duplicate formatted examples from inflating independence, and handles multiple quadratic roots in free text. It adds focused grading/persistence tests, a real ESLint configuration, richer HTTP assertions and a clean-package verification script. The checkpoint remains unchanged.

| Area | Files |
|---|---|
| Planning | `apps/api/app/planning/{contracts,context,planner,advisor,executor,content}.py` |
| Generation / verification | `apps/api/app/diagnostics/generation.py`, `provenance.py`, `evaluator.py`, `question_bank.py`, `math/verifier.py` |
| Evidence / state | `apps/api/app/learner/demonstrations.py`, `evidence_engine.py`, `estimator.py`, `policy.py` |
| Turn / modes | `apps/api/app/ai/pipelines/learning.py`, `app/modes/*`, `app/routing/*` |
| Providers | `app/ai/model_router.py`, `app/ai/providers/{base,groq,gemini,retry}.py`, `app/config.py` |
| Persistence / API | `app/models.py`, `app/schemas.py`, `app/main.py`, migration `c33planner01_context_and_generated_probes.py`, `scripts/migrate_sqlite.py` |
| Observability | `app/observability/turns.py`, `history.py` |
| Frontend | `apps/web/src/pages/LearnPage.jsx`, `components/learning/LearningIntelligence.jsx`, `SessionRail.jsx`, frontend tests |
| Evaluation | `tests/backend/test_*_v33.py`, `scripts/run_planner_benchmarks.py`, `scripts/live_provider_smoke.py`, `scripts/smoke_local.py`, `scripts/package_release.py`, `benchmarks/planner_cases_v1.json`, CI |
| Documentation / configuration | Root/API `.env.example`, README, current architecture/modes/providers/API/operations/status/testing guides |

Paths abbreviated as `app/` are beneath `apps/api/`. Exact changed/new file hashes are in `docs/audit-v33/release-delta.json`.

Working auth, account/privacy gates, existing curriculum and curated bank, math/proof tools, progress/history, local-model/training scaffolding and maintenance are retained. Legacy reports are kept as historical evidence. No public deployment, new foundation-model training or real learner validation was performed.

## Post-release terminal validation fixes

A Windows full-suite run exposed two intermittent verifier failures and two Gemini live-smoke failures. The verifier now keeps the same subprocess isolation but uses a bounded 10-second Windows wall-clock ceiling (5 seconds remains the Unix default), avoiding false negatives caused by slow process startup under long test runs. Gemini 3.x calls now default to low thinking with a larger response ceiling so thought tokens do not consume the entire visible-output budget; live-smoke failures also expose sanitized HTTP status categories and use a readable image fixture. See `docs/TEST_FAILURE_FIXES.md`.

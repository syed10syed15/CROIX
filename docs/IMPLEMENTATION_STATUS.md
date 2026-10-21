> Historical reference. Current CROIX 4.4 candidate status is in the root `TEST_REPORT.md`, `KNOWN_LIMITATIONS.md` and `docs/ACCEPTANCE_MATRIX_V44.md`.

# Implementation status and completion evidence — 3.3

**XENO has not achieved its long-term educational objective.** This release implements and tests an evidence-driven adaptive-learning architecture. It is not AGI, a calibrated mastery instrument or an intervention policy proven optimal for students. No real learner participated in validation.

| Subsystem | Implemented and integrated | Remaining limitation / completion evidence |
|---|---|---|
| Intent and goal | Structured target routing; bounded English context interpretation; target/focus/gap separation | General multilingual/ambiguous intent requires labeled intent tests and measured extraction performance |
| Planner | Typed state, candidates/actions, explicit priorities, uncertainty/resources, optional bounded model ranking, persisted rationale | Utilities and rule-confidence are uncalibrated; some enum actions are extension vocabulary. Need educator-labeled policy comparisons and learner outcome experiments |
| Self-report | Separate persistent context with source identity; no mastery updates | Long-term learner preferences and context summarization are not fully modeled; validate inference under adversarial/negated language |
| Evidence | Owned source/attempt, exact checks, quote provenance, deduplication, supported free-text math and anchored steps | Narrow algebra/repeated-group rubrics; arbitrary conceptual prose may remain ungraded. Need educator labels, abstention/false-positive metrics and inter-rater agreement |
| Learner model | Nullable observed performance, uncertainty, positive/negative observations, quality dimensions, independent items, assistance, difficulty and trend | No calibrated mastery probability or validated thresholds. Evaluate future-attempt prediction and subgroup calibration on held-out learners |
| Concept graph | Preserved versioned 207 nodes/385 edges, DAG/identity/direction checks and rationales | Not educator-certified; assess each edge, alternate paths and whether a skill is actually required by an item |
| Diagnosis | Current verified errors and explicit assessed subskills can justify a possible gap; unknown prerequisites stay unknown | A pattern is not proof of cognitive cause. Need discriminating follow-up probes and labeled diagnostic sequences |
| Misconceptions | First-term-only distribution signature; retained authored patterns; evidence-linked suspected/supported/contested/resolved states | Limited signatures; one error is a hypothesis. Validate recurrence, repair and resolution on varied learner work |
| Dynamic probes | Curated bank, 16 supported generation contracts, parameter families, bounded model proposal, independent verifier, provenance and deduplication | Limited representation diversity, finite parameter ranges and no calibrated item difficulty. No arbitrary generated problem may be graded without an approved contract |
| Bank exhaustion | Verified fresh item or productive ungraded teaching; no active `coverage_limit` dead end | All-provider outage can still cause a retriable 503. Unsupported concepts cannot obtain strong automated evidence from unverified prose |
| Curious | Honors why; checked repeated-group instruction; explanation/correction/transfer path | General conceptual tutoring content quality requires real-model and educator review |
| Exam | Short linear-equation contrast scan, demonstrated-gap revision, stated minutes, focused repair and fresh retest | Not a general syllabus coverage optimizer; minutes are reported constraints, not a timer or fitted duration estimate |
| Rescue | Small boundary checks, preservation of arithmetic evidence, box-to-symbol bridge and inverse-operation guidance | Explicit bridge is basic linear algebra; broader nearest-foundation search and cognitive-load measurement remain open |
| Memory and persistence | Evidence/context/snapshots/decisions/probes/outcomes/reviews across sessions; Why survives history reload | Full-history replay and large traces need scale/storage optimization; no vector memory or inferred personality claims |
| Forgetting and review | Evidence aging widens uncertainty; due reviews and delayed unaided checks; no invented failure evidence | No personalized fitted forgetting curve; need longitudinal retention data and schedule comparison |
| Learning measurement | Linked pre/intervention/post checks, correction assistance, immediate versus delayed outcomes | No causal learning-gain estimate, randomized baseline, validated transfer standard or proven long-term benefit |
| Mathematical verification | Restricted parser; disposable resource-bounded workers; exact supported domains; generated source/answer separation | General proofs, geometry, unrestricted domains and rounded-answer rubrics remain incomplete; Unix memory caps do not apply on Windows |
| Generated instruction | Typed content contract; supported identities/derivation steps checked; rejected content suppressed | Not every prose equation/claim or pedagogical assertion is verified. The first proof premise is assumed unless anchored; no general proof certificate |
| Groq / Gemini / fallback | Role routing, configurable requested models, retries/timeouts, schemas, Gemini thought filtering and route metadata | Mocked contract tests passed. All five current live checks are **not run: missing credentials**. Need exact-account smoke and held-out model evaluation |
| Multimodal | Gemini adapter, upload validation, owned transcription draft, explicit confirmation into normal evidence path | Mocked routing/confirmation checked; current live OCR/handwriting/diagram/document accuracy not evaluated |
| Custom XENO model | Preserved Qwen2.5-Math/QLoRA tooling, local serving adapter, hash/review/evaluation activation gates | No new training, weights, saved model predictions or hardware benchmark; CPU-only local 7B serving not promised |
| Observability / cost | Safe structured execution logs, model/fallback/verification/action/evidence/latency, usage records and bounded calls | No production observability/load benchmark; monthly budget not enforced, pricing partial, general response cache/circuit breaker absent |
| Frontend | Existing visual identity; goal/focus/action/uncertainty/minutes; persisted Why; retry and confirmed-upload identity | DOM tests/build and actual HTTP smoke pass. Full visual/browser accessibility and mobile review remain open |
| Security | Ownership, account cascades, invalid token rejection, rate limits, bounded math/upload input, backend-only keys, training consent/review | No penetration test or vulnerability-free certification. External dependency audit was previously rejected and was not bypassed |
| Production reliability | Atomic receipts/rollback, optimistic versions, SQLite backups and migration tests, readiness, production settings, maintenance | Live PostgreSQL/Redis/Docker/email, load/concurrency, restore drills and public deployment remain unrun |

## Remaining placeholder or disconnected components

The complete audit remains in `audit/` and `audit-v33/`. The mock provider is an intentional offline fixture, not a tutor. Abstract provider/engine methods are interface contracts. The shadowed `app/ai.py`, compatibility accessors, duplicated CSS and some legacy settings remain to preserve compatibility; they do not control the new teaching loop. OAuth depends on external configuration, the command palette navigates rather than searching content, and some settings are presentation-only. Lean execution is disabled. No trained model, analytics intelligence, vector memory or automatically optimal pedagogy is claimed.

## Evidence needed to complete the educational capabilities

1. **Curriculum/content:** educator review of graph edges, item forms/answers, misconception signatures, explanation rubrics and multiple representations.
2. **Models:** actual predictions from each exact model/version on reviewed held-out math, structured extraction, misconception/abstention, tutoring and multimodal cases. Store safe prompts, output hashes, latency, cost and failure analysis.
3. **Learner model:** consented learner-separated evaluation of future answers, confidence calibration, hints, consistency, transfer, subgroup error and delayed recall.
4. **Teaching:** supervised pilots with pre-tests, independent post-tests, transfer and delayed tests, meaningful comparison conditions and reported uncertainty/adverse failures.
5. **Deployment:** approved dependency/security assessment, multi-instance DB/rate-limit tests, resource isolation, restore drills, monitoring, privacy/accessibility review and incident procedures.

Automated acceptance tests satisfy part of the software gate. They do not establish these research or deployment gates.

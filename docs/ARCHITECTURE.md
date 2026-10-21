# Architecture — Evidence Planner 3.3

The supplied v3.2 ZIP was inventoried in full and its 109 backend tests passed before architectural edits. The source index, controlled Curious failure and pre-change design are in `audit-v33/`. The original source archive remains unchanged.

## Authority boundaries

XENO's deterministic services own curriculum identity, verified evidence, estimator state, review schedules and allowed teaching actions. Models interpret language, propose bounded content and optionally rank approved alternatives. No model output can write a mastery value. Source work, provider/model provenance, verification and concise decision rationales are persisted; private chain-of-thought is not requested or stored.

```mermaid
flowchart TD
  Input["Learner turn"] --> Context["Goal and reported context"]
  Input --> Check["Checked work and evidence"]
  Check --> Ledger["Persistent evidence ledger"]
  Ledger --> State["Estimate and uncertainty"]
  Context --> Planner["Constrained planner"]
  State --> Planner
  Graph["Concept graph and resources"] --> Planner
  Planner --> Action["Stored action and rationale"]
  Action --> Content["Instruction or probe candidate"]
  Content --> Verify["Independent math verification"]
  Verify --> Deliver["Response or ungraded recovery"]
  Deliver --> Input
```

## Persistent turn transaction

`main.execute_chat` locks the learner, replays an existing receipt if appropriate, checks session ownership/version, records the source message and reported context, checks a pending diagnostic or concrete learner example, updates evidence, computes a plan, stores its trace, generates/checks content, records the intervention and execution metadata, and commits. Any unavailable required generation or other failure rolls back the whole turn. The original request ID recovers a committed response after a network interruption. Conflicting reuse or stale state returns 409.

SQLite serializes writers; PostgreSQL uses a learner row lock. The transaction remains open during model generation. This consistency choice limits concurrency and requires production load testing. Chat SSE is buffered until commit; direct provider streaming is separately available and tested. No continuation splices output from two providers after partial emission.

## Planner and target preservation

`planning/contracts.py` defines typed actions, candidates, reported context, decisions and probe proposals. Unknown official concept slugs, non-finite confidence/utilities, arbitrary state fields and selections outside the candidate set are rejected. The planner cannot update mastery (`may_update_mastery=false`).

`planning/planner.py` evaluates candidates using the mode, target, relevant stored evidence, explicit assessed subskills, recent checked errors, misconception histories, due reviews, latest result, context, recent actions, used probes, difficulty and resources. Utilities are transparent engineering priorities, not probabilities of educational benefit. The reported planner confidence describes rule coverage, not model certainty or measured policy accuracy.

An active goal and a potential gap are separate fields. An untested prerequisite is not a demonstrated weakness. Current checked errors can identify a possible blocking subskill; revision requests can prioritize recent demonstrated errors. An explicit request for a conceptual explanation takes precedence over an old multiplication error. Persistent `LearningDecision` contains the selected action, alternatives, input summary, context/evidence IDs, graph/policy versions and safe rationale. The original target is changed only through explicit routing/goal changes.

The optional `planning/advisor.py` lets the reasoning model rank only close, already allowed, same-focus alternatives in ambiguous cases with stored evidence. The model returns an index, not a rationale or state update. Deterministic decisions handle explicit needs and most turns without this call. Invalid advice/timeouts keep the deterministic choice. This is a bounded planner, not a learned optimal policy or general autonomous curriculum agent.

## Self-report and demonstrated work

`LearnerContextRecord` stores reported familiarity, conceptual uncertainty, intent and time constraints with `SELF_REPORTED` authority and source-message identity. These can guide teaching but never enter the estimator as success/failure. Bounded English rules currently interpret these context flags; broad semantic intent remains a limitation. The existing structured target/evidence model handles ambiguous extraction, but its evidence proposals remain unaccepted.

Accepted `Evidence` requires a known concept, finite strength/confidence, a learner-authored source message, an owned same-session attempt, scope membership, signal and provenance. Quotes must occur in the message. One message/concept has one observation identity. Data includes item/family, difficulty, assistance, evidence kind, verification and algorithm version. Pending help requests do not become incorrect answers; replaced probes become superseded, not failed.

The final grading guards separate mathematical equivalence from task completion. An unchanged multiplication, an intermediate equation, or a factored equation without its roots can be mathematically valid yet incomplete; it receives no accepted success or failure for a finished-answer task. Solved root alternatives stay a solution set rather than becoming a false derivation chain. Decimal/fraction answers remain exact under supported contracts. General math/proof tools retain their equivalence semantics.

`diagnostics/provenance.py` checks generated-record ownership, immutable problem/answer fields, and a saved independent-verification result again before grading and at ledger acceptance. Missing, unverified, mismatched or foreign generated records produce no accepted evidence. Accepted generated work retains both the original problem verification and the learner-answer verification, plus generator/provider/model metadata. This is a server-record integrity contract, not a cryptographic proof against a compromised database administrator.

The new `learner/demonstrations.py` checks narrow concrete assertions inside free text. Repeated-group distribution checks the source identity, number of groups and counts of both terms. Procedure, conceptual explanation, correction, transfer and recall are separate dimensions. A checked endpoint with an invalid derivation cannot earn positive parent evidence. The first invalid anchored transition can be attributed to an assessed subskill. Unsupported prose is not automatically graded; a correct formula alone cannot validate all accompanying prose.

Weight = strength × verification confidence / (1 + assistance). Concrete self-chosen assertions receive less weight than a server challenge. Repeating an item within 24 hours adds no weight, except a first verified correction after an error receives a small explicit discount and remains assisted. This correction is not an independent mastery demonstration. Model-generated or imported v3.1 heuristic evidence has zero learning weight.

Restating the full current problem after a hint keeps the original attempt and its assistance. Restating a repaired example retains correction provenance. Whitespace and explicit multiplication formatting do not create independent examples. Boolean/non-finite/out-of-range weights, unsupported evidence kinds, invalid assistance and unknown concepts are rejected. Consistent-performance status requires independent demonstrations; accumulating assisted answers alone cannot produce that status.

## Estimate, memory and retention

`learner/estimator.py` replays accepted evidence. The legacy API key `mastery` is weighted observed performance, **not** a mastery probability. It is null without evidence. A 30-day half-life reduces the effective weight of old observations; approximate fractional-count Wilson intervals widen. No new negative evidence is invented by aging. The half-life, thresholds, weights and confidence formula are uncalibrated policy assumptions.

State includes positive/negative counts, unaided passes, distinct items/families/days, last observation, evidence IDs, quality dimensions, demonstrated difficulty levels, unaided transfer indicator and recent trend. Operational knowledge status separates UNTESTED, UNCERTAIN and demonstrated positive/negative observations. Performance status remains unknown, uncertain, needs_practice, demonstrated or consistent_performance; no status claims final mastery.

Evidence, misconceptions, snapshots, context, decisions and reviews survive session changes. Reports read structured stored evidence, not raw-chat replay. The learner profile remains concept-level: no inferred psychological traits are treated as established facts. Existing lexical engagement/panic fields remain explicitly heuristic.

Reviews begin after one day. Delayed unaided success doubles a policy interval up to 90 days; failure resets it. Assisted work or same-day cramming does not postpone due review. A due target review feeds the planner. The cross-concept `learner/next` endpoint retains the separately versioned, evidence-linked recommendation policy for choosing a future goal; it no longer dictates the active conversation's focus.

`LearningOutcome` links pre-evidence, an intervention and post-evidence. It distinguishes immediate improvement, delayed performance, assistance and comparable item families. Causal learning gain remains null/false. Long-term learning benefit needs longitudinal learner studies.

## Verified generation and instruction

`diagnostics/generation.py` uses unused curated items, then parameter families, then one structured model proposal if the supported contract allows it. Model-proposed prompt text is never displayed; the server renders the operation and validated source. Candidate concept, operation, skill markers and domain must match. The verifier independently derives an answer before comparing the proposed answer. `GeneratedProbe` persists spec, model/generator, prerequisites, policy difficulty, verification and version. `DiagnosticAttempt` records presentation and subsequent performance.

Dynamic generation covers 16 concept contracts: distribution/simplification; linear, multi-step and balance equations; quadratics/roots/zero product; factoring/trinomials; four arithmetic operations; and the power rule. Parameter families vary numbers; harder distribution introduces signed multiple groups. This is not calibrated or unlimited item diversity. Unsupported domains or rejected proposals recover into instruction or a useful ungraded question. Curated-bank exhaustion never becomes `coverage_limit` in the active pipeline.

`math/verifier.py` uses a restricted parser without Python eval, bounded tokens/depth/powers, a disposable process and a five-second wall deadline. Unix adds CPU/memory limits; Windows lacks those Unix memory caps. Generated probes use exact rational real univariate polynomial contracts, finite degree/coefficients, independently solved real roots and explicit exclusion of variable denominators before simplification. Unsupported cases abstain. General proofs, geometry, complex domains and domain completeness remain open; Lean execution stays disabled.

Distribution repeated-group instruction is independently checked. Other model instruction uses `planning/content.py`: structured explanation, worked steps and question. Supported displayed identities and step equivalence are checked separately. Failed checks suppress the content and deliver an ungraded recovery. This does **not** verify every sentence, every equation in prose or the pedagogy; `language_verified=false` and `general_proof_verified=false` remain explicit. A derivation's first premise is assumed unless separately anchored. LLM agreement is never treated as proof.

## Modes, providers and presentation

Curious prioritizes why/how representations, explanations, fresh applications and requested challenges. Its unsolicited assessment budget yields to teaching; an explicit test/challenge can request further evidence. Exam can run a three-item linear-equation contrast scan, preserve demonstrated isolation skill, focus distribution repair and use a reported minutes constraint. Rescue checks a nearby arithmetic foundation and bridges a box representation into an equation; it does not infer ignorance from distress. See `MODE_STATE_MACHINES.md` for scope limits.

Groq GPT-OSS handles pedagogical content/advice; Groq Qwen handles extraction and schema-heavy probe proposals. Gemini handles multimodal normalization and cross-provider fallback. Optional local XENO adapters share the router and evaluation gates. OpenAI is not required. Confirmed image/audio/PDF drafts enter the same text/verification/evidence pipeline; no model transcription is accepted automatically.

The React shell and visual identity are retained. The learning panel shows goal, current focus, action, reported time and uncertainty; Why uses persisted decision metadata and survives session reload. Development diagnostics expose execution metadata, not hidden reasoning. Progress uses actual observations and nullable state.

See `IMPLEMENTATION_STATUS.md` for unsupported capabilities and the evidence required before calling them complete.

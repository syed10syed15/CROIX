# v3.3 pre-change review

Input: the uploaded v3.2 Evidence ZIP, 256 files, byte-identical to the earlier delivered release. The previous complete first-party audit remains in docs/audit. This pass indexed every file, parsed all Python/JSON/JSONL, reviewed active orchestration, mode policies, evidence, state, graph, diagnostics, providers, API/auth, verifier, migrations, frontend, training gates and test contracts. No source architectural edits preceded this review.

Baseline: 109 backend tests passed. Source-index and failure-reproduction.json preserve the evidence.

## Exact failure path

prepare_turn -> resolve_route -> CuriousEngine.plan(initial_probe) returns a redundant self-assessment even for a precise conceptual question. Next turn calls recommendations. A historical multiplication negative has priority 4 minus distance penalty, above the requested distribution target priority 3. This is a general recency-insensitive prioritization, not proof that multiplication blocks distribution. select_question sees mul-1 already used and creates a conceptual-* sentinel. CuriousEngine._ask detects the sentinel, sets complete and returns static coverage_limit. generate_plan_text returns that static text and never calls the reasoning model. The same dead end can occur through a due prerequisite review or recurring pattern.

The locked target was not overwritten in the controlled reproduction. The visible action concerned a different concept; the original report alone cannot establish which earlier evidence selected it. With a fresh learner and explicit distribution target the second turn instead asks Expand 3(x+2), still failing to address why. Neither original message matches a local graph alias, so absent UI target the initial concept depends on structured extraction.

## Other findings relevant to this upgrade

- Exam hard-limits to one probe/repair and cannot implement a short multi-item diagnosis or observed retest. Rescue explicitly forbids probes. Existing tests enforce both limitations.
- Only responses to active server probes are trusted; unprompted concrete reasoning remains unverified proposals. No separate procedural/conceptual/correction dimension.
- A help or revision request can accidentally consume a pending probe as an ungradable answer.
- Generated prose has no checked math claim contract. Curated coverage is finite.
- Router metadata uses model-specific hardcoded labels; multimodal outer timeout 35 seconds truncates a 60-second provider timeout; Gemini text extraction includes thought parts if present.
- Existing live smoke can label fallback output as Groq and treats nonempty output as success. Historical result uses Gemini 3.5 and is not a new run. No keys present.
- Atomic turn, ownership, evidence receipts, bounded math parser/processes, learner uncertainty, consent gates and local adapter registry are working foundations to retain.
- Full-history learner replay, SQLite transaction held during inference, broad main.py, duplicated compatibility code/CSS and incomplete educator calibration remain documented production/research limitations.

## Coherent upgrade design

Keep FastAPI routes, ORM ledger, transactions, React shell and providers. Add typed planner context/action/candidate/decision contracts and a deterministic constraint/selection layer. Persist reported context separately from accepted evidence. Keep active_target immutable under ordinary answers; focus_concept and possible_gap are explicit. A bounded model advisor may rank allowed candidates for genuinely ambiguous requests; it cannot create evidence or override constraints. Reasons are server-authored concise rationales.

Add a shared action executor: curated valid unused probes -> deterministic parameter generation for supported math families -> bounded structured LLM proposal -> independent verification -> persistent GeneratedProbe -> DiagnosticAttempt. On unsupported/rejected generation, teach or ask a useful conceptual question with no score. Probe exhaustion never ends the conversation.

Verify learner math in a constrained extraction/rubric path, including concrete repeated-group explanations and equation transitions. Distinguish self-report, conceptual explanation, procedure, correction, transfer, recall and assistance. Unsupported prose remains uncertain. Generated math payloads must be tied to source expressions and checked separately. Keep unknowns null and preserve historical evidence weights.

Modes share orchestration with different candidate utilities/budgets: Curious honors why, Exam diagnoses briefly and repairs observed errors within stated minutes, Rescue chooses a nearby evidence-supported boundary with small checks when needed.

Validation: adversarial/variant subsystem tests, exact multi-turn acceptance transcripts, persisted-state reload, negative/malicious generated candidates, migration preservation, fake-provider failure/timeout/429 tests, opt-in live smoke, frontend DOM and HTTP smoke. No live-model or real-learner claims without execution.

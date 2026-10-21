# API contract — 3.3

Default prefix: `/api/v1`; `/health` and `/ready` are unprefixed. The generated `openapi.json` contains request schemas. Learner and conversation data are scoped to authenticated ownership; demo identity is development-only.

| Endpoint | Behavior |
|---|---|
| `POST /chat` | Atomic turn with planner/evidence/content verification and durable receipt |
| `POST /chat/stream` | Same transaction, then buffered SSE meta/delta/done |
| `POST /chat/multimodal` | MIME/signature/size validation; draft transcription plus `transcription_id`; never automatically awards evidence |
| `GET /conversations/{id}` | Owned history, session state and per-response safe decision metadata; current planner restored after reload |
| `PATCH /conversations/{id}/mode` | Cancels outstanding probes and resets mode state |
| `GET /conversations/{id}/report` | Attempt/outcome summary, decision IDs and explicitly heuristic behavior fields |
| `GET /knowledge-map` | Versioned curriculum and nullable observed state |
| `GET /progress` | Saved concept observations, snapshots, misconceptions, outcomes and review schedule |
| `GET /learner/evidence` | Bounded owned accepted/candidate evidence with provenance |
| `GET /learner/concepts/{slug}` | Evidence-derived state, quality dimensions and recent source observations |
| `GET /learner/next?target=slug` | Versioned rule suggestions for future study; does not change the active target |
| `GET /learner/decisions/{id}` | Stored safe rationale, candidates, context/evidence references and execution metadata |
| `GET /learner/reviews` | Due dates and recorded delayed outcomes; recall probability remains null |
| `POST /evidence` | Self-report candidate only, even if the submitted source string claims a trusted verifier |
| `POST /math/verify`, `POST /proof/verify` | Independent math tools; client-provided answers/rubrics cannot grant learner credit |
| `PATCH /privacy/training-opt-in` | Capture consent; current consent/review required for export |
| `DELETE /account` | Removes account and associated records, including new context/probe provenance |

A chat accepts `message`, `reasoning_steps`, `mode`, `target_concept`, `conversation_id`, `exam_minutes_remaining`, `confirmed_transcription_id`, `request_id` and `expected_state_version`. `target_concept` must be an official slug. Confirmed transcription IDs must belong to this learner and, when attached to a session, this conversation. Reusing a submitted draft returns 409; a missing/foreign draft returns 404. Learners may correct a transcription before submission; its resulting text is independently checked by the ordinary evidence path.

Preserve the exact payload/ID on delivery retries. A changed payload with an existing ID or stale state returns 409. Missing/foreign conversations return 404. If required generation fails, 503 means the turn was rolled back; no evidence is partially committed. IDs remain optional for compatibility, but callers omitting them cannot expect deduplication.

`engine_metadata.planner` contains target, focus, possible gap, selected action, evaluated candidates, rationale, uncertainty, evidence/context IDs, difficulty and reported time. The confidence field is a rule-coverage indicator, not calibrated learner or educational-outcome probability. `planner_inputs` and the owned decision endpoint expose structured decision data for inspection; there is no private chain-of-thought.

`probe_provenance` exposes generation and verification metadata without the pending expected answer. `GeneratedProbe` stores the full private rubric. `delivery.mathematics` and verification scope distinguish authored guidance, checked supported claims and unverified model language. A math-check pass never certifies all prose.

The legacy key `mastery` means weighted observed performance; null means unobserved. Additional `evidence_types`, `difficulty_levels_demonstrated`, `transfer_demonstrated`, `recent_trend` and `knowledge_status` describe the observations. Do not present a ratio of one success in one attempt as mastery. See `ARCHITECTURE.md` for estimator semantics and uncertainty.

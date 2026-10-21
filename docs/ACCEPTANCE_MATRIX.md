> Historical reference. Current CROIX 4.4 candidate status is in the root `TEST_REPORT.md`, `KNOWN_LIMITATIONS.md` and `docs/ACCEPTANCE_MATRIX_V44.md`.

# Requirements to validation — 3.3

The full backend suite includes the multi-turn behavioral checks below. It uses the actual transaction service, SQLite persistence, verifier, evidence/estimator and planner, with offline language fixtures. It does not evaluate live model language quality.

| Requested behavior | Automated evidence | Current result |
|---|---|---|
| Curious why → conceptual demonstration → first-term-only error → correction → harder item | `test_acceptance_v33.py::test_curious_conceptual_error_correction_transfer` | Pass |
| Exam mixed diagnostic → distribution gap → 15-minute focused repair → fresh retest | `test_acceptance_v33.py::test_exam_diagnoses_specific_gap_and_respects_minutes` | Pass |
| Rescue arithmetic foundation → symbolic bridge → operation repair → no automatic mastery | Rescue case in `test_acceptance_v33.py` | Pass |
| Expertise cannot manufacture mastery; incorrect quadratic has negative evidence | Adversarial case in `test_acceptance_v33.py` | Pass |
| Exhausted bank produces verified new work | Exhaustion case in `test_acceptance_v33.py` and unsupported recovery case in `test_planner_edges_v33.py` | Pass |
| Returning learner report uses persisted structured evidence | Persistence case in `test_acceptance_v33.py` | Pass |
| Historical multiplication error never displaces an explicit distribution why request | `test_planner_edges_v33.py` controlled original-failure regression | Pass |
| Correct final answer cannot hide wrong intermediate steps | Prompted/free derivation cases in `test_planner_edges_v33.py` | Pass |
| Unfinished but equivalent work abstains; both quadratic roots remain a solution set | `test_grading_safeguards_v33.py` | Pass |
| Unverified/mismatched/foreign generated records cannot score; both verification stages persist | `test_grading_safeguards_v33.py` | Pass |
| Hinted full restatements, corrective work, transfer dimensions and repeated formatting | `test_grading_safeguards_v33.py` | Pass |
| File-backed persistence after closing sessions and disposing/recreating the DB engine, with chat-history retrieval disabled | File-backed restart case in `test_grading_safeguards_v33.py` | Pass |
| Self-report, quote ownership, concept/field validation and uncertainty | `test_evidence_v32.py`, `test_planning_contracts_v33.py`, `test_resilience_v33.py` | Pass |
| Probe families, malicious/out-of-domain proposals, independent answer validation | `test_planning_contracts_v33.py`, `test_verification_v32.py`, `test_math_verifier*` | Pass |
| Model advice stays within safe candidates and recovers from invalid output/timeout | `test_planner_edges_v33.py` | Pass with fake provider |
| Groq reasoning/structured, Gemini role selection, fallback, stream semantics, invalid output, bounded retries/429 | `test_model_router*`, `test_provider_contracts_v3.py`, `test_resilience_v33.py`, `test_security_routing_v32.py` | Pass with fake HTTP/providers |
| Gemini transcription enters evidence only after owned confirmation | `test_resilience_v33.py` and frontend `flow.test.jsx` | Pass with mock normalization |
| Migration retains accepted v3.2 evidence and backs up SQLite | `test_resilience_v33.py`, `test_migrations_v32.py` | Pass |
| Why rationale, goal/focus, time constraint, retry identity and confirmation UI | `apps/web/src/__tests__` | Pass in jsdom |
| Broader subsystem scenarios | `scripts/run_system_benchmarks.py`, `scripts/run_planner_benchmarks.py` | 29/29 and 12/12 synthetic scenarios |
| Direct live Groq reasoning / structured / streaming | `scripts/live_provider_smoke.py --run-live` | Not run: missing credentials |
| Live Gemini multimodal and injected-outage fallback | Same live harness | Not run: missing credentials |
| Learned mastery calibration / optimal pedagogy / retention gains | Real learner studies required | Not evaluated |

The individual test names and raw results are preserved in `artifacts/backend.xml`. A green row means the stated scope passed, not that the educational capability is universally complete.

# Failure handling — 3.3

| Condition | Implemented response |
|---|---|
| Clear conceptual why request | Teach the requested idea; do not make instruction conditional on mastery evidence |
| Untested prerequisite | Keep uncertainty; do not silently shift the goal |
| Checked specific error | Store scoped negative evidence and a conservative misconception hypothesis; repair or diagnose |
| Curated probe exhaustion | Generate/verify a supported new probe, otherwise continue ungraded instruction |
| Generated source/answer fails verification | Never present it as a scored item; recover into safe ungraded instruction/question |
| Unsupported learner prose | Abstain from accepted evidence and request concrete work |
| Correct final answer with wrong checked steps | Do not grant positive parent evidence; retain the specific checked error |
| Equivalent but unfinished answer | Neutral task-completion feedback; no fabricated positive or negative evidence |
| Generated record changed or lost after presentation | Neutral observation and productive replanning; no accepted evidence from that record |
| Full restatement after a hint | Preserve the pending attempt and assistance rather than creating an independent demonstration |
| Hint or request for another problem | Keep assistance or supersede the old attempt without treating it as wrong |
| Self-reported expertise / mastery demand | Context and evidence report; no mastery write |
| Invalid model schema or provider 429/timeout | Bounded retry/fallback; safe failure metadata |
| All required generation fails | 503 and full turn rollback; same-ID retry |
| Planner advisor fails | Keep the safe deterministic decision |
| Gemini unavailable | 503; no fabricated transcription or learner-state update |
| Image/PDF/voice interpretation | Confirmation draft only; confirmed text enters normal verification |
| Duplicate delivery request | Replay saved receipt; reject conflicting payload |
| Stale session state | 409; reload before submitting a new turn |
| History reload | Use saved evidence/state/decision metadata; no LLM reconstruction of mastery |
| Production Redis outage | Rate limiting fails closed |
| Unsafe/unrecognized database upgrade | Refuse changes; retain original and backup |

Bounded verification does not establish a general proof. Model confidence or cross-model agreement is not proof. Full provider outages, unsupported domains and real learner ambiguity remain visible limitations, not reasons to fabricate evidence.

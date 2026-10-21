# Local release security review — 3.3

Scope: the recovered v3.3 source, its final grading changes, offline security/ownership tests and the clean distributable. This is not a penetration test, dependency vulnerability certification or production deployment approval.

## Findings and disposition

- Provider credentials remain backend-only. The example environment files contain empty key fields and an explicitly replaceable development JWT placeholder. Production settings reject that placeholder, demo access and mock models.
- Local scans found no recognized provider key, private-key block, embedded JWT or high-entropy credential URL. No real `.env` is present in the recovered source. Packaging repeats the pattern scan and checks environment-example secret fields, then excludes real environment files, databases, dependencies, caches and logs. Pattern scanning cannot prove that no novel secret format exists.
- Generated-probe records are checked for learner/session identity, matching question/expected-answer fields, saved independent verification and generator metadata before scoring. Corrupt, unverified or foreign records cannot earn accepted evidence. Evidence references must belong to the learner and source turn.
- Auth/token/ownership, refresh replay, deletion cascades, rate limits, upload validation, constrained math parsing and failed-turn rollback remain covered by the backend suite. No public API can choose the internal trusted evidence path. Caller-supplied evidence remains self-report.
- Development turn logs include action, separate target/focus/gap, evidence IDs, provider/model, fallback, compact verification status and latency. They exclude learner text, answers, keys, passwords, tokens and hidden model reasoning. Persisted learner messages/evidence still require privacy controls in a real deployment.
- The final review searched application/training sources for TODO, FIXME, NotImplementedError, placeholder implementations and broad/silent exception handlers. The remaining abstract mode method intentionally raises NotImplementedError. The mock provider is an explicit offline fixture and is rejected in production. A mathematical `zero-placeholder` curriculum label is content, not an implementation stub.
- Broad catches in transaction cleanup rethrow after rollback; auth rejects malformed credentials; the verifier abstains with a structured error; router failures record error types and bounded fallback. Optional intent/topic/registry fallbacks remain conservative compatibility behavior and cannot award accepted evidence. Malformed Retry-After headers use a capped local delay. These are documented boundaries, not proof of complete failure observability.
- The old shadowed `app/ai.py`, unused compatibility paths, duplicated CSS and presentation-only UI settings are retained. They do not supply the new planner's educational state. The previous empty frontend lint configuration was replaced with active JavaScript/JSX correctness rules.
- Compose credentials are explicit public development placeholders, not real secrets. Published local services now bind loopback. The backend Compose file uses the requested Gemini model/timeout, and its maintenance worker shares the API database and waits for API readiness. The Render template lists required Groq/Gemini/email secrets without requiring OpenAI. These configuration edits were parsed and inspected locally; no container or hosted deployment is claimed.

## Not executed

The earlier automatic approval review rejected an external npm dependency audit because it would submit repository dependency metadata to the public registry. That rejection was not bypassed. No fresh external dependency vulnerability scan is claimed. Existing pinned packages were preserved; successful installation/build does not establish that they are vulnerability-free.

Live provider checks are **UNRUN — credentials unavailable**. Docker, PostgreSQL, Redis, email delivery, multi-instance load, full browser accessibility, restore drills and penetration testing are also unrun in this release validation environment. See `IMPLEMENTATION_STATUS.md` and `OPERATIONS_RUNBOOK.md` before deployment.

## Rebuilding the clean archive

From the root after completing validation, choose a new output parent with no existing final directory or ZIP:

```powershell
.\.venv\Scripts\python.exe scripts/package_release.py --source . --output ..\xeno-release-output
```

The command refuses to overwrite an existing release, leaves the source/checkpoint unchanged, copies only allowed files, rebuilds SHA-256 manifests, creates the ZIP, reopens it, checks CRC integrity and required files, verifies hashes and confirms the archive's single v3.3 root. Its JSON output records the final archive hash and file count.

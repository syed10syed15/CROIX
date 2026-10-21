# Operations and migrations — 3.3

Use the root README installation/run commands. Start the backend from the root so configuration and relative SQLite paths stay consistent. Keep the old release and learner database intact until the new copy has been checked. Production readiness is a separate gate from local software tests.

## Upgrading existing SQLite data

Stop the old API. In the new v3.3 project root, copy the old database to a working copy. Replace only the example old path below:

```powershell
Copy-Item C:\XENO-v3.2\xeno.db .\xeno.db
.\.venv\Scripts\python.exe scripts/migrate_sqlite.py --db .\xeno.db
```

That command is for a database already carrying an Alembic revision. If your v3.2 database was created automatically in development with **no Alembic revision**, use this command instead:

```powershell
.\.venv\Scripts\python.exe scripts/migrate_sqlite.py --db .\xeno.db --from-unversioned-v32
```

For an unversioned v3.1 database, the supported flag is `--from-unversioned-v31`. Do not supply either flag for a versioned database. The helper compares recognized table/column shape, refuses unknown shapes, creates a SQLite backup beside the copy, stamps the matching prior revision if needed, upgrades and checks foreign keys. It is not a repair tool for arbitrary schema drift.

Revision **`c33planner01`** follows `b32evidence01`. It creates `learner_context_records` and `generated_probes`, their ownership relations and indexes. It does not delete messages or change existing accepted v3.2 evidence/weights. New evidence quality dimensions are stored in the existing versioned JSON payload, so no destructive column conversion is needed. v3.1 heuristic observations remain unaccepted under the v3.2 migration policy. Restore a backup to roll back; downgrade intentionally refuses destructive table deletion.

## Fresh migration-managed database

Development can create a fresh schema automatically. To create a fresh database with explicit migration history before first startup, run from the root:

```powershell
$databasePath = (Join-Path (Get-Location) 'xeno.db').Replace('\', '/')
$env:DATABASE_URL = "sqlite:///$databasePath"
Push-Location apps/api
& ..\..\.venv\Scripts\python.exe -m alembic upgrade head
Pop-Location
```

Do not run a fresh migration against an already automatically created unversioned schema; use the matching upgrade helper instead. `DATABASE_URL` can also be set in the root `.env`. Shell environment variables override it. For PostgreSQL, pass the deployment URL in the environment and run Alembic from `apps/api`. SQLite fresh/populated migration tests passed; PostgreSQL execution and restoration require deployment testing.

## Runtime and failure recovery

- `/health` indicates process health; `/ready` checks schema/database readiness. Production startup requires migration head `c33planner01`.
- Each logical chat uses a unique `request_id` and current `expected_state_version`. Retry the same payload and ID after ambiguous delivery. A changed input with an old ID or stale state returns 409.
- Generation, evidence, decision and response commit together. All-provider failure returns 503 with no partial state update. Buffered SSE starts after commit. Disconnecting does not necessarily cancel a committed turn.
- SQLite holds a write lock during inference. Use PostgreSQL and perform load tests for concurrent learners; PostgreSQL still serializes turns for one learner.
- Provider 429/timeouts use bounded retries/fallback. No automatic unverified-generated-math scoring occurs. The optional planner advisor can fail without preventing the deterministic decision.
- Production Redis rate-limit failures fail closed. Development fallback windows are local to one process. Rate limits and provider quotas are distinct.
- Token/receipt maintenance is available with `python apps/worker/worker/main.py --once`; it does not delete learner evidence. Receipt retention is 30 days. No fictitious analytics queue or background learning computation is claimed.
- The monthly AI budget is informational. Partial estimated token costs do not enforce a cap. Use provider-side limits.

## Security and production gates

Set a generated `JWT_SECRET`, `APP_ENV=production`, `ALLOW_DEMO_USER=false`, `COOKIE_SECURE=true`, explicit HTTPS web/CORS configuration, shared Redis, working email delivery and real backend model configuration. Never expose development demo access to real learners. Root `.env` is local; frontend `VITE_*` values must contain no credentials.

Existing ownership, token rotation, account deletion, invalid-token rejection, request limits, MIME/signature/size checks and production-setting validation are retained. New context/generated-probe records use account/session ownership and cascading deletion. Multimodal output is a draft; a same-learner/session confirmation attaches provenance to the submitted work. Raw image bytes are not stored by this path.

Passwords, tokens and provider keys are excluded from new turn logs. The stored evidence and learner messages are still sensitive data: use access controls, encryption/backups, retention policies and consent for real deployments. Opt-in training capture and human-reviewed export gates remain. Regex de-identification does not replace privacy review. Logout revokes refresh access; access tokens expire normally rather than being universally revoked immediately.

The ZIP is filtered for real environment files, keys, databases, dependencies and temporary output. Pattern scans and tests are not a penetration test. The previous external dependency audit was rejected by automatic approval because it would disclose repository dependency metadata to the public registry; it was not bypassed or claimed to pass. Docker/PostgreSQL/Redis/email deployment, restoration drills, accessibility and production load tests remain open.

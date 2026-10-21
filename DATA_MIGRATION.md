# Data migration and preservation

Stop the old API before upgrading. Keep the original ZIP, real `.env`, SQLite database, generated-artifact directory and provider encryption secret. Do not delete a database to resolve schema errors. Prefer a folder outside OneDrive, such as `C:\CroixData`.

## Identify the database

The original default `sqlite:///./croix.db` is relative to the directory used to start the API. Check both the project root and `apps/api`; use the file containing your actual users/chats. Configure one explicit absolute URL in the real `.env` before both migration and runtime:

```dotenv
DATABASE_URL=sqlite:///C:/CroixData/croix.db
GENERATED_ARTIFACT_DIR=C:/CroixData/generated_artifacts
```

Copy a stopped database and its generated files to that folder if moving it. For a live WAL database, use SQLite's backup API rather than copying just `croix.db` and ignoring its WAL. The migration helper uses the backup API.

## Upgrade an existing versioned database

From the project root, with the Python environment active:

```powershell
python scripts/migrate_sqlite.py --db "C:\CroixData\croix.db"
```

The helper creates a timestamped backup, upgrades Alembic, and checks foreign keys. It must exit successfully before you start the new API. Retain the backup until your chats and sources are verified.

## Existing v4.3 database without an Alembic version

Development `create_all` databases can lack `alembic_version`. Use:

```powershell
python scripts/migrate_sqlite.py --db "C:\CroixData\croix.db" --from-unversioned-v43
```

The helper builds a temporary reference schema, compares known table/column sets, and only stamps a recognized v4.3 layout. The optional original universal-topic table is recognized. Unknown schema differences abort without changing the original database. Never blindly stamp an unknown schema. Earlier v3.1/v3.2 recognition flags remain available.

## New database

After configuring the absolute URL and creating its parent folder:

```powershell
Push-Location apps\api
python -m alembic upgrade head
Pop-Location
```

Production uses `AUTO_CREATE_SCHEMA=false` and requires the exact current head `f44release01` at startup. Development auto-create is for a new local schema, not a migration policy.

## What changes

- Adds original source storage and expiring OAuth attempt storage.
- Repairs the historical migration omission of `universal_topics`; if it already exists, its data is retained.
- Conversation archive/pin metadata uses the existing session JSON field; titles remain in the existing title column.
- Generated artifact ownership/metadata uses existing learning events; no user/chat table is replaced.
- Legacy `xeno` message roles, storage keys, environment names and table names remain for compatibility.

Old sources remain searchable. Original bytes that were never retained in v4.3 cannot be reconstructed; their original-download control stays unavailable until re-uploaded. Existing artifact files are preserved, but unsigned legacy `/generated/…` links no longer grant public access. Newly generated files have owned metadata and renewable signed links. Administrators must explicitly associate legacy files with owners before reissuing private links.

The migration is designed to move forward. The universal-topic repair intentionally does not delete that table on downgrade. For a full rollback, restore the pre-upgrade backup while all API processes are stopped, restore the matching older source code, and retain the same encryption secret.

PostgreSQL deployments use their ordinary database backup plus `alembic upgrade head`; SQLite helper commands do not migrate data into PostgreSQL automatically. That transfer requires a separately verified export/import.

# CROIX — Universal Learning Companion

**4.4.0-rc1 · 26 September 2026**

This release continues the supplied CROIX v4.3 repository. It repairs SQLite transaction boundaries and offline routing, adds the dedicated learning map and source library, and integrates device memory and Android model controls. It is a release candidate: real-device Android execution, live provider calls and browser visual acceptance still need validation. See [TEST_REPORT.md](TEST_REPORT.md) and [KNOWN_LIMITATIONS.md](KNOWN_LIMITATIONS.md).

## Start on Windows (PowerShell)

Install Python 3.12 and Node.js 24 LTS (or 22.12+ LTS). Extract the ZIP to a writable local folder. Keep the running SQLite database outside OneDrive/network sync. Keep your original project, database, generated files and secrets until the upgrade is verified.

From the extracted `Croix-Universal-Learning-Engine-Final` folder:

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -r apps\api\requirements.txt
Copy-Item .env.example .env
```

If `.env` already exists, keep it and merge the new settings; do not overwrite it. **Editing `.env.example` does not configure the running app.** Root `.env` loads first; `apps/api/.env` overrides it; process environment variables override both. Restart the backend after changes.

For your existing local Ollama installation, put these values in the real `.env` (one occurrence of each key):

```dotenv
APP_ENV=development
LLM_PROVIDER=router
XENO_DEMO_DIRECT_LLM=true
UNIVERSAL_LEARNING_ENABLED=true
CROIX_OFFLINE_MODE=only
OLLAMA_ENABLED=true
OLLAMA_BASE_URL=http://127.0.0.1:11434
OLLAMA_CHAT_MODEL=qwen2.5:7b
OLLAMA_VISION_MODEL=qwen2.5vl:3b
OLLAMA_TIMEOUT_SECONDS=180
SQLITE_BUSY_TIMEOUT_SECONDS=15
```

`XENO_DEMO_DIRECT_LLM` is a retained compatibility setting. It selects the universal visible-reply provider mesh; `false` selects the existing structured tutoring planner. The historical name does not change the CROIX branding. Set a stable random `JWT_SECRET` and `PROVIDER_KEY_ENCRYPTION_SECRET` for your own deployment. Keep the latter unchanged when moving existing saved provider keys.

For a **new database**, first put an absolute `DATABASE_URL` in your real `.env`, for example `DATABASE_URL=sqlite:///C:/CroixData/croix.db`, and create that writable folder. Use the same value for migration and runtime. Then run:

```powershell
Push-Location apps\api
python -m alembic upgrade head
Pop-Location
```

The default relative SQLite URL is relative to the working directory. The command above creates `apps/api/croix.db`; use the same explicit absolute URL for migration and runtime, for example `DATABASE_URL=sqlite:///C:/CroixData/croix.db` in the root `.env`. Create `C:\CroixData` first. For an existing database, use [DATA_MIGRATION.md](DATA_MIGRATION.md) before starting. Development `AUTO_CREATE_SCHEMA=true` can create a new schema, but it is not a substitute for controlled migrations.

Start the API **from the project root**:

```powershell
python -m uvicorn app.main:app --app-dir apps/api --host 127.0.0.1 --port 8000
```

Open another terminal at the project root:

```powershell
Set-Location apps\web
npm ci
npm run dev -- --host 127.0.0.1
```

Open <http://127.0.0.1:5173>, create an account, then select **Settings → Offline Only**. For local API documentation use <http://127.0.0.1:8000/docs>. Use one browser host consistently (`127.0.0.1` or `localhost`) for cookies and saved device data.

Your posted `/health` result is successful. PowerShell's shortened `models` table is also not an error. List all exact tags with:

```powershell
(Invoke-RestMethod http://127.0.0.1:11434/api/tags).models | Select-Object name
Invoke-RestMethod http://127.0.0.1:8000/health
python scripts/test_offline_stack.py
```

A healthy API alone does not prove that it loaded the right `.env` or can complete a model call. The last command checks that integration. Download models while connected; repeat the acceptance test with Wi-Fi disconnected. See [OFFLINE_SETUP.md](OFFLINE_SETUP.md).

## Linux / production

Use Python 3.12 and Node 24 LTS (or 22.12+ LTS). Create a virtual environment, install `apps/api/requirements.txt`, configure an absolute database URL, migrate from `apps/api`, and start Uvicorn from the project root. Build the web app with `npm ci && npm run build` in `apps/web`. Serve `dist` over HTTPS with SPA navigation fallback; proxy `/api` and `/generated` to FastAPI. `npm run preview` is a local preview, not the production server.

For multiple users use PostgreSQL, `APP_ENV=production`, `AUTO_CREATE_SCHEMA=false`, `ALLOW_DEMO_USER=false`, secure cookies, narrow CORS origins and a TLS reverse proxy. The repository includes deployment configuration; review its secrets and origin values for your host. Budget reporting is advisory, not an enforced billing limit.

## Android

The native Android project is included. It uses the same React app and LiteRT-LM 0.17.1. Model weights are not bundled. See [MOBILE_SETUP.md](MOBILE_SETUP.md) for the JDK 21 / Android Studio build steps, API address, model installation, permissions and build limitations. No APK is represented as built in this environment.

## Validate

```powershell
python -m pytest tests/backend -q
Set-Location apps\web
npm test
npm run lint
npm run build
```

The frontend is JavaScript/JSX; ESLint, Vitest and Vite validate it. Capacitor's TypeScript configuration has a separate `npm run typecheck` in `mobile`. The project does not claim whole-app TypeScript coverage.

## Release documents

- [Architecture](ARCHITECTURE.md), [migration](DATA_MIGRATION.md), [security](SECURITY.md)
- [Offline setup](OFFLINE_SETUP.md), [providers](PROVIDER_SETUP.md), [Google OAuth](GOOGLE_OAUTH_SETUP.md), [mobile](MOBILE_SETUP.md)
- [Test report](TEST_REPORT.md), [release notes](RELEASE_NOTES.md), [known limitations](KNOWN_LIMITATIONS.md)
- [Acceptance matrix](docs/ACCEPTANCE_MATRIX_V44.md), [source audit](docs/AUDIT_V44.md)

Older reports under `docs/legacy-v43`, versioned documentation and existing `artifacts` files describe earlier releases. The current report is `TEST_REPORT.md` and `artifacts/release-verification.json`.

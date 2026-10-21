# XENO v3.3 — Smart India Hackathon Demo Build

This build is optimized for a live judge walkthrough while preserving XENO's evidence and verification safeguards.

## What changed for the demo

- Authentication is required by default in the web UI.
- The web UI now presents a real account sign-in screen backed by Xeno's existing `/auth/login` endpoint.
- Registration, verification, refresh-session, logout and password-reset flows remain connected to the existing authentication backend.
- The legacy `/auth/demo-login` API endpoint remains available for local backend compatibility when `ALLOW_DEMO_USER=true`, but it is not shown as the primary web login.
- **Sign out** now always returns to the login screen and clears browser learner-session state.
- Settings includes interactive appearance controls and a second working sign-out action.
- Browser/API JSON handling and SSE parsing are hardened so cosmetic malformed JSON fragments do not expose raw parsing exceptions during the demo.
- Structured model output tolerates a BOM, Markdown JSON fences, or a short prefix, while schema validation still runs after parsing.

## Run

Backend (PowerShell):

```powershell
Set-ExecutionPolicy -Scope Process -ExecutionPolicy RemoteSigned
.\.venv\Scripts\Activate.ps1
.\.venv\Scripts\python.exe -m uvicorn app.main:app --app-dir apps/api --reload --host 127.0.0.1 --port 8000
```

Frontend in a second PowerShell:

```powershell
npm --prefix apps/web run dev
```

Open `http://localhost:5173`.

## Judge demo sequence

1. **Account** → create a Xeno account once, or sign in with an existing account.
2. **Learn** → run the distributive-property misconception demo.
3. **Knowledge Map** → show prerequisites and stored observations.
4. **Progress** → show evidence-grounded progress and review state.
5. **Proof Lab** → verify a short algebraic derivation.
6. **History** → reopen the learning conversation created in step 2.
7. **Settings** → switch theme and show the authenticated account.
8. **Sign out** → demonstrate that XENO returns to the login page.

## Proof Lab example

Theorem:

```text
x=5
```

Derivation:

```text
3*x+5=20
3*x=15
x=5
```

## Important

Use a normal account for the judge walkthrough so login, persistence and sign-out are demonstrated realistically. The legacy demo API endpoint remains a development convenience and is automatically unavailable in production mode. Do not package a real `.env` or API keys when sharing the ZIP.

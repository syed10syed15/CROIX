# XENO UI + Real Authentication Upgrade

This revision changes the web experience only. The adaptive-learning backend, evidence planner, Curious/Exam/Rescue engines, model router, verification logic, learner state, database models, and API contracts were not redesigned.

## Authentication

The primary web login is now the real account flow:

- `/auth/login` → `POST /api/v1/auth/login`
- `/auth/signup` → `POST /api/v1/auth/register`
- `/forgot-password` → `POST /api/v1/auth/password-reset/request`
- `/reset?token=...` → `POST /api/v1/auth/password-reset/confirm`
- `/verify?token=...` → `POST /api/v1/auth/verify`
- session recovery continues through the existing HttpOnly refresh cookie and `/api/v1/auth/refresh`
- logout continues through `/api/v1/auth/logout`

The old local `/auth/demo-login` backend endpoint is left untouched for compatibility, but the web UI no longer presents it as the main way to enter Xeno.

## Interface

The web UI was rebuilt around the supplied palette:

- `#091413`
- `#285A48`
- `#408A71`
- `#B0E4CC`

The chat workspace now includes:

- collapsible desktop sidebar and mobile drawer
- grouped recent conversations
- new-chat and conversation search controls
- `Ctrl/Cmd + K` search shortcut
- `Ctrl/Cmd + Shift + O` new-chat shortcut
- compact Xeno mode selector
- centered 820px conversation column
- right-aligned user messages and cardless assistant responses
- Markdown, tables, lists, quotes, inline code, fenced code blocks, and code-copy controls
- streaming response display and stop control
- compact activity summary without chain-of-thought exposure
- response copy / feedback / retry actions
- auto-growing composer with Enter-to-send and Shift+Enter newline
- file/image/audio/PDF upload integration using the existing multimodal endpoint
- drag-and-drop upload support
- voice input and read-aloud controls
- responsive desktop/tablet/mobile behavior
- light/dark/system theme support
- redesigned settings, history, knowledge, progress, diagnostics, and proof surfaces

## Run

From the project root:

```powershell
npm --prefix apps/web ci --ignore-scripts
npm --prefix apps/web run dev -- --host 127.0.0.1 --port 5173
```

Run the API separately on port 8000 as documented in the root README, then open:

`http://localhost:5173/auth/login`

## Important

Do not place API keys in `VITE_*` variables. The web app continues to call the existing Xeno API at `http://127.0.0.1:8000/api/v1` unless `VITE_API_URL` is explicitly changed.

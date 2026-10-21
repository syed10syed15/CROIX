# CROIX 4.3 — Advanced Adaptive Learning AI

Croix 4.3 combines the persistent learner/source architecture introduced in 4.0 with a stronger **online/offline capability router**, **device-side chat context**, **multimodal fallback**, **open educational-library discovery**, an interactive companion, and a Capacitor-ready mobile shell.

## Core architecture

Croix keeps four forms of state separate:

1. **Conversation memory** — what was said in each chat.
2. **Source knowledge** — what the learner's PDFs, notes, slides, code and Classroom material contain.
3. **Learner knowledge** — what the learner has actually demonstrated, misunderstood or still needs to practice.
4. **Learning-process state** — teach → check → learner answer → evidence → review.

Uploading a textbook does **not** count as mastery. It only gives Croix reference material.

## Major 4.2 capabilities

### Online provider mesh

- Groq
- Gemini
- OpenRouter
- NVIDIA NIM
- Mistral
- DeepSeek
- Qwen/DashScope when configured
- Hugging Face inference/media routes
- per-user BYOK credentials
- provider/model fallback

### Offline Capability Router

Croix can bypass cloud providers and use local runtimes:

- Ollama Qwen2.5 for text tutoring
- Ollama Qwen2.5-VL for image understanding
- llama.cpp-compatible local text endpoint
- local Whisper-compatible speech-to-text endpoint
- local PDF extraction
- optional AUTOMATIC1111/Forge Stable Diffusion API for offline image generation
- optional local video-generation bridge for a separately installed video runtime

`CROIX_OFFLINE_MODE` supports `auto`, `prefer`, and `only`. In `auto`, Croix detects clear loss of internet connectivity and attempts local text routes immediately.

### Device conversation memory

Completed chats are chunked in IndexedDB on the user's own browser/device. Relevant chunks from prior chats are retrieved before a new turn and sent separately as bounded context. Device memory is scoped per signed-in account and can be cleared from Settings. Deleting a conversation also deletes its cached device-context chunks.

### Persistent personal learning library

- PDF, DOCX, PPTX, TXT/Markdown, CSV and common code files
- compressed source chunks
- local lexical retrieval/offline RAG
- source ↔ learner-topic graph
- optional Google Classroom + Drive OAuth import
- curriculum-outline extraction

### Learner intelligence

- generalized learning topics and knowledge gaps
- evidence strength / independence / misconception signals
- root-gap candidates from prerequisites
- per-topic tutoring state
- pending-question / `waiting_for_answer` system
- teaching-strategy selection
- Curious / Exam / Rescue policies
- Understand Me preferences
- long-term goals
- retention/review planning
- learning digital-twin summary

### Open educational library discovery

The Open Books page links to lawful/open discovery sources including Open Library, DOAB, Project Gutenberg and OpenStax. Croix does not bypass DRM, paywalls, borrowing restrictions or copyright rules.

### Interactive companion

Character Mode includes an original **3D-style** procedural Croix cat with cursor-following eyes/head movement, blinking, tail movement, pointing, hover and click/pet reactions, and states driven by visible teaching metadata. It is CSS/SVG pseudo-3D rather than a WebGL polygonal model, so it remains lightweight on phones.

## Desktop / web setup

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -r requirements-dev.txt
Copy-Item .env.example .env
npm --prefix apps/web ci --ignore-scripts
```

Edit `.env`, then run:

```powershell
.\.venv\Scripts\python.exe -m uvicorn app.main:app --app-dir apps/api --reload --host 127.0.0.1 --port 8000
```

Second terminal:

```powershell
npm --prefix apps/web run dev -- --host 127.0.0.1 --port 5173
```

Or, after setup:

```powershell
.\START_CROIX_V43.ps1
```

Open `http://127.0.0.1:5173`.

## Make offline text + vision work with Ollama

Install Ollama, then:

```powershell
ollama pull qwen2.5:7b
ollama pull qwen2.5vl:3b
ollama list
python .\scripts\offline_smoke.py --chat
```

Required `.env` values:

```dotenv
CROIX_OFFLINE_MODE=auto
OLLAMA_ENABLED=true
OLLAMA_BASE_URL=http://127.0.0.1:11434
OLLAMA_CHAT_MODEL=qwen2.5:7b
OLLAMA_VISION_MODEL=qwen2.5vl:3b
```

For a strict test, set **Settings → Offline only**, disconnect the network, keep Ollama running, and ask a text question. See `docs/OFFLINE_CROIX_SETUP.md`.

## Mobile

Croix is an installable PWA and has a Capacitor-ready mobile shell under `mobile/`. A phone cannot reach a backend on the PC through `127.0.0.1`; use a deployed HTTPS API or the PC LAN address while both devices are on the same network.

The repository includes an Android GitHub Actions workflow that builds a debug APK after the project is pushed to GitHub. The source now includes an Android `CroixLocalAI` plugin implementation using the current LiteRT-LM Kotlin API. It loads a user-installed `.litertlm` model, uses GPU with CPU fallback, and exposes text plus image/audio analysis to the web shell.

**Important:** model weights are not bundled because they are multi-gigabyte and have separate distribution terms. A model bundle must be installed/configured on the phone before native offline inference can run. Device compatibility still depends on the selected LiteRT-LM model and hardware.

## Offline media limitation

Text, source retrieval, PDF parsing, image understanding and slide/PDF document generation can be local with the configured runtimes. Offline **image generation** needs a separately installed diffusion backend such as AUTOMATIC1111/Forge. Offline **video generation** needs a separately installed compatible video backend. Phone-only offline image/video generation is not provided by Gemma/Qwen chat models.

## Deployment note

Development can use `AUTO_CREATE_SCHEMA=true`. Production databases should run all Alembic migrations. Protect all provider/OAuth secrets in environment variables or a secret manager; never commit `.env`.

See:

- `docs/OFFLINE_CROIX_SETUP.md`
- `docs/GOOGLE_OAUTH_SETUP.md`
- `docs/CROIX_4.2_ARCHITECTURE.md`
- `mobile/README.md`
- `mobile/GEMMA_ON_DEVICE.md`

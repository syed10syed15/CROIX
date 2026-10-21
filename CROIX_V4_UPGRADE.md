# Croix 4.0 upgrade notes

Base: Croix v3.7.1.

## Added end-to-end features

### Personal Learning Library
- durable per-user source records
- local text extraction for PDF, DOCX, PPTX, text, CSV and code
- zlib-compressed chunk storage
- local/offline retrieval
- automatic retrieval in normal Direct Tutor chat
- source-grounding metadata in chat
- source ↔ learner-topic graph
- curriculum-outline extraction

### Learner intelligence
- universal observation ledger with strength / independence / misconception
- persistent topic learning state
- pending-question / waiting-for-answer state
- recursive root-gap candidate traversal
- deterministic teaching-strategy policy
- learner preference profile
- retention probability and review schedule
- digital-twin summary
- long-term goals and a personalized daily study plan

### Connected learning
- optional Google Classroom + Drive OAuth connector
- course listing
- material listing
- compatible Drive material import into the learning library

### Interaction system
- optional embodied Croix companion
- visible semantic teaching-block labels
- companion states driven by visible learning metadata
- personal-source chips under grounded responses
- persistent pending-answer indicator

### Web/mobile
- installable PWA manifest + icons
- service worker application-shell cache
- mobile safe-area CSS
- responsive new pages
- Capacitor-ready Android/iOS wrapper under `mobile/`

## Existing Croix systems retained

- real authentication
- provider mesh / BYOK
- Groq / Gemini / OpenRouter / NVIDIA / Mistral / DeepSeek / Hugging Face
- cloud/local fallback
- Ollama / llama.cpp / local Whisper
- multimodal fallback
- image/video/PDF/slide generation
- persistent chats + delete
- Knowledge Gaps / Knowledge Graph / Progress
- math verifier / proof lab

## Database

Development automatically creates new tables when `AUTO_CREATE_SCHEMA=true`.

Production migration:

```powershell
cd apps/api
alembic upgrade head
```

Expected revision: `e40advanced01`.

## Validation completed while packaging

- Python module compilation for the API and migration tree
- dedicated Croix 4.0 source-library/adaptive-learning tests
- backend health + API smoke subset
- source upload/search/curriculum/goal/preferences/digital-twin/source-graph endpoint smoke test
- JSX/JS syntax parse using the TypeScript parser
- credential-pattern scan before packaging

A fresh Vite production bundle was not executed in the packaging container because npm dependencies were not available offline. Run `npm --prefix apps/web ci` followed by `npm --prefix apps/web run build` on the target machine before production deployment.

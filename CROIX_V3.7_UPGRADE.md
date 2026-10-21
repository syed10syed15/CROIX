# CROIX v3.7 upgrade notes

## Fixed

- New Chat now creates a distinct backend conversation immediately.
- Switching chats no longer writes the previous transcript into the newly selected conversation cache.
- Conversation lists are no longer truncated to 50 rows by the API.
- Each chat is cached permanently on the device per account until the user deletes it or clears browser storage.
- Added Delete to the conversation `...` menu, deleting both the server record and local device copy.
- Generated image/video/PDF/slide messages continue to survive reload through the per-conversation browser cache.
- Chat transcript scrolling is full-workspace and the composer remains anchored to the bottom, closer to ChatGPT's interaction model.
- Multimodal uploads use a real fallback chain instead of stopping after the first Gemini failure.
- Multimodal extraction now creates a real integer draft event ID so the existing confirmation pipeline remains compatible.

## Multimodal fallback

- Images: Gemini BYOK/server → OpenRouter vision BYOK/server → Ollama local vision → llama.cpp local vision.
- Audio: Gemini BYOK/server → Groq Whisper BYOK/server → local Whisper-compatible server.
- PDF: Gemini when available → local pypdf text extraction.
- 429/503 failures are logged with route information rather than being silently hidden.

## Offline router

- Ollama text route.
- Ollama native image/vision route.
- llama.cpp OpenAI-compatible text and optional vision route.
- Local Whisper-compatible transcription route.
- Routing modes: Auto, Prefer local, Offline only.
- Settings page reports whether the configured local runtimes are reachable.

## Knowledge visualization

- Knowledge graph groups topics by learning domain.
- Prerequisite edges use directional paths.
- Node size reflects interaction count.
- Status styling distinguishes exploring, developing, needs-practice, demonstrated and prerequisite nodes.
- Knowledge Gaps shows graph + pie + bar views; Learning Progress also includes domain and trend views.

## Validation performed while packaging

- Python backend modules compile.
- FastAPI create/list/detail/delete conversation endpoints were exercised against a temporary SQLite database.
- Two distinct conversations were tested to confirm their messages remained isolated.
- Multimodal route logic was tested with a simulated Gemini failure and OpenRouter vision success.
- Offline-only text routing was tested with a simulated local Ollama success.
- All frontend JS/JSX files were parsed/transpiled with TypeScript's JSX parser.

A full Vite production build was not run in the packaging environment because npm registry dependencies were not available there. Run `npm --prefix apps/web ci --ignore-scripts` followed by `npm --prefix apps/web run build` on your development machine for the final production-build check.

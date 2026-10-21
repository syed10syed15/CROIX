# Croix 4.2 architecture changes

- Native Ollama `/api/chat` fallback before OpenAI-compat mode.
- Offline model installation diagnostics and setup script.
- IndexedDB device conversation memory: chats are chunked locally and relevant chunks are supplied as context on future turns.
- Online/offline routing: browser network loss forces the request into Offline Only mode.
- PDF/slide outline generation now respects the selected offline mode.
- Open educational library discovery: Open Library, DOAB and Project Gutenberg links.
- Expanded NVIDIA NIM default text model chain.
- Interactive 3D-style companion: head/eye cursor tracking, blink, tail, pointing and pet reactions.
- Capacitor APK build workflow plus mobile on-device Gemma bridge contract.

Important limitation: the repository does not bundle multi-gigabyte model weights and this environment cannot compile/sign an Android APK because it has no Android SDK. The GitHub Actions workflow can produce a debug APK after the project is pushed to GitHub.

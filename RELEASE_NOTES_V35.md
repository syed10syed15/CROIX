# XENO v3.5 release notes

## Added
- Multi-provider text failover mesh with per-provider model chains.
- Encrypted per-user Bring Your Own API Key storage and management page.
- OpenRouter, NVIDIA NIM, Mistral, DeepSeek, Qwen/DashScope, Hugging Face, Groq, Gemini and custom OpenAI-compatible routes.
- Image/video creation through configurable Hugging Face Inference Providers model chains.
- Local PDF and PowerPoint generation from provider-mesh outlines.
- Multilingual response policy and broader speech locale selection.
- Ten supplied appearance palettes with light and dark variants.

## UI changes
- Transcript scrolls independently while the composer remains visible.
- Removed duplicate sidebar toggle.
- Removed the large in-chat mode/goal/engine/phase/target/policy panel.
- Kept mode selection in the compact top bar.
- Added creative actions under the composer Tools menu.
- Added dedicated API Keys page.

## Security / reliability
- BYOK secrets are encrypted at rest and never returned to the frontend.
- Custom base URLs reject private/internal production addresses; localhost HTTP is development-only.
- Failover respects provider quotas and terms; it does not rotate multiple keys to bypass a provider limit.
- Failed artifact creation restores the user's prompt to the composer.

## Validation performed for this package
- Backend Python compilation.
- FastAPI provider-key / PDF / slides smoke test using an isolated SQLite database and mocked generation.
- Provider model-chain failover smoke test.
- Frontend JSX/JS transpile parse across source files.
- CSS parse.
- ZIP integrity and manifest verification are performed during packaging.

The package environment could not complete a fresh npm registry install because outbound npm DNS/network access was unavailable, so this release does not claim a fresh `npm run build` pass in the packaging environment.

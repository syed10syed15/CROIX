# CROIX 4.4 architecture

The canonical v4.3 FastAPI, SQLAlchemy, React/Vite and Capacitor codebase is retained. The teammate frontend supplied the sources/map visual direction; its mock topic/source records were not imported into application data.

## Request and transaction boundaries

Authentication obtains the learner identity. A per-learner guard serializes model turns independently of SQLite transactions: an OS file lock on SQLite, or a PostgreSQL session advisory lock on a separate autocommit connection. Preferences and missing topic-state reads return transient defaults. Explicit PATCH calls persist them.

Direct chat writes the learner message and an idempotency receipt in a short transaction, commits, retrieves bounded history/source/context, releases the read transaction, then performs inference. Optional learner analysis finishes before final assistant/event writes. A final short commit completes the same receipt. Retrying the same request ID returns the completed response or resumes its pending message. There is no no-op user UPDATE to hold a writer lock while Ollama runs.

The structured planner releases transactions before routing, extraction and model calls. A prepared plan is checkpointed before response generation. A retry after generation failure resumes that plan. A crash during preparation is explicitly rejected for that request ID to avoid applying observations twice; full arbitrary-stage crash resumption remains a limitation. The deterministic mock provider preserves its transaction rollback contract.

SSE returns the committed response in chunks. It is delivery streaming, not live model-token streaming. This preserves replay consistency; stop cancels browser delivery, while server work may finish and be recovered.

SQLite uses WAL, foreign keys, and configurable busy timeout. Use a local disk, not network-synchronized storage. PostgreSQL is recommended for concurrent deployments. The file-lock approach assumes all SQLite workers share the same host and lock directory.

## Routing and evidence

Request-local offline policy reaches the universal provider mesh and structured model router. Server `only` overrides weaker client policy. Auto is cloud first with local fallback; Prefer Local tries local first; Only errors if local capability is unavailable. Ollama uses its native chat API and exact model tags. Health distinguishes installed and currently loaded models. Vision and transcription have separate routes.

The existing evidence ledger, verified symbolic probes, Curious/Exam/Rescue planners, review scheduler and reasoning tools remain. Generated language and assistant memory are not accepted mathematical evidence. Source uploads and imported device conversations do not award mastery. Universal-topic stages are heuristic activity classifications; they are not calibrated mastery probabilities or verified cross-subject grading.

## Sources and graphs

Uploaded originals are retained in an ownership-scoped table. Local extraction precedes chunking/compression. Images/audio use an actual configured analyzer. Office archive expansion and extracted-text sizes are bounded. A lexical index retrieves bounded, source-labelled passages. Source knowledge remains separate from demonstrated learner knowledge. The graph page combines existing learner/prerequisite relationships with source links; it does not claim to infer every concept in an arbitrary textbook.

The graph supports filters, domain collapse, selection, zoom, pan and a minimap through React Flow. The source library supports notes, files, supported public URLs, original download, re-index, preview and extracted-text device copies. Google Classroom/Drive imports use encrypted stored OAuth tokens.

## Device state and native runtime

The sidebar uses one middle scrolling surface. Chat metadata is persisted on the server, or in the device index for local-only chats. Raw device messages and retrieval chunks use IndexedDB; a small recent-message mirror in localStorage provides immediate restoration. Records are account scoped. Extractive summaries are labelled learner statements, not verified facts. Cross-chat context can be disabled; retrieval is bounded and lexical, with no remote embedding service.

Explicit sync imports a separate server conversation with a stable device key and content digest. Same-key/same-content retries replay; changed content returns conflict, preserving both copies. Imported messages never become grading evidence automatically. Native-only guest workspaces remain device scoped until explicitly exported/moved; there is no background cloud upload.

The Android plugin installs verified `.litertlm` packages in app-private storage, lists models, checks storage/RAM, loads/unloads, selects GPU/CPU/NPU backends with supported fallback, and cancels active decoding. SHA-256 is required. Runtime controls are implemented against the official pinned API but require compilation and real hardware acceptance.

The companion is a lazily loaded procedural Three.js model with a 2D fallback. It pauses while hidden and honors reduced-motion preferences. It consumes public teaching metadata, not hidden model reasoning. It occupies measured composer space; geometric non-overlap still needs browser verification.

## Privacy and artifacts

The PWA caches versioned app assets, never API responses or private generated files. Update activation requires a user click. Generated files use signed expiring links and ownership-checked renewal; conversation history restores their metadata. Local browser data is not independently encrypted and should be cleared on shared devices. Provider and OAuth secrets remain server side, encrypted at rest using the configured stable secret.

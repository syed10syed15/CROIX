# CROIX 4.4.0-rc1 — 26 September 2026

This candidate continues the supplied v4.3 codebase. The teammate React prototype was used as a visual/interaction reference; it did not replace the backend, evidence engine or authentication.

## Reliability and local AI

Preferences and topic-state GETs now return transient defaults without inserting records. SQLite uses WAL and a configurable busy timeout; per-learner serialization happens outside SQLite's writer transaction. Required writes are committed before slow model work. Direct and structured chat retries preserve request identity and reuse saved work to avoid duplicate messages/evidence. A concurrency regression test holds simulated local inference open while preferences, conversation reads and explicit writes proceed.

Configuration loads the root and API environment files predictably. Examples no longer repeat conflicting settings. Ollama uses its native chat endpoint with exact model tags, bounded context and useful missing-model errors. Offline Only applies to visible replies and structured inference; Prefer Local can fall back after invalid local structured output. Local status distinguishes server reachability, installed tags and loaded models.

## Shared web/mobile interface

The sidebar has one main scrolling content region and persistent left/right docking. Search, date grouping, pin/archive/rename/delete controls and cached history are integrated. Learning Map has its own React Flow page with real learner/source data, filters and an inspector. The source library supports notes, documents, original downloads, re-indexing, supported URL imports, connected Google material and saved device text.

Full transcripts and incremental retrieval chunks use account-scoped IndexedDB. Memory can be inspected, exported, disabled and cleared. Device-only chats can be explicitly imported into separate server conversations with conflict detection. Markdown includes tables, code copying/highlighting and mathematical notation without executing raw HTML. Exam time, pending state, recovery and safe “Why” metadata persist through the existing workflow.

The supplied official CROIX mark is used for app/PWA/launcher identity. A lazy Three.js companion respects reduced motion and falls back to 2D. The production service worker precaches the hashed app shell without caching authenticated API responses. Native connection settings and an on-device workspace are exposed.

## Security, migration and mobile

The additive `f44release01` migration adds source originals and one-use OAuth attempts, and repairs the historically missing universal-topic migration while preserving existing rows. Google web OAuth adds PKCE and browser binding. Artifact downloads use renewable signed links and persisted ownership records. Android model management includes integrity checking, download progress/cancel, storage/RAM checks, CPU/GPU fallback and model lifecycle controls. Native source and build automation are included; no APK is claimed.

Frontend and Python dependencies flagged by advisory scans were updated and retested. The package contains exact setup/migration instructions, current reports and source hashes. Older versioned reports remain as historical references.

This candidate still has production acceptance gaps. Read `TEST_REPORT.md` and `KNOWN_LIMITATIONS.md`; neither mock provider tests nor Capacitor sync establish live model/device success.

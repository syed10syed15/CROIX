# Known limitations — CROIX 4.4.0-rc1

The requested source ZIP is delivered as a release candidate. The full production acceptance checklist is **not yet signed off**. Automated tests and a successful frontend build must not be read as proof of every real-device or live-provider workflow.

## Environment-blocked verification

- No live Ollama server/model exists in this build workspace. The user's reported Windows Ollama success is useful evidence, but it is not a CROIX integration test run here. Mock-HTTP contracts verify the exact native `/api/chat` request and prohibit cloud calls in Offline Only. `scripts/test_offline_stack.py` performs the real integration test on the user's computer.
- Cloud provider credentials and a Google test account/client configuration were unavailable. Provider failover contracts and OAuth state checks use fakes; real chat, quotas, Google consent/import/refresh/revocation, transcription and image/video generation are not certified.
- Browser launch was blocked by the workspace's socket/process policy. The automatic approval reviewer rejected the browser escalation because sandbox approvals are disabled. No visual screenshots, measured scroll/layout acceptance, screen-reader audit, PWA installation test or WebGL performance result is claimed.
- Android SDK/JDK preparation and Capacitor sync succeeded. Gradle distribution retrieval failed with `java.net.SocketException: Network is unreachable`; native compilation did not complete. No APK, AAB, device install, camera/microphone test, or OPPO A3 Pro benchmark is included.
- Windows PowerShell instructions were reviewed but not executed on Windows. PostgreSQL, Redis, Docker deployment, production TLS/cookie behavior and a restored live user database were not tested in this workspace.

## Implementation boundaries

- Native Android AI is implemented in Kotlin against LiteRT-LM 0.17.1 but remains compiler/device-unverified. iOS native inference and an IPA are not implemented. The shared web shell is portable; the Android plugin is not an iOS bridge.
- Native Google system-browser/deep-link OAuth is not complete. The implemented connector is the same-browser web flow. Google login is not an alternative to CROIX account authentication in this candidate.
- Offline-only native workspaces support local chat/history/context and cached source text. They do not embed FastAPI, the symbolic verifier, full learner analytics, source extraction or PDF/slides generation. Those workflows need a reachable compatible server.
- Streaming emits the safely committed reply through SSE. In some routes it chunks a completed model response rather than providing upstream token-by-token inference. Cancel stops the client/native request; a server turn already running can finish and be recovered by request ID.
- Common failed-generation retries resume a saved prepared plan. A process crash during preparation before a resumable plan is stored returns a conflict instead of replaying grading. Automatic recovery from every possible crash stage is not implemented.
- Routing has provider capability definitions, local/cloud order, finite retries and trace records. It is not a durable per-model cooldown/health scheduler or an enforced cost ceiling. Quotas, regional availability and free tiers are provider-controlled.
- Source and device retrieval use bounded lexical matching, not semantic embeddings. Memory summaries are extractive and labelled unverified. Saved source copies contain extracted text, not a full offline copy of every binary original.
- The source layer shows owned sources and recorded topic links. It is not a fully extracted source concept/prerequisite graph. The learner graph and source knowledge remain separate; reading a source does not establish mastery.
- Universal subject tracking is heuristic; domain-independent grading, calibrated mastery probabilities, causal root-gap certainty and optimal pedagogy are not established. Preserve the measured-versus-unknown distinction in UI and reports.
- The companion is a procedural Three.js character with a 2D fallback, not a rigged production animation asset. Hardware performance, overlap at all viewport sizes and all semantic gestures need device/visual acceptance.
- Source parsing is bounded but in-process. Signature checks are not a complete malware/image decoder validation pipeline. Large document extraction and many concurrent learners need workload testing and background processing.
- Some personalization/feedback UI remains local preference state rather than an evaluated learning-policy update. Semantic teaching blocks cover the existing teaching metadata, not every future block in the roadmap.
- Data-backed analytics depend on available measured events; this candidate does not invent history for a new user. Existing training/evaluation scripts are retained, not evidence of a newly trained production model.
- A saved chat imported from a device creates a separate server conversation and does not automatically replace the local copy or upload raw attachments. Resolve/edit conflicts explicitly; there is no automatic bidirectional merge engine.

See `docs/ACCEPTANCE_MATRIX_V44.md` for the scope of each check and `DATA_MIGRATION.md` before upgrading an existing installation.

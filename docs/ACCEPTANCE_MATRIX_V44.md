# Acceptance matrix — CROIX 4.4.0-rc1

**Status definitions:** Tested means the described automated/API scope passed. Implemented means code exists but its live/visual/device acceptance remains open. Partial means a requested capability is incomplete. Blocked means an attempted gate could not run in this environment. The candidate is not fully production-approved.

| Requested acceptance | Current evidence and status |
|---|---|
| Backend and frontend start | **Tested**: 14-check loopback Uvicorn/Vite smoke, synthetic database and mock model |
| Production frontend build | **Tested**: Vite production output and generated service-worker syntax |
| Register/login | **Tested** through API tests; browser/native cookie experience unverified |
| New/separate/persistent chats | **Tested** API, replay, persisted planner state and frontend recovery; no claim of every crash-stage recovery |
| Delete / archive / rename / pin | **Implemented**, API metadata tests and device-cache tests; full visual workflow unverified |
| Full-height sidebar scroll | **Implemented** one scroll container; 10/100/1000-item jsdom checks passed; geometry unverified |
| Left/right sidebar and saved preference | **Implemented**, callback/storage restoration code; viewport transition unverified |
| Dedicated Learning Map / real learner data | **Implemented** dedicated React Flow route with API data, filters and inspector; visual acceptance blocked |
| Source library / retrieval | **Tested** owned notes, originals, reindex and existing retrieval contracts; all file formats not live-certified |
| Device chunks / prior context | **Tested** relevance, deduplication, account scope, opt-out, delete, unverified provenance |
| Source graph versus learner graph | **Implemented/partial** separate owned sources/topic links; full source concept extraction is not implemented |
| Google OAuth configurable | **Tested** PKCE/state/browser binding; real Google callback/token/import unrun; native deep links incomplete |
| Classroom/Drive errors | **Implemented** config/permission/expired-credential errors; no live account trial |
| Online chat | **Tested contract** failover/errors; live credentials unavailable |
| Offline Ollama chat | **Tested contract** native loopback endpoint/exact tag; user-computer live test supplied, not run here |
| No SQLite lock during slow generation | **Tested** concurrent preferences/conversation reads and writes while simulated inference waits |
| Offline Only no cloud model call | **Tested** visible and structured routing, including invalid local JSON; cloud-backed source routes reject before HTTP |
| Image / audio / PDF input | **Implemented**, validation/provider contracts and confirmation behavior; live multimodal models/permissions unverified |
| Online image/video generation | **Implemented integration**, requires configured provider/quota; no live generation claim |
| PDF / slides generation | **Implemented** existing builders; owned PDF generation/download/history regression passed; full rendered output QA not performed |
| Curious / Exam / Rescue and learner evidence | **Tested** inherited API/planner/verifier regressions; universal pedagogy remains heuristic |
| Goals / review / Understand Me / analytics | **Implemented** existing workflows retained and state/API regressions pass; full visual/mobile parity unverified |
| Semantic blocks / dynamic teaching UI | **Partial** existing metadata-driven teaching UI, mathematical Markdown and map; not every proposed block type |
| Character on/off / cursor / reduced motion | **Implemented** lazy 3D and 2D fallback, visibility/reduced-motion policy; WebGL/device tests blocked |
| Companion never obstructs content | **Implemented layout intent**, no measured multi-viewport proof |
| PWA installation / offline reload | **Implemented** build-generated precache and update prompt; real browser installation/reload acceptance blocked |
| Android model management | **Implemented** Kotlin code, exact runtime API checked; Gradle/device execution blocked |
| Android app / debug APK | **Blocked** Gradle distribution network failure; no APK or AAB produced |
| Shared major mobile workflows | **Partial** shared web routes; native-only mode has explicit server-dependent limits |
| Native Google / iOS offline inference | **Incomplete** native deep-link authentication and iOS model bridge not implemented |
| Migrations / existing data | **Tested** recognized synthetic populated/unversioned SQLite upgrade paths; backup-first script; real user restore and PostgreSQL unrun |
| Security / secrets | **Tested controls** ownership, output rendering, state binding; zero known dependency advisories; final local credential-pattern scan; not an independent security audit |
| Regression suites | **Tested** 227 backend + 20 frontend; two nonfatal Python dependency deprecation warnings |
| Performance / accessibility / visual QA | **Partial/blocked** semantic controls, reduced motion and bounded context implemented; no real browser/device certification |

## Feature prerequisites

| Feature | Internet | Credentials | Downloads / hardware / service |
|---|---|---|---|
| Web account, server history and learner state | Only if API is remote | CROIX account (demo mode is development-only) | FastAPI plus SQLite/PostgreSQL |
| Ollama text / vision | No after models are installed | None for loopback | Ollama daemon; exact Qwen text/vision tags; sufficient RAM/compute |
| Android offline text / supported image/audio | No after installation | Token only if model publisher requires it during download | Compatible verified `.litertlm`, supported Android runtime and device memory |
| Cloud chat / structured analysis | Yes | Supported provider key or learner BYOK | Provider model availability, quota and possibly payment |
| Cloud speech / vision | Yes | Provider credential | Supported format/model and microphone/camera permission when captured |
| Local transcription | No after setup | Depends on local server | Configured local Whisper-compatible service and downloaded weights |
| Local source extraction / retrieval | No when API is local | CROIX account | API parser dependencies; original file; PDF scans need actual OCR/vision support |
| Device transcript/context/saved source text | No | Device workspace/account scope | Browser/WebView IndexedDB storage; initial app shell cached |
| Google Classroom / Drive | Yes | Google OAuth client + consented account | Allowed scopes and web callback; native deep-link flow incomplete |
| Open Books search / URL import | Yes | Usually none for supported public publishers | Publisher availability/license; selected material can be retained locally |
| PDF / slides creation | Depends on content route | Cloud key only if a cloud model is selected | Reachable API; reportlab/python-pptx; local model for fully local content |
| Image / video generation | Yes for cloud, no for installed local backend | Provider key for cloud | Actual generative image/video backend; chat models alone do not provide it |
| 3D companion | No after shell assets cached | None | WebGL/GPU; falls back to 2D, reduced motion available |
| PWA install | Initial HTTPS access; localhost exception for development | Normal CROIX auth for server workflows | Supported browser; cache/storage capacity |
| Android build | Yes for missing packages/Gradle/Maven artifacts | Signing credentials only for private release signing | Node LTS, JDK 21, SDK 35, Gradle; no model weights bundled |
| Training / fine-tuning | Depends on dataset/model access | Explicit opt-in/access rights | Separate model/data downloads, substantial compute and evaluation; disabled by default |

# Source and impact audit — 4.4 candidate

## Inputs and baseline

The canonical source is the supplied `Croix-Universal-Learning-Engine-v4.3-Final-Web-Mobile(6).zip`. The uploaded `frontend(7).zip` is the teammate design donor. The engineering brief, two WhatsApp UI screenshots and three PNG references (including the official logo) were inspected. Source artifact hashes and the final delta are recorded in `audit-v44/source-delta.json`. No independent traceback file was supplied beyond the error description and terminal/configuration context; the shown health and tags commands themselves succeeded.

The donor is a React/TypeScript interface prototype with mock data; replacing CROIX with it would discard server ownership, learner evidence and real persistence. Its source-card/detail and dedicated graph interaction were adapted to CROIX API routes. The sidebar references established one full-height scrolling region and a persistent footer. The supplied logo was retained.

## Dependency and impact decisions

| Subsystem | Finding and dependent behavior | Action |
|---|---|---|
| SQLite / sessions | GET defaults flushed rows; learner writer lock could span slow provider inference | Transient read defaults, explicit persistence, WAL/busy timeout and external per-user guard; commit boundaries covered by concurrency/retry tests |
| Chat pipeline | Commit-before-inference affects retries, grading and SSE persistence | Pending receipt and prepared-plan recovery; no silent replay of unknown preparation state |
| Router | Direct/structured paths and helpers could apply different offline policy | Propagate request scope; server Only wins; native Ollama contract and no-cloud tests |
| Frontend persistence | Small localStorage history and asynchronous navigation could lose or mix visible state | IndexedDB transcript store, request recovery, scoped memory and conservative sync/import |
| Sidebar / graph | History scroll was isolated; graph was not a dedicated full workflow | Shared scroll region, dock persistence, real-data dedicated map and source inspector |
| Sources | Missing original retention and incomplete device access | Additive original table, extraction before writes, owned CRUD/download, saved text and offline removal |
| Authentication / Google | State lifecycle and native behavior needed explicit boundaries | One-use PKCE/browser binding for web; native deep-link limitation documented |
| Generated artifacts | Public files lacked consistent ownership/history | Signed URLs, owned renewal and persisted message/event references; no guessed legacy owner |
| Android | Native runtime/version, model management and build reproducibility needed verification | Pinned runtime source, hash/atomic download/lifecycle controls, native project and portable build script; compiler/device gates remain open |
| Dependency security | Advisory scans found outdated web/Python packages | Patched package sets, locked web install, repeated suites and advisory scans |

## Preservation

The v4.3 API/evidence/planner/proof/curriculum/training structure remains. Existing tests are retained; migration-head expectations were updated to the additive revision. Historical documents and internal `xeno` identifiers remain where they are compatibility contracts (environment keys, persisted roles, database values, older artifact names). Visible application branding uses CROIX. Working original databases, provider secrets and generated user files are never included in the release ZIP.

## Assessment

The core database/Ollama integration defects have code fixes and controlled regression evidence. The release is not a blanket claim that all 53 requested roadmap sections are finished. Current boundaries and incomplete native/live/visual work are explicitly tracked in the acceptance matrix and root limitations report.

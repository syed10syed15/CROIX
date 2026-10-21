# Test report — CROIX 4.4.0-rc1

Recorded 26 September 2026, Linux / Python 3.12 / Node 24.19.0. The supplied CROIX v4.3 repository is the baseline. Tests use synthetic learners and disposable databases. No live user database was modified.

## Current executed gates

| Gate | Result | Scope |
|---|---|---|
| Backend pytest | 227 passed; 2 nonfatal dependency deprecation warnings | Existing regressions plus local concurrency, retries, source ownership, OAuth binding, import conflicts and offline routing |
| Frontend Vitest | 20 passed across 5 files | Sidebar 10/100/1000 items, learner flows, retry/upload confirmation, device isolation/memory and Markdown safety/copy |
| Frontend ESLint | Passed, zero warnings | Configured JS/JSX correctness rules |
| Production Vite build | Passed | Vite 8.3.1; PWA precache generated; service worker syntax checked |
| Real loopback API + Vite HTTP smoke | 14 checks passed | Actual processes with the mock language provider, not browser automation |
| Capacitor TypeScript config | Passed | `npm run typecheck` in mobile |
| Android project + sync | Passed | Native project exists, assets copied, plugin installed; not Kotlin compilation |
| npm advisory scan, web | Zero known advisories | Includes development dependencies, point-in-time registry result |
| npm advisory scan, mobile | Zero known advisories | Node/Capacitor package dependencies, not Maven/Gradle libraries |
| Python advisory scan + dependency consistency | No known vulnerabilities; pip check passed | Installed Python environment; not code/security certification |
| ZIP integrity / manifest / local credential-pattern scan | See artifacts/package-audit.json | Final packager verifies CRC, all file hashes, required files and excluded private/cache paths |

The web build reports a chat-route chunk above 500 KB. The map and 3D engine are separate lazy chunks, but this warning remains a performance task; no measured mobile-load claim is made.

## Important regression evidence

The slow-local-generation test asserts that the SQLAlchemy session is outside a transaction at inference time, then simultaneously reads preferences/topic state/conversations and performs a preference update/new-conversation write. The test completes without a database-lock exception and verifies an exact request replay adds no duplicate user message.

Offline contracts assert that native Ollama calls use `http://127.0.0.1:11434/api/chat`, and that configured cloud providers and internet probes are not used in Offline Only. Both valid and invalid local structured output are tested; Prefer Local may use a cloud fallback while Only cannot.

Other release tests exercise failed direct-turn recovery, resuming the structured prepared plan, owned source originals and signed PDF artifact persistence, PKCE/browser-cookie binding, and idempotent device conversation imports. Migration tests check populated/unversioned recognized schemas and the new Alembic head. These are controlled regression tests, not live hardware/provider trials.

The frontend's 1000-chat test checks rendering/load-more and a single scroll container in jsdom. It does **not** measure scrolling, visual overlap or responsive geometry in a real browser. The account-switch test specifically covers asynchronous writes that finish after the current account changes.

## Failed/blocked build attempts

- Browser automation: Chrome/agent-browser startup failed on prohibited socket/process operations. Automatic approval rejected escalation because sandbox approvals are disabled. Therefore no screenshots, PWA installation or pixel/accessibility acceptance was obtained.
- Android: SDK Platform 35, Build Tools 35 and JDK 21 were prepared; Gradle wrapper distribution download failed with `java.net.SocketException: Network is unreachable`. Compilation did not start successfully. No debug APK or signed release artifact exists.
- Earlier pre-fix test/audit failures were repaired. The current executed suite result above supersedes earlier reports; blocked checks remain blocked, not passed.

## Not executed

Live Ollama inference; live provider/quota/performance benchmarks; Google consent, course import and token lifecycle against a real account; physical Android install/inference/permissions/backgrounding; native Google deep links; iOS; Windows execution; PostgreSQL/Redis/Docker production deployment; real-user restore; large-load and independent security testing. Full acceptance remains open.

Reproduce with `python -m pytest tests/backend -q`, `npm test`, `npm run lint`, `npm run build`, `python scripts/smoke_local.py`, and the device/local setup guides. Run `python scripts/test_offline_stack.py` on the actual Ollama computer, including a Wi-Fi-disconnected trial. Do not treat the mock smoke as that trial.

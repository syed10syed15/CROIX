# Security and privacy — CROIX 4.4 candidate

This is an engineering review and tested control inventory, not a penetration-test certification. Current dependency results and execution limits are recorded in TEST_REPORT.md.

## Controls in this release

- Source details, original downloads, chats, imported device history and artifact records are scoped to the authenticated learner. Ownership rejection is covered by backend tests.
- Generated artifacts use expiring HMAC-signed download links. The owning learner can request a renewed link. Treat a signed URL as a bearer credential; anyone holding it can download until expiry. Do not log URL query strings at the reverse proxy.
- Provider keys and Google refresh/access tokens are encrypted with the configured server secret. OAuth uses S256 PKCE, short-lived single-use state and a same-browser HttpOnly state cookie. Changing the encryption secret makes saved credentials unreadable.
- Conversation imports have a content digest and an idempotency key. A changed repeat is rejected with 409; an import does not overwrite another chat or create mastery evidence.
- Device transcripts, reference text and retrieval chunks are account-scoped. In-flight writes retain their original account scope. Device storage is not encrypted by this web app; protect the device/browser profile and clear saved data on shared machines.
- Model output is rendered as Markdown without executing raw HTML. Remote images authored by a model become links, avoiding automatic tracking requests. KaTeX uses `trust: false`; fenced code is highlighted, not executed.
- Source uploads have byte/text limits, compressed document expansion limits and ownership checks. Public URL import is restricted to supported HTTPS educational publishers and checks redirect destinations. It is not a general web crawler.
- Native model downloads require HTTPS and a SHA-256, keep files in private app storage, restrict redirects, and use atomic replacement. A correct hash only establishes integrity against the supplied hash; obtain both from a trusted publisher.
- Offline Only propagates through the model mesh and structured router and blocks online book/source/Google operations. It is not an operating-system firewall; embedded browser services, the OS and other apps are outside this guarantee.
- Training capture defaults to disabled and requires both server and learner opt-in. Uploaded/reference/model-generated text is not automatically proof of learner mastery.

## Deployment requirements

Use HTTPS, explicit trusted CORS origins, secure cookies, stable random secrets, `ALLOW_DEMO_USER=false`, and `AUTO_CREATE_SCHEMA=false` in production. Keep database/files outside the public document root. Back up the database and generated artifact directory together. Apply the additive migration before serving traffic. PostgreSQL is recommended for multiple users; SQLite remains suitable for a local single-user installation.

Use a reverse-proxy request-size limit and rate limits. File parsers and inference still run in the application process; hostile document processing is not isolated in a sandbox. The code does not provide malware scanning, encrypted client-side IndexedDB, a managed secrets vault, or a completed independent security review. Native Google deep-link authentication and device permission behavior remain release gates.

Dependency audit results are point-in-time advisory checks, not a guarantee that the software has no vulnerabilities. `npm audit`, `pip-audit`, and the local package credential-pattern scan cover different risks. The ZIP intentionally excludes real environment files, databases, model weights, generated learner files, signing keys and dependency/build caches.

## Legacy data

Previously generated public files may not have a reliable owner record. This candidate does not guess ownership or publicly expose the directory. Keep the files in a backup; associate them with a verified owner before generating new links. Original bytes cannot be reconstructed for old sources where v4.3 retained only extracted text.

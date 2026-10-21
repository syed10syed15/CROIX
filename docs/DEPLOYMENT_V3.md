> Historical v3.1 reference. For current behavior and validation use [Architecture](ARCHITECTURE.md), [Implementation status](IMPLEMENTATION_STATUS.md), and [Testing](TESTING.md). Some features and claims below are superseded.

# Deployment Plan

## Backend
FastAPI can deploy to Railway/Render/Docker. Configure PostgreSQL, Redis, JWT secret, CORS frontend origin, Groq/Gemini secrets, production cookie security, and disable demo user. Run Alembic before serving traffic.

## Frontend
Deploy `apps/web` as a Vite static app (Cloudflare Pages/Vercel/etc.). Build command: `npm run build`; output: `dist`; configure `VITE_API_URL=https://<api>/api/v1` and `VITE_REQUIRE_AUTH=true`.

## Formal verifier
Do not enable a public Lean verifier merely because a Lean binary exists. Run formal checking in a dedicated restricted worker/container and enforce proof-size/time/resource limits.

## Release gates
1. backend tests pass
2. frontend source parse/build passes in CI
3. Alembic upgrade succeeds on empty staging DB
4. offline benchmark has no regression failures
5. live Groq/Gemini smoke tests pass using staging secrets
6. CORS/cookie/auth/SSE/multimodal smoke tests pass from deployed frontend

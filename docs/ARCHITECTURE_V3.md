> Historical v3.1 reference. For current behavior and validation use [Architecture](ARCHITECTURE.md), [Implementation status](IMPLEMENTATION_STATUS.md), and [Testing](TESTING.md). Some features and claims below are superseded.

# Xeno Math Multi-Engine v3 Architecture

```text
                              XENO SaaS WEB
                    React/Vite • black + polished gold
                                  │
               HTTPS JSON • Bearer JWT • SSE • multipart
                                  │
                             FASTAPI API
                                  │
        ┌─────────────────────────┼─────────────────────────┐
        │                         │                         │
   Auth / CORS              Deterministic Router      Operational layer
 JWT + refresh             mode + target + phase     rate limits / usage
        │                         │                         │
        │           ┌─────────────┼─────────────┐           │
        │           ▼             ▼             ▼           │
        │    CuriousEngine    ExamEngine    RescueEngine     │
        │    deep diagnosis   1/1/direct    fast recovery    │
        │           └─────────────┼─────────────┘           │
        │                         ▼                         │
        │               Shared Learner Intelligence        │
        │      mastery • confidence • evidence • gaps       │
        │      misconceptions • PASS/FAIL • anti-repeat     │
        │                         │                         │
        │       ┌─────────────────┼─────────────────┐       │
        │       ▼                 ▼                 ▼       │
        │  Knowledge graph   Diagnostic bank    Math verifier│
        │  200+ skills       130+ probes        SymPy        │
        │       │                 │                 │       │
        │       └─────────────────┼─────────────────┘       │
        │                         ▼                         │
        │                    Model Router                   │
        │       ┌─────────────────┼─────────────────┐       │
        │       ▼                 ▼                 ▼       │
        │ GPT-OSS 120B       Qwen 3.8 27B      Gemini 3.5   │
        │ Groq reasoning     Groq structured    multimodal   │
        │       └─────────────────┼─────────────────┘       │
        │                         ▼                         │
        │         optional future Xeno Math adapter         │
        │     OpenAI-compatible local inference endpoint    │
        │                                                   │
        ├──────────────► PostgreSQL ◄───────────────────────┤
        │                durable state                       │
        └──────────────► Redis                               │
                         rate-limit/ephemeral state
```

## Ownership invariant
Gemini/Groq models interpret language and propose content. Xeno owns learner state, engine policy, mode/target persistence, diagnostic progression, anti-repeat logic, and symbolic/formal verification.

## Cross-engine transfer
The three engines read and write the same `Mastery`, `Evidence`, `MisconceptionProfile`, diagnostic-attempt, intervention, conversation, and learning-event records. Switching engines changes pedagogy—not the student's accumulated knowledge state.

# XENO Demo Direct LLM Mode

This build adds a reversible hackathon/demo switch that bypasses XENO's pedagogical planner **for the learner-facing chat reply only**.

## Enable for the demo

In the project-root `.env` set:

```env
LLM_PROVIDER=router
XENO_DEMO_DIRECT_LLM=true
GROQ_API_KEY=your_real_groq_key
GEMINI_API_KEY=your_real_gemini_key
GROQ_REASONING_MODEL=openai/gpt-oss-120b
GEMINI_CHAT_MODEL=gemini-3.8-flash
```

Restart the API after changing `.env`.

## Behavior

`POST /api/v1/chat` and the buffered `/api/v1/chat/stream` path use:

1. Groq GPT-OSS reasoning model first.
2. Gemini chat model only if Groq fails before producing the response.
3. No OpenAI or XENO-local provider in this direct-demo path.
4. Recent XENO conversation messages are included as context.
5. The existing planner/evidence/diagnostic pipeline does not author or rewrite the visible response.

The response contract remains compatible with the existing frontend. `engine` is `demo_direct_llm`, `phase` is `demo_direct`, and `delivery` records the provider/model used.

## Restore normal XENO intelligence

Set:

```env
XENO_DEMO_DIRECT_LLM=false
```

and restart the API. The original v3.3 planning/evidence pipeline is unchanged and becomes active again.

## Important demo limitation

Direct-demo responses are generated language and are marked `unverified_generated_language`. Do not describe Demo Direct Mode as XENO's full learner-intelligence architecture. It is a temporary presentation-stability path while the intelligence layer is developed further.


## This combined build

This package keeps the upgraded real-authentication/ChatGPT-style frontend from the current XENO build. Only the reversible demo-direct backend path was added; the existing normal learner-intelligence pipeline remains available when the flag is false.

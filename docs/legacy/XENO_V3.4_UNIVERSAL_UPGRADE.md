# XENO v3.4 — Universal Learning Demo Upgrade

This build extends the existing XENO v3.3 Real Auth + Direct Demo project without removing the original mathematics learner engine.

## What changed

- Direct learner-facing answers still use the Groq -> Gemini demo route when `XENO_DEMO_DIRECT_LLM=true`.
- Images, PDFs, and audio can be selected from the composer and, in direct-demo mode, receive an immediate XENO answer after Gemini extracts the attachment content.
- Multimodal transient retries use longer exponential backoff.
- Every educational chat is analyzed into a personalized cross-subject learning topic.
- Personalized topic records include domain, current knowledge gap, suggested prerequisites, interaction counts, learning status, and a learning-stage indicator.
- Knowledge Gaps is now built from the user's own conversations rather than the fixed mathematics curriculum while direct-demo mode is active.
- Learning Progress is cross-subject and personalized.
- Diagnostics displays general topic-level knowledge-gap signals.
- The sidebar learning tools are always reachable; tablet/mobile uses a drawer at <=1024px; desktop always exposes a sidebar expand/collapse toggle.
- The original math curriculum, evidence engine, planner, diagnostics, proof tooling, and normal pipeline remain available when direct-demo mode is disabled.

## Important interpretation

The universal `stage_score` is a learning-stage indicator, not a validated mastery probability. A learner asking a question does not prove mastery. `demonstrated` is reserved for turns where the learner actually supplies reasoning or a solution that the analyzer classifies as a demonstration.

## Recommended local demo settings

```dotenv
LLM_PROVIDER=router
XENO_DEMO_DIRECT_LLM=true
UNIVERSAL_LEARNING_ENABLED=true
GEMINI_MAX_RETRIES=4
```

Keep `GROQ_API_KEY` and `GEMINI_API_KEY` in the root `.env` only.

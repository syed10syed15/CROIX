# Croix 4.0 architecture

## Core loop

```text
STUDENT MESSAGE
      ↓
conversation context
      ↓
learner memory + preferences
      ↓
persistent topic state
      ↓
personal source retrieval
      ↓
root-gap / strategy context
      ↓
capability router
      ↓
cloud or local specialist model
      ↓
visible response
      ↓
semantic teaching blocks
      ↓
universal evidence extraction
      ↓
learner graph + retention schedule
```

## Two knowledge systems

### Source graph

Facts/content available in saved learning material.

### Learner graph

Evidence about what the learner appears to understand, misunderstand, practice or demonstrate.

A source can connect to a learner topic through `source_topic_links`, but source ingestion never raises learner stage by itself.

## Database additions

- `learning_sources`
- `source_chunks`
- `source_topic_links`
- `learning_goals`
- `learner_preferences`
- `topic_learning_states`
- `universal_observations`
- `connected_apps`

## Evidence hierarchy

Universal learner classification now records:

- question
- confusion
- practice
- demonstration
- evidence strength
- independence estimate
- misconception
- classifier confidence

A question alone remains weak evidence. Independent explanation / transfer is expected to produce stronger evidence.

## Persistent tutoring state

Every personalized topic can keep:

- stage
- current gap
- root-gap candidate
- difficulty
- waiting-for-answer flag
- pending question
- pending answer
- last teaching strategy
- successful / failed attempts
- confidence indicator
- retention strength
- next review time

## Teaching strategies

Initial deterministic strategy policy supports:

- explain then check
- example then explain
- analogy then example
- visual example
- tiny example
- analogy then hint
- exam repair
- exam drill
- evaluate answer
- evaluate fast
- challenge transfer

The LLM receives this state as policy context; it does not invent learner evidence from its own response.

## Retention

Croix uses a bounded exponential retention heuristic based on topic state and elapsed time. It is a study-planning aid, not a validated cognitive diagnosis.

## Source library

Text extraction supports:

- PDF via pypdf
- DOCX via python-docx
- PPTX via python-pptx
- text/Markdown/CSV/code directly

Chunks are compressed with zlib and stored as base64 in the database. Retrieval is local and deterministic using token/cosine overlap so it works without an embedding API.

This can later be replaced or supplemented by local embedding models (BGE/Nomic) without changing the public API.

## Connected Classroom

Google OAuth is optional. When configured it can:

- list Classroom courses
- list Drive-backed Classroom materials
- import compatible Drive materials into the Croix learning library

Tokens are encrypted at rest using the same stable encryption service used for BYOK credentials.

## Offline model router

Inherited + integrated routes:

- Ollama text
- Ollama vision / Qwen-VL
- llama.cpp text/vision
- local Whisper-compatible transcription
- pypdf local PDF extraction

The personal source library and retrieval path are local, so offline local-model answers can still use saved study material.

## Mobile architecture

### PWA

The web frontend has a manifest, icons, service worker, safe-area CSS and responsive layouts.

### Capacitor

`mobile/` contains a Capacitor-ready wrapper. Android Studio / Xcode must still perform the platform build/signing steps.

### Offline mobile AI limitation

Croix does not ship multi-gigabyte native model weights inside this ZIP. On mobile, full offline generation requires either:

- a reachable Croix backend/local runtime on the LAN, or
- a later device-specific native/WebGPU model package.

This limitation is explicit so the source does not pretend cloud calls are offline.

## Optional embodied tutor

The companion is deliberately optional. Character state is driven by visible metadata such as:

- generation in progress
- pending answer
- Rescue mode
- retrieved source grounding
- semantic visible response blocks

It never displays hidden model reasoning.

## What is still research / future work

The following are intentionally not claimed as finished production systems:

- scientifically calibrated mastery probabilities
- native on-device mobile LLM weight packaging
- institution-wide teacher/class analytics and consent workflows
- full semantic vector retrieval at very large scale
- universal interactive simulations for every discipline
- neural LMCompress codecs in the production storage path

Croix 4.0 provides extension points for these rather than making unsupported claims.

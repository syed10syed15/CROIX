# Provider setup and capability dependencies

Configure only providers you intend to use. Empty server keys skip their routes; learners can use the existing per-account encrypted BYOK settings. Model IDs are configurable, not a promise of free access or available quota. Provider/model availability changes; test the selected ID against your account before a demo.

| Capability | Online route | Local route / dependency |
|---|---|---|
| Text, reasoning, coding | Groq, Gemini, OpenRouter, NVIDIA, Mistral, DeepSeek, Qwen or configured compatibility provider | Ollama / llama.cpp; native Android LiteRT-LM |
| Structured learner analysis | Existing task router with JSON schema validation | Local text model must return valid schema JSON; invalid output is rejected |
| Image understanding | Configured vision-capable provider | Installed compatible Qwen-VL/Ollama or native model |
| Audio transcription | Configured Gemini/Groq-compatible transcription | Local Whisper service or capable native model |
| Source retrieval | Local extraction and lexical retrieval | No embeddings provider is required |
| PDF / slides | Selected permitted text model creates outline | Python document renderers run locally; still needs a text route for outline |
| Image generation | Configured Hugging Face/provider and model access | Separate local diffusion API |
| Video generation | Configured supported media provider/model access | Separate local video bridge |
| Open books / Google imports | Internet, and Google credentials for private materials | Previously saved extracted text remains available locally |

The provider catalog and task routes remain extensible. Existing adapter backoff and independent-provider fallback are retained; they do not rotate accounts to bypass quota. A complete durable per-model health/cooldown/cost/context-window registry is **not** implemented in this candidate; route attempts and local status are the current diagnostics.

## Model verification performed on 2026-09-26

Official sources were consulted for Ollama Qwen2.5-VL, Gemma 4 E2B/E4B, LiteRT-LM 0.17.1, Gemini 3.8 Flash, Groq GPT-OSS/Qwen structured routes and the NVIDIA Nemotron family. This verifies documented identifiers/capabilities, not account availability or successful inference. In particular Gemma 4 is present in Google's current documentation; it was not replaced with an older family based on an outdated assumption.

- <https://ollama.com/library/qwen2.5vl>
- <https://ai.google.dev/gemma/docs/core/model_card_4>
- <https://developers.google.com/edge/litert-lm/android>
- <https://github.com/google-ai-edge/LiteRT-LM/releases/tag/v0.17.1>
- <https://ai.google.dev/gemini-api/docs/models/gemini-3.8-flash>
- <https://console.groq.com/docs/models>
- <https://docs.nvidia.com/nim/large-language-models/latest/supported-architectures.html>

No paid live provider requests were made during this release validation. `scripts/live_provider_smoke.py` is an opt-in live test, not part of the offline regression suite. Review its model selection and possible usage costs before running. The monthly budget setting reports estimates; it does not enforce a hard spending cap.

# Croix Offline Capability Router

Croix v3.7 supports three routing modes, selectable in **Settings → General**:

- `Auto`: cloud/BYOK providers first, then local models if cloud routes fail.
- `Prefer local`: local models first, with cloud fallback when local routes are unavailable.
- `Offline only`: no cloud LLM or multimodal provider is called.

The selection is stored in the browser and is sent with chat and upload requests.

## Ollama — easiest Windows path

Install Ollama, then download a local text model:

```powershell
ollama pull qwen2.5:7b
```

For a lower-memory device:

```powershell
ollama pull qwen2.5:3b
```

Set:

```dotenv
OLLAMA_ENABLED=true
OLLAMA_BASE_URL=http://127.0.0.1:11434
OLLAMA_CHAT_MODEL=qwen2.5:7b
```

Croix talks to Ollama's local OpenAI-compatible `/v1/chat/completions` interface for text.

## Local vision — Qwen-VL through Ollama

Install a vision-capable model available in your Ollama installation and put its exact local model tag in:

```dotenv
OLLAMA_VISION_MODEL=qwen2.5vl:3b
```

The model name is intentionally configurable because local model catalogs change. Croix sends image bytes to Ollama's local `/api/chat` image interface. If the configured tag is not installed, the route fails safely and Croix moves to the next allowed route unless Offline only is selected.

## llama.cpp

Start an OpenAI-compatible llama.cpp server, then configure:

```dotenv
LLAMACPP_ENABLED=true
LLAMACPP_BASE_URL=http://127.0.0.1:8080/v1
LLAMACPP_CHAT_MODEL=local-model
LLAMACPP_VISION_MODEL=local-model
```

The vision route requires a llama.cpp build/model setup that supports multimodal OpenAI-compatible image input.

## Local Whisper / whisper.cpp

Run a local transcription server exposing an OpenAI-compatible `/v1/audio/transcriptions` endpoint, then set:

```dotenv
LOCAL_WHISPER_ENABLED=true
LOCAL_WHISPER_BASE_URL=http://127.0.0.1:8081/v1
LOCAL_WHISPER_MODEL=whisper-1
```

Audio routing becomes:

```text
Prefer/Offline-only: local Whisper → transcript
Auto: Gemini → Groq Whisper → local Whisper
```

## Multimodal routes

```text
IMAGE
  prefer/only → Ollama Qwen-VL → llama.cpp vision
  auto        → Gemini → OpenRouter vision → Ollama Qwen-VL → llama.cpp vision

AUDIO
  prefer/only → local Whisper
  auto        → Gemini → Groq Whisper → local Whisper

TEXT PDF
  cloud routes when available
  → local pypdf extraction fallback

TEXT CHAT
  prefer/only → Ollama → llama.cpp → compatibility local endpoint
  auto        → BYOK/cloud mesh → local routes
```

## Fully offline test

1. Start the Croix backend and frontend locally.
2. Start Ollama and ensure the configured local model is installed.
3. In Croix open **Settings → General → Offline only**.
4. Disconnect Wi-Fi.
5. Ask a text question.

For offline images, also install/configure a local vision model. For offline audio, start/configure a local Whisper-compatible server.

Image/video *generation* through Hugging Face remains an online creative route in v3.7. The Offline Capability Router in this release covers chat/reasoning, image understanding, audio transcription and PDF text extraction.

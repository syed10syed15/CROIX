# Croix Offline Setup

## Windows + Ollama quick start

Install Ollama, reopen PowerShell, then from the project root:

```powershell
.\scripts\setup_offline_croix.ps1
```

The script pulls:

- `qwen2.5:7b` for general multilingual text tutoring.
- `qwen2.5vl:3b` for local image understanding.

Then verify:

```powershell
python .\scripts\offline_smoke.py --chat
```

Required `.env` values:

```dotenv
CROIX_OFFLINE_MODE=auto
OLLAMA_ENABLED=true
OLLAMA_BASE_URL=http://127.0.0.1:11434
OLLAMA_CHAT_MODEL=qwen2.5:7b
OLLAMA_VISION_MODEL=qwen2.5vl:3b
```

In Croix Settings choose **Offline only** for a strict no-cloud test. The web frontend now automatically requests Offline Only mode if the browser reports that the network is disconnected.

## What works locally

- Text chat: Ollama Qwen / llama.cpp.
- Image understanding: Qwen2.5-VL through Ollama.
- PDF text extraction: local Python parser.
- Audio transcription: local Whisper-compatible server when configured.
- PDF/slide creation: local rendering; the outline can come from the local text model.

## What needs a separate local media generator

Gemma/Qwen chat models do not generate image/video pixels. Offline image/video generation requires a dedicated diffusion/video runtime (for example a Stable Diffusion / ComfyUI class runtime) and sufficient GPU resources. Croix keeps cloud media generation as the default unless such a runtime is separately configured.

## Phone offline

The Android/iOS shell cannot use the PC's `127.0.0.1` Ollama. For true phone-only offline inference use a native mobile runtime. Croix includes a JavaScript bridge interface for a `CroixLocalAI` Capacitor plugin. Current recommended mobile targets are Gemma 4 E2B/E4B; Gemma 3n E2B/E4B are also suitable edge models. Model weights are downloaded separately and are not bundled in this source release.


## Optional offline image generation

Croix can call an AUTOMATIC1111/Forge-compatible Stable Diffusion API when it is already installed and running on the same computer:

```dotenv
LOCAL_SD_ENABLED=true
LOCAL_SD_BASE_URL=http://127.0.0.1:7860
LOCAL_SD_TIMEOUT_SECONDS=180
```

Croix calls `/sdapi/v1/txt2img`. The model/checkpoint and GPU setup belong to your local Stable Diffusion installation.

## Optional offline video generation

Video generation requires a separate local video runtime/bridge. Configure:

```dotenv
LOCAL_VIDEO_ENABLED=true
LOCAL_VIDEO_ENDPOINT=http://127.0.0.1:8189/croix/video
LOCAL_VIDEO_TIMEOUT_SECONDS=300
```

The bridge should accept JSON `{"prompt":"..."}` and return either raw video bytes or JSON containing a base64 video payload. This is a compatibility hook; Croix does not bundle a large video model/runtime.

## Offline PDF and slides

PDF and PowerPoint files are rendered locally. Their outline/text generation follows the current offline mode, so with Ollama available they can be generated without a cloud LLM.

## Troubleshooting

If Offline Only chat fails:

```powershell
ollama list
ollama run qwen2.5:7b
python .\scripts\offline_smoke.py --chat
```

Also verify that `.env` points to `http://127.0.0.1:11434`, the Ollama process is running, and the exact configured model has already been pulled.

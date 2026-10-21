# Offline setup

## Desktop text

Ollama is already working in your terminal. Keep the exact tested tag `qwen2.5:7b`; configure the real `.env`, restart FastAPI, and verify the integration rather than reinstalling the service.

```powershell
(Invoke-RestMethod http://127.0.0.1:11434/api/tags).models | Select-Object name
(Invoke-RestMethod http://127.0.0.1:11434/api/ps).models | Select-Object name
```

Installed means the file exists; loaded means it is currently resident. A cold model may be slow on an 8 GB CPU-only laptop. Avoid running several large models simultaneously. The example gives Ollama 180 seconds; adjust based on actual measured latency rather than assuming GPU speeds.

```dotenv
LLM_PROVIDER=router
XENO_DEMO_DIRECT_LLM=true
CROIX_OFFLINE_MODE=only
OLLAMA_ENABLED=true
OLLAMA_BASE_URL=http://127.0.0.1:11434
OLLAMA_CHAT_MODEL=qwen2.5:7b
OLLAMA_VISION_MODEL=qwen2.5vl:3b
OLLAMA_TIMEOUT_SECONDS=180
```

Download only missing models while connected:

```powershell
powershell -ExecutionPolicy Bypass -File scripts/setup_offline_models.ps1
```

Then disconnect Wi-Fi, keep Ollama and the API running, and run:

```powershell
python scripts/test_offline_stack.py
```

With demo access disabled, pass a current access token using `--token`; do not publish the token. The script creates a small test conversation. It tests native Ollama `/api/chat`, the full CROIX chat route and duplicate replay. The regression suite separately rejects non-loopback HTTP requests during its offline contract test. Real weights were not available in the release environment, so a successful run on your machine is still required.

## Mode behavior

| Mode | Policy |
|---|---|
| Auto | Configured cloud routes first, local fallback |
| Prefer Local | Local capability first, configured cloud fallback |
| Offline Only | Local capabilities only; cloud provider tests, Google and public-book network requests blocked |

A server `CROIX_OFFLINE_MODE=only` cannot be weakened by the UI. Change the real `.env` and restart to permit online routes. `navigator.onLine` never blocks localhost APIs. Browser speech recognition is disabled in Only mode because browsers may send audio online; use the audio upload/record control with local Whisper or a compatible native model.

## Other local capabilities

- Vision: install the exact `OLLAMA_VISION_MODEL` listed by `/api/tags`. Qwen2.5-VL is an understanding model, not an image generator.
- llama.cpp: set `LLAMACPP_ENABLED=true` and its OpenAI-compatible `/v1` base URL.
- Whisper: set `LOCAL_WHISPER_ENABLED=true` and a working `/v1/audio/transcriptions` compatible local service. CROIX does not install or bundle Whisper weights.
- PDFs: text extraction is local. Scanned pages need configured vision/OCR; bulk scanned-document OCR is not yet complete.
- PDF/PPTX generation: local document rendering, with outline generation using the selected permitted text route.
- Images/video: require separate configured Stable Diffusion/API or video runtime. A text/VL model does not provide diffusion generation.

Use loopback/private local runtime URLs. The app cannot make a remote endpoint physically offline merely because an operator placed it in a `LOCAL_*` setting.

## Diagnose

Successful `/health` means the API is running, not that inference succeeded. Settings shows reachability, missing model and loaded model status. Check API logs for route failures. If the error is `database is locked`, confirm you are running this version, only one copy of the intended SQLite database is used, and it is outside OneDrive; do not delete the database. Preferences GET and a slow simulated local generation are covered by a concurrent read/write regression test.

# XENO v3.5 — Provider Mesh, BYOK, Creative Tools and Chat UX

This build extends v3.4 without removing the learner-intelligence, universal knowledge-gap, authentication, conversation, proof, or diagnostic systems.

## What changed

### Provider mesh for text/reasoning
XENO can fail over across independent providers when a configured route is unavailable or rate-limited. Personal BYOK routes are tried first according to their saved priority. If none succeed, server-owned keys can be configured for:

- Groq
- Gemini
- OpenRouter
- NVIDIA NIM
- Mistral
- DeepSeek
- Qwen / DashScope
- Hugging Face Inference Providers

Users can also add personal provider keys from **API Keys** in navigation/settings. The text-model field accepts a comma-separated fallback chain; XENO tries the next model before moving to the next provider. Personal keys are encrypted at rest and are never returned to the browser after saving.

The router does **not** rotate multiple keys to defeat one provider's quota, and multi-provider failover should not be described as unlimited usage. Every provider's quota, pricing, acceptable-use policy, availability and rate limits still apply.

### Creative tools
The chat Tools menu now exposes:

- Upload image / PDF / audio
- Generate image
- Generate video
- Create PDF
- Create slides

Image/video generation uses Hugging Face Inference Providers with a configurable model fallback list. PDF and PowerPoint files are rendered locally after XENO creates an outline through the provider mesh. This avoids spending image/video credits for ordinary document generation.

Default media model lists are examples, not promises of permanent free availability. Edit them in `.env` or on the Hugging Face BYOK card because provider/model availability changes.

### Multilingual behavior
Direct-demo XENO is instructed to reply in the language used in the learner's latest message, including natural mixed-language messages such as Tanglish or Hinglish. Voice read-out selects common script-based locales when possible. Uploaded audio remains handled through the multimodal provider path.

### Chat UX
- The composer stays visible while the transcript scrolls, similar to modern AI chat apps.
- Removed the large Curious/Exam/Rescue + Goal + Engine/Phase/Target/Policy panel from the chat surface.
- Mode selection remains available from the compact top-bar Xeno menu.
- Removed the duplicate toggle inside the sidebar. Desktop has one top-bar sidebar toggle; tablet/mobile has one hamburger.

### Appearance
Settings now includes the supplied XENO, Plum, Earth, Olive, Crimson, Indigo, Scarlet, Aqua, Teal and Lime accents. Each has light and dark variants.

## Server provider keys

All are optional. Blank keys are skipped automatically.

```dotenv
LLM_PROVIDER=router
XENO_DEMO_DIRECT_LLM=true
UNIVERSAL_LEARNING_ENABLED=true

GROQ_API_KEY=
GEMINI_API_KEY=

OPENROUTER_API_KEY=
OPENROUTER_TEXT_MODEL=openrouter/free

NVIDIA_API_KEY=
NVIDIA_TEXT_MODEL=openai/gpt-oss-120b

MISTRAL_API_KEY=
MISTRAL_TEXT_MODEL=mistral-small-latest

DEEPSEEK_API_KEY=
DEEPSEEK_TEXT_MODEL=deepseek-flash

QWEN_API_KEY=
QWEN_TEXT_MODEL=qwen-plus

HUGGINGFACE_TOKEN=
HUGGINGFACE_TEXT_MODEL=openai/gpt-oss-120b:fastest
HUGGINGFACE_MEDIA_PROVIDER=auto
HUGGINGFACE_IMAGE_MODELS=black-forest-labs/FLUX.1-schnell,ByteDance/Hyper-SD,Qwen/Qwen-Image
HUGGINGFACE_VIDEO_MODELS=Lightricks/LTX-Video-0.9.8-13B-distilled,Wan-AI/Wan2.1-T2V-1.3B,tencent/HunyuanVideo

# Use a long stable random value in production so encrypted BYOK records remain decryptable.
PROVIDER_KEY_ENCRYPTION_SECRET=
```

## Important media limitation

XENO intentionally does not label every vendor as a free image/video route. Some vendors offer free text tiers but charge for media, some media endpoints are trial/development-only, and some change availability frequently. v3.5 therefore uses the configurable Hugging Face provider/model mesh for the default image/video path and leaves the text provider mesh independent.

## First-time run

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -r requirements-dev.txt
Copy-Item .env.example .env
notepad .env
npm --prefix apps/web ci --ignore-scripts
```

Backend:

```powershell
.\.venv\Scripts\python.exe -m uvicorn app.main:app --app-dir apps/api --reload --host 127.0.0.1 --port 8000
```

Frontend in a second terminal:

```powershell
npm --prefix apps/web run dev -- --host 127.0.0.1 --port 5173
```

After setup, use:

```powershell
.\START_XENO_V35.ps1
```

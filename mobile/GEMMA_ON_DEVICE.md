# Gemma on-device plan for Croix Mobile

Croix 4.2 targets **Gemma 4 E2B** for the broadest mobile compatibility and **Gemma 4 E4B** for higher-end devices. Gemma 3n E2B/E4B are retained as proven edge alternatives.

Google's current Gemma documentation describes Gemma 4 E2B/E4B as mobile-class multimodal models (text/image/audio input -> text) and recommends LiteRT-LM for on-device deployment. The source app contains a JavaScript bridge that looks for a Capacitor plugin called `CroixLocalAI`.

## Integration contract

The native plugin must expose:

```text
CroixLocalAI.generate({
  prompt: string,
  system: string,
  context: string,
  model: "auto" | "gemma-4-e2b-it" | "gemma-4-e4b-it"
})
```

and return:

```json
{"text":"...","model":"gemma-4-e2b-it"}
```

When Offline Only mode is selected and the normal FastAPI/local-server route cannot be reached, `LearnPage.jsx` automatically attempts this native bridge.

## Why model weights are not inside the APK

Gemma model bundles are large. Bundling them would make the APK multi-gigabyte and complicate licensing/updates. A production mobile build should download a selected quantized model pack after installation, verify its hash, and store it in app-private storage.

## Recommended UX

- Low-memory phone -> E2B
- Higher-end phone/tablet -> E4B
- Download model only on Wi-Fi by default
- Show required storage before download
- Allow deletion/replacement of the model pack
- Keep user source embeddings and local chat chunks in app-private storage

The included native plugin file is a template, not a compiled inference implementation. Wire it to the current LiteRT-LM APIs in the Android project before claiming fully phone-local inference.

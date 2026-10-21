> Historical reference. Current CROIX 4.4 candidate status is in the root `TEST_REPORT.md`, `KNOWN_LIMITATIONS.md` and `docs/ACCEPTANCE_MATRIX_V44.md`.

# Croix Mobile 4.3

Croix ships as a responsive PWA plus a Capacitor Android/iOS shell. Android can optionally run a LiteRT-LM model directly on-device through the bundled `CroixLocalAI` plugin source.

## Android online mode

Build the web app with a deployed HTTPS FastAPI backend:

```powershell
cd apps/web
npm ci
$env:VITE_API_URL="https://YOUR_BACKEND/api/v1"
npm run build
cd ..\..\mobile
npm install --no-audit --no-fund
npx cap add android
npx cap sync android
node install-local-ai-plugin.mjs
npx cap open android
```

## Android offline model mode

Croix's native plugin uses Google's LiteRT-LM Kotlin API. The app does not ship model weights. Download a compatible `.litertlm` bundle under its model terms and place it in app-private storage, then call `CroixLocalAI.configure({modelPath, model})` (the web bridge exposes `configureNativeModel`).

Current practical choices:

- Gemma 4 E2B / E4B LiteRT-LM bundles for compact text-capable phone inference where supported.
- Gemma 3n E2B / E4B when you need the currently documented LiteRT-LM image/audio multimodality path.

The native plugin tries GPU first and falls back to CPU. Offline-only chat now bypasses the network backend immediately when the native plugin is available, so it does not wait for a dead `127.0.0.1` connection.

## APK build

The GitHub Actions workflow `.github/workflows/build-android-apk.yml` builds a debug APK. It runs `install-local-ai-plugin.mjs` after Capacitor creates the Android project, adding the LiteRT-LM dependency and plugin registration.

This source environment may not contain the Android SDK/Gradle artifacts required to compile an APK locally. Android Studio or the included GitHub Actions workflow is the supported build path.

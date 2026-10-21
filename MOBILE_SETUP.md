# Android and mobile setup

The `mobile/android` project, Gradle wrapper, native plugin and official CROIX launcher icons are included. The same React routes power web and Android. Model weights, SDKs, signing keys and generated build caches are not bundled.

## Build on Windows

Install Node 24 LTS (or 22.12+ LTS), JDK 21 and Android Studio with Android SDK Platform 35 / Build Tools 35.0.0. Set `JAVA_HOME` and `ANDROID_HOME` to their installed folders. The release environment generated and synced the native project, but Gradle could not retrieve its distribution through the restricted network; **no debug APK or signed AAB was built or device-tested here**.

From the project root:

```powershell
Set-Location apps\web
npm ci
npm run build
Set-Location ..\..\mobile
npm ci
npm run typecheck
npm run build:android
```

Output after a successful build: `mobile/android/app/build/outputs/apk/debug/app-debug.apk`. Copy it as `Croix-debug.apk` if desired. Debug signing is for testing. Configure your own private signing credentials in Android Studio for release; never package the keystore/password in this repository.

The included GitHub Actions workflow repeats web build, Capacitor sync and Android assembly, and uploads the debug APK. It has not been run in this session. The CI secret `CROIX_API_BASE`, when supplied, is the public API base URL ending in `/api/v1`, not an API key.

## Server connection and native-only access

On a phone `127.0.0.1` refers to that phone. Use your hosted HTTPS API address in the login page's **Server connection** settings, or build with `VITE_API_URL`. CORS must allow `https://localhost` for the native WebView. Production cross-site refresh cookies require HTTPS and `COOKIE_SAMESITE=none`, `COOKIE_SECURE=true`. Native/WebView cookie behavior still needs device testing.

Without a reachable server, the Android login page offers **Open on-device workspace**. This grants local device access only; it does not authenticate to a server. Download models while network mode permits, then choose Offline Only. Native-only workspaces cannot run server-dependent analytics, connectors or document generation until a compatible server is available. Those routes report capability errors rather than fake results.

## Model management

Settings → Phone on-device model supports listing, trusted SHA-256 verification, free-disk/RAM reporting, download progress/cancel, selection, load/unload and deletion. Use licensed HTTPS `.litertlm` files with a publisher-supplied SHA-256. Tokens are used for that download and are not saved; they are not forwarded to different redirect hosts. Partial files are removed on failure/cancellation. Existing files are not silently overwritten.

LiteRT-LM is pinned to **0.17.1**, verified against Google's release and Maven metadata on 2026-09-26. Gemma 4 E2B/E4B and Gemma 3n are real model families; a family name alone does not prove a particular package works on your phone. Quantization, conversion, vision/audio support and memory requirements depend on the downloaded package. The app uses a conservative 4 GB RAM floor, not a guarantee that every model fits.

- Automatic: GPU initialization, then CPU fallback.
- CPU: CPU only.
- NPU: attempt the device-supported NPU runtime, then GPU/CPU fallback. Appropriate native libraries/hardware are still required.
- Stop requests cancellation on an active conversation. Engine initialization and model-file verification may take time and are not instantly interruptible.
- Image/audio input works only if the installed model/runtime supports it. It does not imply offline image/video generation.

On your OPPO A3 Pro, start with a compatible small package and measure actual memory, latency, heat and battery behavior. This release has not been benchmarked on that phone.

## Parity and permissions

The shared shell exposes chat/history, Library, Open Books, Goals, Understand Me, Reviews, Learning Map, gaps/progress, diagnostics, proof tools, provider settings and companion controls. Server-dependent operations remain server-dependent when opened on mobile. The native-only mode supports chat, local history/context and saved source text; it does not contain an embedded copy of FastAPI or the symbolic evidence engine.

Android declares camera and microphone permissions; file selection/capture and recording still require user/device permission. Backup is disabled to avoid automatically backing up private app data/model files. CROIX does not ship telemetry credentials or model weights.

Google OAuth currently uses the web callback and same-browser cookie binding. A production Android system-browser/deep-link OAuth flow is not complete. Use the web connector and synced server sources until that flow is implemented and tested.

## iOS

The shared Capacitor configuration and web app are portable. An iOS LiteRT-LM bridge, entitlements, signing and IPA were not implemented/built here. The Android Kotlin plugin does not run on iOS. Use a configured HTTPS backend for the web workflows on iOS; native offline inference remains unavailable.

Official references: <https://developers.google.com/edge/litert-lm/android>, <https://github.com/google-ai-edge/LiteRT-LM/releases/tag/v0.17.1>, <https://ai.google.dev/gemma/docs/core/model_card_4>.

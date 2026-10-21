# Croix 4.3 completion update

This patch closes the largest functional gap in 4.2: phone offline mode no longer relies only on a JavaScript bridge template.

## Added

- Android `CroixLocalAIPlugin.kt` backed by the current LiteRT-LM Kotlin API.
- GPU initialization with CPU fallback.
- Native text generation with bounded device-memory context.
- Native image/audio analysis for compatible multimodal `.litertlm` models.
- Network-bypass in Offline Only mode when the native plugin is available.
- Device-local negative conversation IDs so offline mobile chats can exist before the backend is reachable.
- Offline New Chat support on mobile.
- Capacitor Android installation script that wires the native plugin and LiteRT-LM dependency into a generated Android project.
- GitHub Actions APK workflow updated to install the native plugin before Gradle build.
- Updated Google OAuth setup instructions.

## Deliberate boundaries

- Multi-gigabyte model weights are not included in the source ZIP or APK.
- Phone-only offline image/video *generation* is not claimed. Text/image/audio understanding can run through a compatible LiteRT-LM model; offline image generation still requires a diffusion runtime, and offline video generation requires a dedicated video runtime.
- APK compilation still requires Android SDK/Gradle dependencies, either Android Studio or the included GitHub Actions workflow.

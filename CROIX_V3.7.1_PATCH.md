# Croix v3.7.1 patch

- Measures the real composer height with ResizeObserver and reserves that space in the chat transcript, fixing last-message/user-bubble content being hidden behind the composer.
- Keeps the ChatGPT-style fixed composer while allowing the transcript to scroll fully past the last message.
- Hugging Face image generation now retries the configured provider and `auto`, uses a smaller 512x512 request, tries Hugging Face's recommended text-to-image route as a final fallback, and exposes the actual HTTP status/message instead of only `HfHubHTTPError`.
- Error banners are bounded and scroll internally rather than covering the chat.

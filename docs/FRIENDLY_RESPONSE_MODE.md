# Friendly Direct Demo Responses

This build keeps the same authentication, UI, provider routing, database and normal XENO backend architecture.

When `XENO_DEMO_DIRECT_LLM=true`, the visible answer is still generated directly through the Groq -> Gemini demo route, but the demo system prompt now prioritizes:
- beginner-friendly language
- direct answers before detail
- short examples
- jargon definitions
- casual-but-clear tone matching
- no forced check-for-understanding on every turn
- no raw TeX/LaTeX output

The frontend also includes a small no-dependency fallback that converts a few common accidental TeX patterns into readable plain text. This is only a display safety net, not a full LaTeX renderer.

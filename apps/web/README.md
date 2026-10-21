# XENO Web 3.3

The React/Vite interface now uses the Xeno green palette (`#091413`, `#285A48`, `#408A71`, `#B0E4CC`) and a clean ChatGPT-style conversational workspace. It connects to the evidence-planner API. It displays Curious/Exam/Rescue mode, active goal versus current focus, uncertainty, reported minutes and a persisted **Why this next step?** rationale. Progress comes from recorded evidence. An uploaded image/document/audio transcription must be confirmed before submission for grading.

From the project root in PowerShell:

```powershell
npm --prefix apps/web ci --ignore-scripts
npm --prefix apps/web run dev -- --host 127.0.0.1 --port 5173
npm --prefix apps/web test
npm --prefix apps/web run lint
npm --prefix apps/web run build
```

Run the API separately using the root README. Open http://localhost:5173. The default API is http://127.0.0.1:8000/api/v1; override only the public `VITE_API_URL` if needed. Never put keys or secrets into frontend environment variables.

ESLint checks JavaScript/JSX correctness rules without additional plugins; this is not a complete accessibility or React-hooks audit. Unit/component checks run in jsdom, and the HTTP smoke starts actual API/Vite processes. No full visual/mobile browser certification is claimed. Chat SSE carries committed turns; provider streaming is tested separately. Lean execution is disabled; the Proof Lab exposes the bounded SymPy derivation verifier.

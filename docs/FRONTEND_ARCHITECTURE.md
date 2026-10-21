# Frontend — 3.3

The existing React/Vite visual identity and navigation remain. Backend storage is authoritative; Zustand stores UI/session continuity in session storage. It does not calculate or write mastery. Access-token/refresh-cookie behavior is unchanged.

`LearnPage.jsx` displays backend messages, preserves request identity on retries, sends optional mathematical steps, carries confirmed-transcription provenance, and accepts an Exam minutes constraint. `LearningIntelligence.jsx` renders the safe structured plan: learning goal, separate focus, next action, rationale, observed summary and uncertainty. Development diagnostics require both a development build and backend debug metadata. No provider key belongs in the web bundle.

Why buttons load owned `LearningDecision` records. Saved conversation messages now include safe metadata, so the rationale is available after a history reload. Minutes are reported available time, not a countdown. Starting a new session clears the old context/draft while preserving the selected mode. Login/logout identity reset continues to clear session state.

Progress and knowledge-map views continue to show actual observations, null/unknown values, evidence links and review/outcome records. No synthetic trend points or fabricated scores are introduced. The original proof lab, diagnostics, voice, upload, authentication and history surfaces are retained.

Build and tests from the root:

```powershell
npm --prefix apps/web ci --ignore-scripts
npm --prefix apps/web test
npm --prefix apps/web run build
```

Twelve jsdom tests passed, covering cold state, observed charts, retry identity, confirmation, goal/focus, stored Why and minutes validation. Vite compiled and served the app in the HTTP smoke. Full visual browser, mobile and accessibility validation has not been completed.

# Croix 4.0 source manifest

Generated from the packaged source tree. See `MANIFEST.sha256` for cryptographic file hashes.

## Important new source files

- `apps/api/app/advanced_router.py` — library, goals, preferences, digital twin, reviews, Classroom.
- `apps/api/app/services/source_library.py` — extraction, compression, retrieval, source-topic links.
- `apps/api/app/services/adaptive_learning.py` — persistent teaching state, root-gap policy, retention.
- `apps/web/src/pages/LibraryPage.jsx` — learning library and source graph.
- `apps/web/src/pages/GoalsPage.jsx` — goals and daily plan.
- `apps/web/src/pages/UnderstandMePage.jsx` — learner preference profile/digital twin.
- `apps/web/src/pages/ReviewsPage.jsx` — retention dashboard.
- `apps/web/src/components/companion/CroixCompanion.jsx` — optional embodied tutor.
- `apps/web/public/manifest.webmanifest` / `sw.js` — PWA app shell.
- `mobile/` — Capacitor-ready native wrapper.

Total packaged files: 361.

# Contributing

- Backend learner/business logic changes require backend tests.
- Frontend changes must consume the documented API contract; never duplicate learner-state authority in the browser.
- Provider/model changes require routing/fallback tests.
- Math-verifier changes require positive and adversarial negative regression cases.
- New diagnostics need unique keys, one primary skill, difficulty, expected answer type and misconception label when known.
- Synthetic data must remain labeled synthetic; human review status must never be fabricated.
- Never commit `.env`, provider keys, JWT secrets, database/Redis credentials, user data or trained model artifacts containing restricted data.

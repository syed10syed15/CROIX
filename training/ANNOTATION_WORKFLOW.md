# Xeno Math Training Data Workflow

Training capture is **off by default**. A server operator must set `TRAINING_CAPTURE_ENABLED=true`, and an authenticated user must separately opt in through `PATCH /api/v1/privacy/training-opt-in`. Only examples satisfying both conditions are stored in `training_examples` as training-eligible records.

The pipeline de-identifies obvious email/phone patterns, assigns a heuristic quality score, and leaves every example with `annotation_status=pending`. Human reviewers should assess mathematical correctness, pedagogical quality, misconception label, engine-policy correctness, hint leakage, tone, and whether the example should be accepted, edited, or rejected.

Recommended statuses: `pending`, `accepted`, `needs_edit`, `rejected`. Fine-tuning exports should use only consented, de-identified, human-accepted examples. Synthetic seed examples are included only to demonstrate the schema and must not be represented as human-reviewed data.

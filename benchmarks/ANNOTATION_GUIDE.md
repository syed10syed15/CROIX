# Xeno Math Benchmark Annotation Guide

The bundled benchmark is a **seed engineering benchmark**. Difficulty values and error patterns are provisional and are deliberately marked `pending_human_review`. Do not describe them externally as human-annotated until reviewers complete this workflow.

Each problem should be reviewed by at least two mathematics educators or suitably qualified reviewers. Reviewers assign: domain, fine-grained skill, difficulty from 1.0–5.0, prerequisite skills, common error patterns, correctness of the canonical answer, and whether the problem is suitable for Curious/Exam/Rescue evaluation. Disagreements above 0.75 difficulty points or disagreements on the canonical answer require adjudication by a third reviewer.

After review, set `annotation_status` to `human_reviewed` and record reviewer IDs in a private annotation ledger. Do not put personal reviewer information in the public benchmark file.

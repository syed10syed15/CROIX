from __future__ import annotations

import re


def quality_score(*, input_text: str, output_text: str, success: bool, has_concept: bool, has_outcome: bool) -> float:
    score = .20
    if success:
        score += .25
    if has_concept:
        score += .15
    if has_outcome:
        score += .15
    if 20 <= len(output_text) <= 2500:
        score += .15
    if len(input_text.strip()) >= 3:
        score += .10
    return round(min(1.0, score), 3)


EMAIL_RE = re.compile(r"[A-Z0-9._%+-]+@[A-Z0-9.-]+\.[A-Z]{2,}", re.I)
PHONE_RE = re.compile(r"(?<!\d)(?:\+?\d[\d .()-]{7,}\d)(?!\d)")


def deidentify(text: str) -> str:
    """Lightweight PII reduction without deleting ordinary mathematical numbers."""
    text = EMAIL_RE.sub("[EMAIL]", text or "")
    # Only redact phone-like sequences containing at least 8 digits.
    def repl(match):
        raw = match.group(0)
        return "[PHONE]" if sum(c.isdigit() for c in raw) >= 8 else raw
    return PHONE_RE.sub(repl, text)

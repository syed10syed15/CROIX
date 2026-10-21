"""Small, bounded helpers for model-produced structured JSON.

Provider JSON-schema modes should already return valid JSON. This module only
removes common transport/presentation wrappers (BOM and Markdown fences) before
parsing so a demo is not derailed by cosmetic formatting. Schema validation
still happens in ModelRouter after parsing.
"""
from __future__ import annotations

import json
import re

_FENCE = re.compile(r"^```(?:json)?\s*(.*?)\s*```$", re.I | re.S)


def parse_structured_json(text: str, *, source: str = "model") -> dict:
    if not isinstance(text, str) or not text.strip():
        raise RuntimeError(f"{source} returned empty structured data")
    cleaned = text.lstrip("\ufeff").strip()
    fenced = _FENCE.match(cleaned)
    if fenced:
        cleaned = fenced.group(1).strip()
    try:
        value = json.loads(cleaned)
    except json.JSONDecodeError:
        # Some compatible/local endpoints prepend a short sentence even when
        # asked for JSON. Recover only a single bounded object/array candidate;
        # anything else is rejected so the router can safely fall back.
        starts = [i for i in (cleaned.find("{"), cleaned.find("[")) if i >= 0]
        start = min(starts) if starts else -1
        end = max(cleaned.rfind("}"), cleaned.rfind("]"))
        if start < 0 or end <= start:
            raise RuntimeError(f"{source} returned invalid structured data") from None
        try:
            value = json.loads(cleaned[start:end + 1])
        except json.JSONDecodeError:
            raise RuntimeError(f"{source} returned invalid structured data") from None
    if not isinstance(value, dict):
        raise RuntimeError(f"{source} structured data must be a JSON object")
    return value

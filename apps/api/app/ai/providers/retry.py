"""Shared bounded retry classification for provider HTTP failures."""
import random
import httpx

RETRYABLE_STATUS_CODES = {408, 429, 500, 502, 503, 504}

def retryable(exc):
    return not isinstance(exc, httpx.HTTPStatusError) or exc.response.status_code in RETRYABLE_STATUS_CODES

def retry_delay(exc, attempt):
    # Exponential backoff with a small jitter. Respect Retry-After when present.
    delay = 1.0 * (2 ** attempt)
    if isinstance(exc, httpx.HTTPStatusError):
        try:
            delay = max(delay, float(exc.response.headers.get("retry-after", "0")))
        except (ValueError, TypeError):
            pass
    return min(delay + random.uniform(0.0, .35), 5.0)

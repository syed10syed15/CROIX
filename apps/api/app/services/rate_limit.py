"""Shared production limits; bounded in-memory development fallback."""
import time
from threading import Lock
from fastapi import HTTPException
from ..config import settings
try:
    import redis
except ImportError:  # Development/test can use the bounded in-memory limiter without Redis installed.
    redis = None

_memory = {}
_lock = Lock()
_client = None
SCRIPT = """
local n = redis.call('INCR', KEYS[1])
if n == 1 then redis.call('EXPIRE', KEYS[1], ARGV[1]) end
return n
"""


def _memory_allow(key, limit, window):
    now = time.time()
    with _lock:
        for stale in [k for k, (_, expiry) in _memory.items() if expiry <= now]:
            del _memory[stale]
        count, expiry = _memory.get(key, (0, now+window))
        if len(_memory) >= 10000 and key not in _memory:
            return False
        if count >= limit: return False
        _memory[key] = (count+1, expiry)
        return True


def _allow(key, limit, window):
    global _client
    if settings.redis_url:
        try:
            if redis is None:
                raise RuntimeError("redis package is not installed")
            if _client is None:
                _client = redis.from_url(settings.redis_url, socket_connect_timeout=1, socket_timeout=1)
            return int(_client.eval(SCRIPT, 1, key, window)) <= limit
        except Exception:
            if settings.app_env == "production":
                raise HTTPException(503, "Rate-limit service unavailable")
    elif settings.app_env == "production":
        raise HTTPException(503, "Rate-limit service unavailable")
    return _memory_allow(key, limit, window)


def check_rate_limit(request, user_id):
    key = f"xeno:learn:{user_id}" if user_id else f"xeno:anon:{request.client.host}"
    limit, window = (settings.rate_limit_user_day, 86400) if user_id else (settings.rate_limit_anon_hour, 3600)
    if not _allow(key, limit, window): raise HTTPException(429, "Learning request limit reached")


def check_auth_rate_limit(request):
    ip = request.client.host if request.client else "unknown"
    if not _allow(f"xeno:auth:{ip}", settings.auth_rate_limit_hour, 3600):
        raise HTTPException(429, "Authentication request limit reached")

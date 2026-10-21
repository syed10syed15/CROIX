from __future__ import annotations

import base64
import hashlib

from cryptography.fernet import Fernet, InvalidToken

from ..config import settings


def _fernet() -> Fernet:
    # Production deployments should set PROVIDER_KEY_ENCRYPTION_SECRET to a
    # stable high-entropy value. Local/demo builds safely derive a stable key
    # from JWT_SECRET so plaintext provider keys never reach SQLite/Postgres.
    source = (settings.provider_key_encryption_secret or settings.jwt_secret).encode("utf-8")
    key = base64.urlsafe_b64encode(hashlib.sha256(source).digest())
    return Fernet(key)


def encrypt_provider_key(value: str) -> str:
    value = (value or "").strip()
    if not value:
        raise ValueError("API key cannot be empty")
    return _fernet().encrypt(value.encode("utf-8")).decode("ascii")


def decrypt_provider_key(value: str) -> str:
    try:
        return _fernet().decrypt(value.encode("ascii")).decode("utf-8")
    except (InvalidToken, ValueError, TypeError) as exc:
        raise RuntimeError("Stored provider key cannot be decrypted. Check PROVIDER_KEY_ENCRYPTION_SECRET.") from exc

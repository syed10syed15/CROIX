"""Request-local routing and short transaction boundaries.

A learner guard serializes turns without holding a database transaction while a
model runs. SQLite uses an OS file lock (also on Windows); PostgreSQL uses a
session advisory lock on a separate autocommit connection.
"""
from contextlib import contextmanager
from contextvars import ContextVar
import hashlib
import tempfile
from pathlib import Path
from fastapi import HTTPException
from sqlalchemy import text
from filelock import FileLock, Timeout
from ..config import settings

_current = ContextVar('croix_inference', default=None)

def current_inference():
    return _current.get()

def effective_mode(value=None):
    ctx = current_inference()
    # A server-wide only policy cannot be weakened by a client request.
    if settings.croix_offline_mode == 'only':
        return 'only'
    return value or (ctx['mode'] if ctx else None) or settings.croix_offline_mode

@contextmanager
def inference_scope(db, user_id, mode):
    token = _current.set({'db': db, 'user_id': user_id, 'mode': mode})
    try:
        yield
    finally:
        _current.reset(token)

def release_for_inference():
    ctx = current_inference()
    if ctx and settings.llm_provider != "mock":
        ctx['db'].commit()

@contextmanager
def learner_guard(db, user_id):
    bind = db.get_bind()
    db.commit()  # release the authentication read transaction first
    if bind.dialect.name == 'postgresql':
        with bind.connect().execution_options(isolation_level='AUTOCOMMIT') as connection:
            key = int(user_id)
            if not connection.execute(text('SELECT pg_try_advisory_lock(44104, :key)'), {'key':key}).scalar():
                raise HTTPException(409, 'A response is already running for this learner. Wait, then retry with the same request ID.')
            try:
                yield
            finally:
                connection.execute(text('SELECT pg_advisory_unlock(44104, :key)'), {'key':key})
    else:
        identity = hashlib.sha256(f'{bind.url}:{user_id}'.encode()).hexdigest()
        folder = Path(tempfile.gettempdir()) / 'croix-turn-locks'
        folder.mkdir(exist_ok=True)
        lock = FileLock(str(folder / f'{identity}.lock'), timeout=30)
        try:
            lock.acquire()
        except Timeout:
            raise HTTPException(409, 'A response is already running for this learner. Wait, then retry with the same request ID.') from None
        try:
            yield
        finally:
            lock.release()

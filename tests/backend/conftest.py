import os
import tempfile
from pathlib import Path
import pytest

# Tests never read operator .env credentials or write an existing learner database.
os.environ.update(APP_ENV="test", LLM_PROVIDER="mock", ALLOW_DEMO_USER="true",
                  DATABASE_URL=f"sqlite:///{Path(tempfile.gettempdir()) / ('xeno-tests-'+str(os.getpid())+'.db')}",
                  RATE_LIMIT_USER_DAY="10000", AUTH_RATE_LIMIT_HOUR="10000", REDIS_URL="",
                  GROQ_API_KEY="", GEMINI_API_KEY="", OPENAI_API_KEY="")


@pytest.fixture(scope="session", autouse=True)
def initialize_test_application():
    from fastapi.testclient import TestClient
    from app.main import app
    with TestClient(app):
        yield


@pytest.fixture
def api_client():
    from fastapi.testclient import TestClient
    from app.main import app
    with TestClient(app) as client:
        yield client


@pytest.fixture
def dbuser():
    from sqlalchemy import create_engine, event
    from sqlalchemy.orm import Session
    from sqlalchemy.pool import StaticPool
    from app.database import Base
    from app.models import User
    engine = create_engine('sqlite://', connect_args={'check_same_thread': False}, poolclass=StaticPool)
    @event.listens_for(engine, 'connect')
    def fk(c, _): c.execute('PRAGMA foreign_keys=ON')
    Base.metadata.create_all(engine)
    with Session(engine, expire_on_commit=False) as db:
        user = User(email='case@example.com', password_hash='not-used', is_verified=True)
        db.add(user); db.flush()
        yield db, user
    engine.dispose()


@pytest.fixture
def observe(dbuser):
    from app.models import Conversation, Message, Evidence, DiagnosticAttempt
    from app.learner.evidence_engine import apply_diagnostic_result
    from datetime import datetime, timezone
    db, user = dbuser
    conv = Conversation(user_id=user.id, mode='curious', phase='skill_assessment')
    db.add(conv); db.flush()
    def add(concept='factoring', passed=True, key=None, now=None, assistance=0, family='trinomial', strength=1):
        now = now or datetime.now(timezone.utc)
        msg = Message(user_id=user.id, conversation_id=conv.id, role='user', content='example work', created_at=now)
        db.add(msg); db.flush()
        key = key or f'item-{msg.id}'
        attempt = DiagnosticAttempt(user_id=user.id, conversation_id=conv.id, concept_slug=concept,
            question_key=key, fingerprint=key, prompt='test probe', engine='curious', status='pass' if passed else 'fail')
        db.add(attempt); db.flush()
        apply_diagnostic_result(db, user.id, concept, passed, int(bool(passed)), strength, conv.id, msg.id,
            details={'attempt_id': attempt.id, 'item_key': key, 'item_hash': key, 'item_family': family,
                     'assistance': assistance, 'quote': msg.content}, now=now)
        db.flush()
        return db.query(Evidence).filter_by(message_id=msg.id, concept_slug=concept).one()
    return add

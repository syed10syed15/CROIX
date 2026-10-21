import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "apps" / "api"))

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.database import Base
from app.models import User, UniversalTopic
from app.services.source_library import ingest_source, retrieve
from app.services.adaptive_learning import get_preferences, sync_topic_state, retention_probability


def db_session():
    engine = create_engine("sqlite:///:memory:")
    Base.metadata.create_all(engine)
    return sessionmaker(bind=engine)()


def test_persistent_source_library_retrieves_relevant_chunks():
    db = db_session()
    user = User(email="source@example.com", password_hash="x", is_verified=True)
    db.add(user); db.flush()
    ingest_source(
        db,
        user_id=user.id,
        title="DSA notes",
        data=b"Two pointers keep two indexes and move them through an array. Binary search requires sorted data.",
        mime="text/plain",
        filename="notes.txt",
    )
    db.commit()
    hits = retrieve(db, user_id=user.id, query="two pointers", limit=3)
    assert hits
    assert hits[0]["source_title"] == "DSA notes"
    assert "Two pointers" in hits[0]["text"]


def test_topic_state_keeps_pending_learning_state_separate_from_sources():
    db = db_session()
    user = User(email="state@example.com", password_hash="x", is_verified=True)
    db.add(user); db.flush()
    topic = UniversalTopic(user_id=user.id, slug="binary-search", name="Binary Search", domain="computer science", gap_summary="Boundary updates", prerequisites_json='["Sorted arrays"]')
    db.add(topic); db.flush()
    prefs = get_preferences(db, user.id)
    prefs.examples_first = True
    state = sync_topic_state(db, user_id=user.id, topic=topic, signal="confusion", mode="rescue", learner_text="I do not understand the boundaries")
    assert state.topic_slug == "binary-search"
    assert state.current_gap == "Boundary updates"
    assert state.last_strategy in {"tiny_example", "analogy_then_hint"}
    assert 0 <= retention_probability(state, datetime.now(timezone.utc)) <= 1

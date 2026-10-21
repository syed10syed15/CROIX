"""Reported goals/constraints have their own ledger and never become mastery."""
import json
import re
from datetime import datetime, timezone

from ..learner.session_state import read_session_data, write_session_data
from ..models import LearnerContextRecord
from .contracts import InputContext


def interpret(message: str, message_id: int, minutes: int | None = None) -> InputContext:
    text = message.lower().replace("’", "'")
    has = lambda *terms: any(term in text for term in terms)
    time = re.search(r"\b(\d{1,4})\s*(?:minutes?|mins?)\b", text)
    if minutes is None and time:
        minutes = max(1, min(10080, int(time[1])))
    why = has("why", "reason, not", "reason not", "reason rather", "intuition", "without memor", "reason behind")
    return InputContext(source_message_id=message_id,
        self_reported=has("i know", "i understand", "i'm an expert", "expert at", "comfortable", "i don't understand", "i am an expert"),
        procedural_familiarity_reported=has("i know", "comfortable", "i can expand", "expert at"),
        conceptual_uncertainty_reported=why and has("don't", "uncertain", "not", "understand", "allowed"),
        wants_why=why,
        wants_diagnostic=has("test me", "diagnose", "diagnostic", "test first", "check my", "further evidence"),
        wants_challenge=has("harder", "challenge", "prove i understand", "more difficult", "transfer problem"),
        wants_hint=has("hint") or text.strip().rstrip(".!?") in {"help", "i don't know", "i dont know"},
        wants_report=has("what have i demonstrated", "what have i shown", "what are you still uncertain", "my progress", "what do i know"),
        asks_mastery=has("mastered", "mark me as", "expert at", "mastery"),
        overwhelmed_reported=has("completely lost", "overwhelmed", "don't understand", "panicking", "no idea"),
        symbolic_confusion_reported=has("x in there", "letter", "symbol", "put x", "variable") and has("confus", "lost", "don't understand"),
        wants_revision=has("revise first", "biggest demonstrated weakness", "focus on", "should i revise", "shown you"),
        minutes_remaining=minutes)


def record_context(db, user_id, conv, message_id, message, minutes=None):
    ctx = interpret(message, message_id, minutes)
    data = read_session_data(conv)
    if ctx.minutes_remaining is not None:
        data["minutes_remaining"] = ctx.minutes_remaining
        data["time_constraint_source"] = message_id
    else:
        ctx.minutes_remaining = data.get("minutes_remaining")
    row = LearnerContextRecord(user_id=user_id, conversation_id=conv.id, message_id=message_id,
        target_concept=conv.target_concept, authority="SELF_REPORTED", payload=json.dumps(ctx.model_dump()),
        created_at=datetime.now(timezone.utc))
    db.add(row); db.flush()
    data["last_context_id"] = row.id
    write_session_data(conv, data)
    return ctx, row

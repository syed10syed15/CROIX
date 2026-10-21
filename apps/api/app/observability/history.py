"""Restore student-safe decision metadata alongside saved conversation messages."""
import json

from sqlalchemy.orm import Session

from ..models import Conversation, LearningDecision, LearningEvent


def conversation_messages(db: Session, conversation: Conversation) -> tuple[list[dict], dict]:
    decisions = {
        row.message_id: row
        for row in db.query(LearningDecision).filter_by(
            user_id=conversation.user_id, conversation_id=conversation.id
        ).order_by(LearningDecision.id)
    }
    artifacts = {}
    for row in db.query(LearningEvent).filter_by(user_id=conversation.user_id,conversation_id=conversation.id,event_type='GENERATED_ARTIFACT'):
        value=json.loads(row.payload);artifacts[value.get('message_id')]=value.get('artifact')
    messages, latest = [], {}
    trigger_id = None
    for message in sorted(conversation.messages, key=lambda item: item.id):
        item = {"id": message.id, "role": message.role, "content": message.content,
                "created_at": message.created_at}
        if message.role == "user":
            trigger_id = message.id
        elif trigger_id in decisions:
            decision = decisions[trigger_id]
            trace = json.loads(decision.trace_json)
            metadata = {"decision_id": decision.id, "decision_reason": trace.get("reason"),
                        "evidence_ids": trace.get("evidence_ids", []),
                        "planner": trace.get("planner"), "policy_version": decision.policy_version}
            # Do not reconstruct state from generated text or expose provider internals.
            item["meta"] = {"engine_metadata": metadata, "delivery": {
                "provider": message.provider or "authored", "model": message.model,
                "mathematics": "unverified_generated_language" if message.provider else "authored_rubric"}}
            latest = metadata
        if message.id in artifacts:item['artifact']=artifacts[message.id]
        messages.append(item)
    return messages, latest

from __future__ import annotations

import base64
from collections import Counter
import re
import hashlib
import hmac
import json
import secrets
from datetime import datetime, timedelta, timezone
from urllib.parse import urlencode

import httpx
from fastapi import APIRouter, Depends, File, Form, HTTPException, Query, UploadFile, Request, Response
from fastapi.responses import RedirectResponse
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from .config import settings
from .database import get_db
from .models import ConnectedApp, LearningGoal, LearningSource, LearnerPreference, TopicLearningState, UniversalTopic, User, SourceChunk, SourceTopicLink, Conversation, SourceOriginal, OAuthAttempt
from .security import current_user_or_demo
from .services.adaptive_learning import (
    get_preferences,
    preferences_view,
    review_dashboard,
    state_view,
    get_topic_state,
)
from .services.provider_credentials import decrypt_provider_key, encrypt_provider_key
from .services.source_library import ingest_source, list_sources, retrieve, source_view

router = APIRouter(prefix=settings.api_prefix, tags=["Croix Advanced Learning"])


class PreferencePatch(BaseModel):
    preferred_language: str | None = None
    explanation_depth: str | None = None
    examples_first: bool | None = None
    visual_preference: float | None = Field(default=None, ge=0, le=1)
    code_preference: str | None = None
    hint_style: str | None = None
    practice_frequency: str | None = None
    character_mode: bool | None = None
    extra: dict | None = None


class GoalIn(BaseModel):
    title: str = Field(min_length=2, max_length=220)
    description: str = Field(default="", max_length=4000)
    target_date: datetime | None = None


class TopicStatePatch(BaseModel):
    waiting_for_answer: bool | None = None
    pending_question: str | None = Field(default=None, max_length=4000)
    stage: str | None = Field(default=None, max_length=40)
    current_gap: str | None = Field(default=None, max_length=1200)


class DriveImportIn(BaseModel):
    file_id: str
    name: str
    mime_type: str = "application/pdf"


def _goal_view(row: LearningGoal) -> dict:
    try:
        plan = json.loads(row.plan_json or "[]")
    except Exception:
        plan = []
    return {
        "id": row.id,
        "title": row.title,
        "description": row.description,
        "status": row.status,
        "progress": round(float(row.progress or 0), 3),
        "target_date": row.target_date.isoformat() if row.target_date else None,
        "plan": plan,
        "created_at": row.created_at.isoformat() if row.created_at else None,
        "updated_at": row.updated_at.isoformat() if row.updated_at else None,
    }


def _default_plan(title: str, description: str) -> list[dict]:
    base = (description or title).strip()
    return [
        {"id": "baseline", "title": "Find the baseline", "status": "next", "detail": f"Check what you already know about {title}."},
        {"id": "foundations", "title": "Repair prerequisites", "status": "queued", "detail": "Use the knowledge graph to repair root gaps before advancing."},
        {"id": "learn", "title": "Learn and connect", "status": "queued", "detail": f"Build a clear model of {base[:220]}."},
        {"id": "practice", "title": "Practice independently", "status": "queued", "detail": "Solve progressively harder questions with decreasing hints."},
        {"id": "transfer", "title": "Prove transfer", "status": "queued", "detail": "Explain and apply the idea in a new context."},
        {"id": "retain", "title": "Review for retention", "status": "queued", "detail": "Use spaced review based on estimated recall probability."},
    ]


def _personalized_plan(db: Session, user_id: int, title: str, description: str) -> list[dict]:
    topics = db.query(UniversalTopic).filter_by(user_id=user_id).all()
    weak = sorted(topics, key=lambda x: (float(x.stage_score or 0), -(x.confusion_count or 0)))[:3]
    plan = _default_plan(title, description)
    if weak:
        repair = []
        for topic in weak:
            repair.append({"topic": topic.slug, "name": topic.name, "gap": topic.gap_summary})
        plan[1]["detail"] = "Repair current root gaps: " + "; ".join(f"{x['name']} — {x['gap'] or 'prerequisites'}" for x in repair)
        plan[1]["topics"] = repair
    source_count = db.query(LearningSource).filter_by(user_id=user_id).count()
    if source_count:
        plan[2]["detail"] += f" Use the {source_count} source(s) in your personal learning library when relevant."
    return plan


@router.get("/library")
def library(user: User = Depends(current_user_or_demo), db: Session = Depends(get_db)):
    return {"sources": list_sources(db, user.id)}


@router.post("/library/upload")
async def library_upload(
    file: UploadFile = File(...),
    title: str = Form(""),
    offline_mode: str = Form("auto"),
    user: User = Depends(current_user_or_demo),
    db: Session = Depends(get_db),
):
    data = await file.read(30 * 1024 * 1024 + 1)
    if not data:
        raise HTTPException(400, "File is empty")
    if len(data) > 30 * 1024 * 1024:
        raise HTTPException(413, "Learning-library files are limited to 30 MB in this build")
    extracted = None
    mime = file.content_type or "application/octet-stream"
    if mime.startswith(("image/", "audio/")):
        from .ai.provider_mesh import provider_mesh
        if mime not in {"image/png", "image/jpeg", "image/webp", "audio/wav", "audio/mpeg", "audio/mp4", "audio/ogg", "audio/webm"}:
            raise HTTPException(415, "Unsupported image or audio type")
        generation, _ = await provider_mesh.analyze_multimodal(db=db, user_id=user.id, prompt="Extract the text and describe only supported educational content.", data_bytes=data, mime_type=mime, offline_mode=offline_mode)
        extracted = generation.text
    try:
        row = ingest_source(
            db,
            user_id=user.id,
            title=title or file.filename or "Learning source",
            data=data,
            mime=file.content_type or "application/octet-stream",
            filename=file.filename or "source",
            extracted_text=extracted,
        )
        db.commit(); db.refresh(row)
        count = db.query(SourceChunk).filter_by(source_id=row.id).count()
        return source_view(row, count)
    except ValueError as exc:
        db.rollback()
        raise HTTPException(422, str(exc)) from exc


@router.delete("/library/{source_id}", status_code=204)
def library_delete(source_id: int, user: User = Depends(current_user_or_demo), db: Session = Depends(get_db)):
    row = db.query(LearningSource).filter_by(id=source_id, user_id=user.id).first()
    if not row:
        raise HTTPException(404, "Source not found")
    db.delete(row); db.commit()


@router.get("/library/search")
def library_search(q: str = Query(min_length=2, max_length=600), limit: int = 6, user: User = Depends(current_user_or_demo), db: Session = Depends(get_db)):
    return {"query": q, "hits": retrieve(db, user_id=user.id, query=q, limit=limit)}


@router.get("/preferences")
def preference_get(user: User = Depends(current_user_or_demo), db: Session = Depends(get_db)):
    return preferences_view(get_preferences(db, user.id))


@router.patch("/preferences")
def preference_patch(payload: PreferencePatch, user: User = Depends(current_user_or_demo), db: Session = Depends(get_db)):
    row = get_preferences(db, user.id, persist=True)
    values = payload.model_dump(exclude_none=True)
    extra = values.pop("extra", None)
    for key, value in values.items():
        setattr(row, key, value)
    if extra is not None:
        try:
            old = json.loads(row.profile_json or "{}")
        except Exception:
            old = {}
        old.update(extra)
        row.profile_json = json.dumps(old)
    db.commit(); db.refresh(row)
    return preferences_view(row)


@router.get("/goals")
def goal_list(user: User = Depends(current_user_or_demo), db: Session = Depends(get_db)):
    rows = db.query(LearningGoal).filter_by(user_id=user.id).order_by(LearningGoal.updated_at.desc()).all()
    return {"goals": [_goal_view(row) for row in rows]}


@router.post("/goals")
def goal_create(payload: GoalIn, user: User = Depends(current_user_or_demo), db: Session = Depends(get_db)):
    row = LearningGoal(user_id=user.id, title=payload.title.strip(), description=payload.description.strip(), target_date=payload.target_date, plan_json=json.dumps(_personalized_plan(db, user.id, payload.title, payload.description)))
    db.add(row); db.commit(); db.refresh(row)
    return _goal_view(row)


@router.patch("/goals/{goal_id}/progress")
def goal_progress(goal_id: int, progress: float = Query(ge=0, le=1), user: User = Depends(current_user_or_demo), db: Session = Depends(get_db)):
    row = db.query(LearningGoal).filter_by(id=goal_id, user_id=user.id).first()
    if not row:
        raise HTTPException(404, "Goal not found")
    row.progress = progress
    row.status = "completed" if progress >= 0.999 else "active"
    db.commit(); db.refresh(row)
    return _goal_view(row)


@router.delete("/goals/{goal_id}", status_code=204)
def goal_delete(goal_id: int, user: User = Depends(current_user_or_demo), db: Session = Depends(get_db)):
    row = db.query(LearningGoal).filter_by(id=goal_id, user_id=user.id).first()
    if not row:
        raise HTTPException(404, "Goal not found")
    db.delete(row); db.commit()


@router.get("/topic-states")
def topic_states(user: User = Depends(current_user_or_demo), db: Session = Depends(get_db)):
    rows = db.query(TopicLearningState).filter_by(user_id=user.id).order_by(TopicLearningState.updated_at.desc()).all()
    return {"states": [state_view(row) for row in rows]}


@router.get("/topic-states/{topic_slug}")
def topic_state(topic_slug: str, user: User = Depends(current_user_or_demo), db: Session = Depends(get_db)):
    return state_view(get_topic_state(db, user.id, topic_slug))


@router.patch("/topic-states/{topic_slug}")
def topic_state_patch(topic_slug: str, payload: TopicStatePatch, user: User = Depends(current_user_or_demo), db: Session = Depends(get_db)):
    row = get_topic_state(db, user.id, topic_slug, persist=True)
    for key, value in payload.model_dump(exclude_none=True).items():
        setattr(row, key, value)
    db.commit(); db.refresh(row)
    return state_view(row)


@router.get("/reviews/advanced")
def reviews(user: User = Depends(current_user_or_demo), db: Session = Depends(get_db)):
    rows = review_dashboard(db, user.id)
    return {"reviews": rows, "due": sum(1 for x in rows if x["due"])}




@router.get("/source-graph")
def source_graph(user: User = Depends(current_user_or_demo), db: Session = Depends(get_db)):
    sources = db.query(LearningSource).filter_by(user_id=user.id).all()
    topics = db.query(UniversalTopic).filter_by(user_id=user.id).all()
    links = db.query(SourceTopicLink).filter_by(user_id=user.id).all()
    return {
        "source_nodes": [{"id": f"source:{s.id}", "source_id": s.id, "name": s.title, "type": "source"} for s in sources],
        "topic_nodes": [{"id": f"topic:{t.slug}", "slug": t.slug, "name": t.name, "domain": t.domain, "status": t.status, "stage_score": t.stage_score, "type": "learner_topic"} for t in topics],
        "edges": [{"source": f"source:{l.source_id}", "target": f"topic:{l.topic_slug}", "relevance": l.relevance} for l in links],
    }


@router.get("/library/{source_id}/curriculum")
def source_curriculum(source_id: int, user: User = Depends(current_user_or_demo), db: Session = Depends(get_db)):
    source = db.query(LearningSource).filter_by(id=source_id, user_id=user.id).first()
    if not source:
        raise HTTPException(404, "Source not found")
    rows = db.query(SourceChunk).filter_by(source_id=source_id, user_id=user.id).order_by(SourceChunk.ordinal).limit(80).all()
    from .services.source_library import _decompress
    text = "\n".join(_decompress(r.compressed_b64) for r in rows)
    candidates = []
    for raw in text.splitlines():
        line = raw.strip(" #\t-*•")
        if 4 <= len(line) <= 100 and len(line.split()) <= 12:
            if raw.startswith(("#", "Unit", "UNIT", "Chapter", "CHAPTER", "Lesson", "Module", "Topic")) or raw.isupper() or re.match(r"^\d+(?:\.\d+)*[ .:-]", raw.strip()):
                if line.lower() not in {x.lower() for x in candidates}:
                    candidates.append(line)
        if len(candidates) >= 30:
            break
    if not candidates:
        terms = []
        for chunk in rows[:18]:
            try: terms.extend(json.loads(chunk.terms_json or "[]"))
            except Exception: pass
        counts = Counter(t for t in terms if len(t) > 4 and not t.isdigit())
        candidates = [w.replace('_',' ').title() for w,_ in counts.most_common(12)]
    return {"source_id": source.id, "title": source.title, "topics": [{"id": i+1, "name": name} for i,name in enumerate(candidates[:30])], "method": "offline_heading_extraction"}


@router.get("/digital-twin")
def digital_twin(user: User = Depends(current_user_or_demo), db: Session = Depends(get_db)):
    prefs = preferences_view(get_preferences(db, user.id))
    topics = db.query(UniversalTopic).filter_by(user_id=user.id).order_by(UniversalTopic.updated_at.desc()).limit(60).all()
    states = db.query(TopicLearningState).filter_by(user_id=user.id).all()
    goals = db.query(LearningGoal).filter_by(user_id=user.id, status="active").all()
    source_count = db.query(LearningSource).filter_by(user_id=user.id).count()
    reviews = review_dashboard(db, user.id)
    strengths = sorted(topics, key=lambda t: float(t.stage_score or 0), reverse=True)[:5]
    gaps = sorted(topics, key=lambda t: (float(t.stage_score or 0), -(t.confusion_count or 0)))[:5]
    return {
        "identity": {"user_id": user.id, "email": user.email},
        "preferences": prefs,
        "learning": {
            "topics_tracked": len(topics),
            "strengths": [{"name": t.name, "domain": t.domain, "stage_score": t.stage_score} for t in strengths],
            "priority_gaps": [{"name": t.name, "domain": t.domain, "gap": t.gap_summary, "stage_score": t.stage_score} for t in gaps],
            "pending_checks": [state_view(s) for s in states if s.waiting_for_answer][:8],
            "reviews_due": sum(1 for r in reviews if r["due"]),
        },
        "context": {"active_goals": len(goals), "source_count": source_count, "conversation_count": db.query(Conversation).filter_by(user_id=user.id).count()},
        "notice": "This is a learning profile inferred from Croix activity, not a psychological diagnosis or certified assessment.",
    }

@router.get("/study-plan/today")
def study_plan_today(minutes: int = Query(default=45, ge=10, le=240), user: User = Depends(current_user_or_demo), db: Session = Depends(get_db)):
    reviews = review_dashboard(db, user.id)
    goals = db.query(LearningGoal).filter_by(user_id=user.id, status="active").order_by(LearningGoal.updated_at.desc()).all()
    remaining = minutes
    blocks = []
    for review in [x for x in reviews if x["due"]][:4]:
        if remaining < 5: break
        duration = min(10, remaining)
        blocks.append({"type":"review", "topic": review["topic_slug"], "title": f"Review {review['topic_slug'].replace('-', ' ')}", "minutes": duration, "reason": f"Estimated recall {round(review['retention_probability']*100)}%."})
        remaining -= duration
    for goal in goals[:3]:
        if remaining < 10: break
        try: plan=json.loads(goal.plan_json or "[]")
        except Exception: plan=[]
        index=min(len(plan)-1, int(float(goal.progress or 0)*len(plan))) if plan else 0
        step=plan[index] if plan else {"title":"Work on goal", "detail":goal.description}
        duration=min(20, remaining)
        blocks.append({"type":"goal", "goal_id":goal.id, "title":f"{goal.title}: {step.get('title','Next step')}", "minutes":duration, "reason":step.get('detail','Continue the active learning goal.')})
        remaining -= duration
    if remaining >= 10:
        weak = db.query(UniversalTopic).filter_by(user_id=user.id).order_by(UniversalTopic.stage_score.asc()).first()
        if weak:
            blocks.append({"type":"gap", "topic":weak.slug, "title":f"Repair {weak.name}", "minutes":remaining, "reason":weak.gap_summary or "Strengthen a current knowledge gap."})
            remaining=0
    return {"requested_minutes": minutes, "scheduled_minutes": sum(x["minutes"] for x in blocks), "blocks": blocks}


# ------------------------ Google Classroom connector ------------------------
GOOGLE_SCOPES = [
    "openid", "email",
    "https://www.googleapis.com/auth/classroom.courses.readonly",
    "https://www.googleapis.com/auth/classroom.coursework.me.readonly",
    "https://www.googleapis.com/auth/classroom.announcements.readonly",
    "https://www.googleapis.com/auth/classroom.courseworkmaterials.readonly",
    "https://www.googleapis.com/auth/drive.readonly",
]


def _sign_state(user_id: int) -> str:
    payload = {"uid": user_id, "exp": int((datetime.now(timezone.utc) + timedelta(minutes=15)).timestamp()), "nonce": secrets.token_hex(8)}
    raw = base64.urlsafe_b64encode(json.dumps(payload).encode()).decode().rstrip("=")
    sig = hmac.new(settings.jwt_secret.encode(), raw.encode(), hashlib.sha256).hexdigest()
    return f"{raw}.{sig}"


def _verify_state(state: str) -> int:
    try:
        raw, sig = state.split(".", 1)
        expected = hmac.new(settings.jwt_secret.encode(), raw.encode(), hashlib.sha256).hexdigest()
        if not hmac.compare_digest(expected, sig):
            raise ValueError("bad signature")
        padded = raw + "=" * (-len(raw) % 4)
        payload = json.loads(base64.urlsafe_b64decode(padded).decode())
        if int(payload["exp"]) < int(datetime.now(timezone.utc).timestamp()):
            raise ValueError("expired")
        return int(payload["uid"])
    except Exception as exc:
        raise HTTPException(400, "Invalid or expired Google OAuth state") from exc


def _connected_view(row: ConnectedApp | None) -> dict:
    if not row:
        return {"provider": "google_classroom", "connected": False}
    try: meta = json.loads(row.meta_json or "{}")
    except Exception: meta = {}
    return {"provider": row.provider, "connected": True, "meta": meta, "updated_at": row.updated_at.isoformat() if row.updated_at else None}


@router.get("/connected-apps")
def connected_apps(user: User = Depends(current_user_or_demo), db: Session = Depends(get_db)):
    google = db.query(ConnectedApp).filter_by(user_id=user.id, provider="google_classroom").first()
    return {"apps": [_connected_view(google)]}


@router.delete("/connected-apps/google", status_code=204)
async def google_disconnect(user: User = Depends(current_user_or_demo), db: Session = Depends(get_db)):
    row = db.query(ConnectedApp).filter_by(user_id=user.id, provider="google_classroom").first()
    if row:
        token = decrypt_provider_key(row.encrypted_refresh_token or row.encrypted_access_token)
        db.delete(row); db.commit()
        try:
            async with httpx.AsyncClient(timeout=10) as client:
                await client.post('https://oauth2.googleapis.com/revoke', data={'token':token})
        except httpx.HTTPError:
            # Local credentials have still been removed; remote revoke can be
            # completed in the user's Google Account security settings.
            pass


@router.get("/connected-apps/google/start")
def google_start(response: Response, user: User = Depends(current_user_or_demo), db: Session = Depends(get_db)):
    if not settings.google_client_id or not settings.google_client_secret:
        raise HTTPException(409, "Set GOOGLE_CLIENT_ID and GOOGLE_CLIENT_SECRET first")
    state = _sign_state(user.id)
    verifier = secrets.token_urlsafe(48)
    digest = hashlib.sha256(state.encode()).hexdigest()
    db.add(OAuthAttempt(state_hash=digest, user_id=user.id, encrypted_verifier=encrypt_provider_key(verifier), expires_at=datetime.now(timezone.utc)+timedelta(minutes=15)))
    db.commit()
    response.set_cookie('croix-google-state', digest, max_age=900, httponly=True, secure=settings.cookie_secure, samesite='lax', path=settings.api_prefix+'/connected-apps/google')
    params = {
        "code_challenge": base64.urlsafe_b64encode(hashlib.sha256(verifier.encode()).digest()).decode().rstrip('='),
        "code_challenge_method": "S256",
        "client_id": settings.google_client_id,
        "redirect_uri": settings.google_oauth_redirect_url,
        "response_type": "code",
        "scope": " ".join(GOOGLE_SCOPES),
        "access_type": "offline",
        "prompt": "consent",
        "state": state,
    }
    return {"auth_url": "https://accounts.google.com/o/oauth2/v2/auth?" + urlencode(params)}


@router.get("/connected-apps/google/callback")
async def google_callback(request: Request, code: str = "", state: str = "", error: str | None = None, db: Session = Depends(get_db)):
    if error: raise HTTPException(400, "Google authorization was declined. You can reconnect from the Library.")
    user_id = _verify_state(state)
    digest = hashlib.sha256(state.encode()).hexdigest()
    if not hmac.compare_digest(request.cookies.get('croix-google-state',''), digest):
        raise HTTPException(400, "Google connection must finish in the browser where it started.")
    attempt = db.get(OAuthAttempt, digest)
    if not attempt or attempt.user_id != user_id or attempt.expires_at.replace(tzinfo=timezone.utc) < datetime.now(timezone.utc):
        raise HTTPException(400, "Google connection expired or already used. Start again.")
    verifier = decrypt_provider_key(attempt.encrypted_verifier)
    db.delete(attempt); db.commit()  # Consume state before any network call.
    async with httpx.AsyncClient(timeout=30) as client:
        res = await client.post("https://oauth2.googleapis.com/token", data={
            "client_id": settings.google_client_id,
            "client_secret": settings.google_client_secret,
            "code": code,
            "code_verifier": verifier,
            "grant_type": "authorization_code",
            "redirect_uri": settings.google_oauth_redirect_url,
        })
        if res.status_code >= 400:
            raise HTTPException(400, "Google OAuth token exchange failed")
        data = res.json()
        access = data.get("access_token") or ""
        refresh = data.get("refresh_token") or ""
        if not access:
            raise HTTPException(400, "Google did not return an access token")
        info = {}
        try:
            me = await client.get("https://www.googleapis.com/oauth2/v3/userinfo", headers={"Authorization": f"Bearer {access}"})
            if me.status_code < 400: info = me.json()
        except Exception:
            pass
    row = db.query(ConnectedApp).filter_by(user_id=user_id, provider="google_classroom").first()
    if not row:
        row = ConnectedApp(user_id=user_id, provider="google_classroom", encrypted_access_token="")
        db.add(row)
    row.encrypted_access_token = encrypt_provider_key(access)
    if refresh:
        row.encrypted_refresh_token = encrypt_provider_key(refresh)
    row.token_expires_at = datetime.now(timezone.utc) + timedelta(seconds=int(data.get("expires_in") or 3600))
    row.scopes_json = json.dumps(GOOGLE_SCOPES)
    row.meta_json = json.dumps({"email": info.get("email"), "name": info.get("name")})
    db.commit()
    response = RedirectResponse(settings.public_web_url.rstrip("/") + "/library?connected=google")
    response.delete_cookie('croix-google-state', path=settings.api_prefix+'/connected-apps/google')
    return response


async def _google_token(db: Session, row: ConnectedApp) -> str:
    now = datetime.now(timezone.utc)
    expiry = row.token_expires_at
    if expiry and expiry.tzinfo is None:
        expiry = expiry.replace(tzinfo=timezone.utc)
    access = decrypt_provider_key(row.encrypted_access_token)
    if not expiry or expiry > now + timedelta(minutes=2):
        return access
    refresh = decrypt_provider_key(row.encrypted_refresh_token) if row.encrypted_refresh_token else ""
    if not refresh:
        return access
    async with httpx.AsyncClient(timeout=30) as client:
        res = await client.post("https://oauth2.googleapis.com/token", data={
            "client_id": settings.google_client_id, "client_secret": settings.google_client_secret,
            "refresh_token": refresh, "grant_type": "refresh_token",
        })
        if res.status_code >= 400:
            raise HTTPException(401, "Google Classroom connection needs to be re-authorized")
        data = res.json()
    access = data["access_token"]
    row.encrypted_access_token = encrypt_provider_key(access)
    row.token_expires_at = now + timedelta(seconds=int(data.get("expires_in") or 3600))
    db.commit()
    return access


@router.get("/connected-apps/google/courses")
async def google_courses(user: User = Depends(current_user_or_demo), db: Session = Depends(get_db)):
    row = db.query(ConnectedApp).filter_by(user_id=user.id, provider="google_classroom").first()
    if not row:
        raise HTTPException(404, "Google Classroom is not connected")
    token = await _google_token(db, row)
    async with httpx.AsyncClient(timeout=30) as client:
        res = await client.get("https://classroom.googleapis.com/v1/courses", params={"courseStates": "ACTIVE"}, headers={"Authorization": f"Bearer {token}"})
    if res.status_code >= 400:
        raise HTTPException(res.status_code, "Could not read Google Classroom courses")
    return {"courses": res.json().get("courses", [])}


@router.get("/connected-apps/google/courses/{course_id}/materials")
async def google_materials(course_id: str, user: User = Depends(current_user_or_demo), db: Session = Depends(get_db)):
    row = db.query(ConnectedApp).filter_by(user_id=user.id, provider="google_classroom").first()
    if not row:
        raise HTTPException(404, "Google Classroom is not connected")
    token = await _google_token(db, row)
    headers = {"Authorization": f"Bearer {token}"}
    urls = [
        f"https://classroom.googleapis.com/v1/courses/{course_id}/courseWorkMaterials",
        f"https://classroom.googleapis.com/v1/courses/{course_id}/courseWork",
    ]
    items = []
    async with httpx.AsyncClient(timeout=30) as client:
        for url in urls:
            res = await client.get(url, headers=headers)
            if res.status_code >= 400:
                continue
            body = res.json()
            for obj in body.get("courseWorkMaterial", []) + body.get("courseWork", []):
                for material in obj.get("materials", []):
                    drive = material.get("driveFile", {}).get("driveFile") or material.get("driveFile")
                    if drive and drive.get("id"):
                        items.append({"title": obj.get("title") or drive.get("title"), "file_id": drive.get("id"), "name": drive.get("title"), "alternate_link": drive.get("alternateLink")})
    return {"materials": items}


@router.post("/connected-apps/google/import-drive")
async def google_import_drive(payload: DriveImportIn, user: User = Depends(current_user_or_demo), db: Session = Depends(get_db)):
    row = db.query(ConnectedApp).filter_by(user_id=user.id, provider="google_classroom").first()
    if not row:
        raise HTTPException(404, "Google Classroom is not connected")
    token = await _google_token(db, row)
    headers = {"Authorization": f"Bearer {token}"}
    meta_url = f"https://www.googleapis.com/drive/v3/files/{payload.file_id}?fields=id,name,mimeType"
    async with httpx.AsyncClient(timeout=60) as client:
        meta_res = await client.get(meta_url, headers=headers)
        if meta_res.status_code >= 400:
            raise HTTPException(meta_res.status_code, "Could not read Google Drive file metadata")
        meta = meta_res.json(); mime = meta.get("mimeType") or payload.mime_type
        if mime == "application/vnd.google-apps.document":
            res = await client.get(f"https://www.googleapis.com/drive/v3/files/{payload.file_id}/export", params={"mimeType": "application/pdf"}, headers=headers)
            mime = "application/pdf"; filename = (meta.get("name") or payload.name) + ".pdf"
        elif mime == "application/vnd.google-apps.presentation":
            res = await client.get(f"https://www.googleapis.com/drive/v3/files/{payload.file_id}/export", params={"mimeType": "application/vnd.openxmlformats-officedocument.presentationml.presentation"}, headers=headers)
            mime = "application/vnd.openxmlformats-officedocument.presentationml.presentation"; filename = (meta.get("name") or payload.name) + ".pptx"
        else:
            res = await client.get(f"https://www.googleapis.com/drive/v3/files/{payload.file_id}", params={"alt": "media"}, headers=headers)
            filename = meta.get("name") or payload.name
    if res.status_code >= 400:
        raise HTTPException(res.status_code, "Could not download Google Drive material")
    try:
        source = ingest_source(db, user_id=user.id, title=meta.get("name") or payload.name, data=res.content, mime=mime, filename=filename, source_uri=f"google-drive:{payload.file_id}")
        db.commit(); db.refresh(source)
        return source_view(source)
    except ValueError as exc:
        db.rollback(); raise HTTPException(422, str(exc)) from exc


# ------------------------ Open educational library ------------------------
@router.get("/open-books/search")
async def open_books_search(q: str = Query(min_length=2, max_length=160), user: User = Depends(current_user_or_demo)):
    """Low-volume discovery across lawful/open book catalogs.

    Croix returns catalog links; it does not bypass DRM, paywalls, borrowing rules,
    or copyright restrictions. Project Gutenberg is linked through its official
    human-facing search page to respect their automation guidance.
    """
    query = q.strip()
    open_library: list[dict] = []
    doab: list[dict] = []
    headers = {"User-Agent": "CroixLearning/4.2 (+https://croix.ai/contact)"}
    async with httpx.AsyncClient(timeout=12.0, headers=headers, follow_redirects=True) as client:
        try:
            r = await client.get("https://openlibrary.org/search.json", params={"q": query, "limit": 10, "fields": "key,title,author_name,first_publish_year,public_scan_b,ebook_access"})
            if r.status_code < 400:
                for item in (r.json().get("docs") or [])[:10]:
                    key = str(item.get("key") or "")
                    open_library.append({
                        "key": key,
                        "title": item.get("title") or "Untitled",
                        "authors": item.get("author_name") or [],
                        "year": item.get("first_publish_year"),
                        "public_scan_borrowable": bool(item.get("public_scan_b")) or item.get("ebook_access") in {"public","borrowable"},
                        "url": f"https://openlibrary.org{key}" if key.startswith("/") else None,
                    })
        except Exception:
            pass
        try:
            r = await client.get("https://directory.doabooks.org/rest/search", params={"query": query, "expand": "metadata"})
            if r.status_code < 400:
                raw = r.json()
                items = raw if isinstance(raw, list) else raw.get("_embedded", {}).get("searchResult", []) if isinstance(raw, dict) else []
                for item in items[:10]:
                    meta = item.get("metadata") or item.get("_embedded") or item
                    def vals(name):
                        value = meta.get(name) if isinstance(meta, dict) else None
                        if isinstance(value, list):
                            out=[]
                            for x in value:
                                if isinstance(x, dict): out.append(str(x.get("value") or x.get("text") or ""))
                                elif x is not None: out.append(str(x))
                            return [x for x in out if x]
                        return [str(value)] if value else []
                    title=(vals("dc.title") or vals("title") or ["Open-access book"])[0]
                    publishers=vals("dc.publisher") or vals("publisher")
                    handles=vals("dc.identifier.uri") or vals("handle") or vals("dc.identifier")
                    url=next((x for x in handles if x.startswith("http")), None)
                    if not url:
                        h=next((x for x in handles if "20.500." in x), None)
                        if h: url=f"https://directory.doabooks.org/handle/{h.strip('/')}"
                    doab.append({"title":title,"publisher":publishers[0] if publishers else "","handle":handles[0] if handles else "","url":url})
        except Exception:
            pass
    return {
        "query": query,
        "open_library": open_library,
        "doab": doab,
        "gutenberg_search_url": "https://www.gutenberg.org/ebooks/search/?query=" + urlencode({"q": query}).split("=",1)[1],
        "openstax_url": "https://openstax.org/subjects",
        "notice": "Links are for lawful discovery. Availability, license terms, and copyright status vary by work and country.",
    }


class ConversationPatch(BaseModel):
    title: str | None = Field(default=None, min_length=1, max_length=200)
    archived: bool | None = None
    pinned: bool | None = None
    expected_state_version: int | None = None

@router.patch('/conversations/{conversation_id}')
def conversation_patch(conversation_id: int, payload: ConversationPatch, user: User = Depends(current_user_or_demo), db: Session = Depends(get_db)):
    row = db.query(Conversation).filter_by(id=conversation_id, user_id=user.id).first()
    if not row: raise HTTPException(404, 'Conversation not found')
    if payload.expected_state_version is not None and payload.expected_state_version != row.state_version:
        raise HTTPException(409, 'Conversation changed. Refresh before editing.')
    if payload.title is not None: row.title = payload.title.strip() or 'New chat'
    data = json.loads(row.session_data or '{}'); ui = data.setdefault('_ui', {})
    for key in ('archived', 'pinned'):
        if getattr(payload, key) is not None: ui[key] = getattr(payload, key)
    row.session_data = json.dumps(data)
    row.state_version += 1
    db.commit()
    return {'id':row.id, 'title':row.title, 'mode':row.mode, 'state_version':row.state_version, 'updated_at':row.updated_at, **ui}

class SourcePatch(BaseModel):
    title: str = Field(min_length=1, max_length=240)

class SourceNote(BaseModel):
    title: str = Field(min_length=1, max_length=240)
    text: str = Field(min_length=8, max_length=200000)

@router.post('/library/notes')
def source_note(payload: SourceNote, user: User = Depends(current_user_or_demo), db: Session = Depends(get_db)):
    row = ingest_source(db, user_id=user.id, title=payload.title, data=payload.text.encode(), mime='text/markdown', filename=payload.title+'.md')
    row.kind = 'notes'; db.commit()
    return source_view(row)

def owned_source(db, user_id, source_id):
    row = db.query(LearningSource).filter_by(id=source_id, user_id=user_id).first()
    if row is None: raise HTTPException(404, 'Source not found')
    return row

@router.get('/library/{source_id}/detail')
def source_detail(source_id: int, user: User = Depends(current_user_or_demo), db: Session = Depends(get_db)):
    from .services.source_library import _decompress
    row = owned_source(db, user.id, source_id)
    chunks = db.query(SourceChunk).filter_by(source_id=row.id, user_id=user.id).order_by(SourceChunk.ordinal).all()
    return {**source_view(row, len(chunks)), 'chunks':[{'id':x.id, 'ordinal':x.ordinal, 'text':_decompress(x.compressed_b64)} for x in chunks], 'linked_topics':[x.topic_slug for x in db.query(SourceTopicLink).filter_by(source_id=row.id, user_id=user.id).all()]}

@router.patch('/library/{source_id}')
def source_patch(source_id: int, payload: SourcePatch, user: User = Depends(current_user_or_demo), db: Session = Depends(get_db)):
    row = owned_source(db, user.id, source_id); row.title = payload.title.strip()
    db.commit(); return source_view(row)

@router.get('/library/{source_id}/download')
def source_download(source_id: int, user: User = Depends(current_user_or_demo), db: Session = Depends(get_db)):
    from urllib.parse import quote
    row = owned_source(db, user.id, source_id); original = db.get(SourceOriginal, row.id)
    if original is None: raise HTTPException(404, 'This older source has no stored original. Its extracted text is still available.')
    name = (row.original_name or 'source').replace('\\','/').split('/')[-1]
    return Response(content=original.data, media_type='application/octet-stream', headers={'Content-Disposition':"attachment; filename*=UTF-8''"+quote(name), 'X-Content-Type-Options':'nosniff'})

@router.post('/library/{source_id}/reindex')
def source_reindex(source_id: int, user: User = Depends(current_user_or_demo), db: Session = Depends(get_db)):
    from .services.source_library import _decompress, _terms, _chunks, _compress
    row = owned_source(db, user.id, source_id)
    old = db.query(SourceChunk).filter_by(source_id=row.id).order_by(SourceChunk.ordinal).all()
    # Rebuild lexical terms from saved chunks without re-running an external model.
    for chunk in old:
        chunk.terms_json = json.dumps(_terms(_decompress(chunk.compressed_b64))[:700])
    db.commit(); return source_view(row, len(old))

class ImportedMessage(BaseModel):
    role: str = Field(pattern='^(user|assistant|xeno)$')
    text: str = Field(max_length=20000)

class ImportConversationIn(BaseModel):
    device_key: str = Field(min_length=8, max_length=100)
    title: str = Field(default='Imported device chat', max_length=200)
    mode: str = Field(default='curious', pattern='^(curious|exam|rescue)$')
    messages: list[ImportedMessage] = Field(min_length=1, max_length=2000)
    archived: bool = False
    pinned: bool = False

@router.post('/conversations/import')
def import_conversation(payload: ImportConversationIn, user: User = Depends(current_user_or_demo), db: Session = Depends(get_db)):
    """Import a separate device conversation; never overwrite server evidence/history."""
    from .models import TurnReceipt, Message
    digest = hashlib.sha256(payload.model_dump_json().encode()).hexdigest()
    request_key = 'sync:' + hashlib.sha256(payload.device_key.encode()).hexdigest()
    existing = db.query(TurnReceipt).filter_by(user_id=user.id, request_key=request_key).first()
    if existing:
        if existing.request_hash != digest:
            raise HTTPException(409, 'This device chat has already been imported with different content. Keep both copies and choose a new import key to import another version.')
        return json.loads(existing.response_json)
    if sum(len(m.text) for m in payload.messages)>4_000_000:
        raise HTTPException(413, 'Chat exceeds the 4 MB import limit; export it instead')
    conversation = Conversation(user_id=user.id, title=payload.title, mode=payload.mode, phase='imported',
        session_data=json.dumps({'_ui':{'archived':payload.archived,'pinned':payload.pinned},'origin':'device_import_unverified'}))
    db.add(conversation);db.flush()
    for message in payload.messages:
        db.add(Message(user_id=user.id,conversation_id=conversation.id,role='user' if message.role=='user' else 'xeno',content=message.text,provider=None if message.role=='user' else 'device_import'))
    result = {'id':conversation.id,'title':conversation.title,'mode':conversation.mode,'state_version':conversation.state_version,'archived':payload.archived,'pinned':payload.pinned,'created_at':str(conversation.created_at),'updated_at':str(conversation.updated_at),'local_only':False}
    db.add(TurnReceipt(user_id=user.id,request_key=request_key,request_hash=digest,response_json=json.dumps(result),created_at=datetime.now(timezone.utc)))
    db.commit()
    return result

class SourceUrlIn(BaseModel):
    url: str = Field(max_length=2000)
    title: str | None = Field(default=None,max_length=200)

@router.post('/library/url')
async def import_source_url(payload: SourceUrlIn, user: User = Depends(current_user_or_demo), db: Session = Depends(get_db)):
    from urllib.parse import urlparse, urljoin
    from html.parser import HTMLParser
    allowed=('gutenberg.org','openstax.org','assets.openstax.org','ocw.mit.edu')
    def validate(url):
        parsed=urlparse(url)
        if parsed.scheme!='https' or parsed.username or parsed.password or parsed.port not in (None,443) or not any(parsed.hostname==h or (parsed.hostname or '').endswith('.'+h) for h in allowed):
            raise HTTPException(400,'Supported HTTPS sources: Project Gutenberg, OpenStax and MIT OpenCourseWare. Upload other documents directly.')
    url=payload.url;validate(url);db.commit()
    async with httpx.AsyncClient(timeout=30,follow_redirects=False) as client:
        for _ in range(5):
            validate(url)
            async with client.stream('GET',url) as response:
                if response.is_redirect:
                    url=urljoin(url,response.headers.get('location',''));continue
                if response.status_code!=200:raise HTTPException(422,'The source could not be downloaded from the publisher')
                content=bytearray()
                async for chunk in response.aiter_bytes():
                    content.extend(chunk)
                    if len(content)>30*1024*1024:raise HTTPException(413,'Source exceeds 30 MB')
                mime=response.headers.get('content-type','text/plain').split(';')[0];break
        else:raise HTTPException(422,'Too many source redirects')
    extracted=None
    if mime in {'text/html','application/xhtml+xml'}:
        class TextParser(HTMLParser):
            def __init__(self):super().__init__();self.parts=[];self.skip=0
            def handle_starttag(self,tag,attrs):
                if tag in {'script','style','noscript'}:self.skip+=1
            def handle_endtag(self,tag):
                if tag in {'script','style','noscript'}:self.skip=max(0,self.skip-1)
            def handle_data(self,data):
                if not self.skip:self.parts.append(data)
        parser=TextParser();parser.feed(bytes(content).decode('utf-8',errors='replace'));extracted='\n'.join(x.strip() for x in parser.parts if x.strip())
    filename=urlparse(url).path.rsplit('/',1)[-1] or 'source.txt'
    if extracted is not None:filename='source.html'
    try:
        source=ingest_source(db,user_id=user.id,filename=filename,mime=mime,data=bytes(content),title=payload.title or filename,source_uri=url,extracted_text=extracted)
    except ValueError as exc:
        db.rollback()
        raise HTTPException(422,str(exc)) from exc
    db.commit();return source_view(source)

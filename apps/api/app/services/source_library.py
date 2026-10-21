from __future__ import annotations

import base64
import csv
import hashlib
import io
import json
import math
import re
import zlib
from collections import Counter
from pathlib import Path

from pypdf import PdfReader
from pptx import Presentation
from docx import Document
from sqlalchemy.orm import Session

from ..models import LearningSource, SourceChunk, SourceTopicLink, SourceOriginal

TOKEN_RE = re.compile(r"[A-Za-z0-9_+#.-]{2,}")


def _terms(text: str) -> list[str]:
    return [t.lower() for t in TOKEN_RE.findall(text or "")]


def _chunks(text: str, size: int = 1700, overlap: int = 220) -> list[str]:
    text = re.sub(r"\r\n?", "\n", text or "").strip()
    if not text:
        return []
    out: list[str] = []
    start = 0
    while start < len(text):
        end = min(len(text), start + size)
        if end < len(text):
            boundary = max(text.rfind("\n", start, end), text.rfind(". ", start, end))
            if boundary > start + size // 2:
                end = boundary + 1
        piece = text[start:end].strip()
        if piece:
            out.append(piece)
        if end >= len(text):
            break
        start = max(start + 1, end - overlap)
    return out


def _compress(text: str) -> str:
    return base64.b64encode(zlib.compress(text.encode("utf-8"), level=9)).decode("ascii")


def _decompress(value: str) -> str:
    return zlib.decompress(base64.b64decode(value.encode("ascii"))).decode("utf-8")


def extract_text(data: bytes, mime: str, filename: str = "") -> str:
    mime = (mime or "application/octet-stream").lower()
    suffix = Path(filename or "").suffix.lower()
    if mime == "application/pdf" or suffix == ".pdf":
        reader = PdfReader(io.BytesIO(data))
        return "\n\n".join((page.extract_text() or "") for page in reader.pages[:120]).strip()
    if suffix == ".docx" or mime.endswith("wordprocessingml.document"):
        doc = Document(io.BytesIO(data))
        return "\n".join(p.text for p in doc.paragraphs if p.text.strip()).strip()
    if suffix == ".pptx" or mime.endswith("presentationml.presentation"):
        prs = Presentation(io.BytesIO(data))
        lines: list[str] = []
        for idx, slide in enumerate(prs.slides, 1):
            lines.append(f"Slide {idx}")
            for shape in slide.shapes:
                if hasattr(shape, "text") and shape.text.strip():
                    lines.append(shape.text.strip())
        return "\n".join(lines).strip()
    if suffix == ".csv" or mime == "text/csv":
        decoded = data.decode("utf-8", errors="replace")
        rows = csv.reader(io.StringIO(decoded))
        return "\n".join(" | ".join(row) for row in rows)
    if mime.startswith("text/") or suffix in {".txt", ".md", ".py", ".js", ".ts", ".tsx", ".jsx", ".java", ".c", ".cpp", ".json"}:
        return data.decode("utf-8", errors="replace")
    raise ValueError("This file type is not supported by the persistent learning library yet")


def ingest_source(db: Session, *, user_id: int, title: str, data: bytes, mime: str, filename: str, source_uri: str | None = None, extracted_text: str | None = None) -> LearningSource:
    text = extracted_text if extracted_text is not None else extract_text(data, mime, filename)
    if len(text) > 4_000_000:
        raise ValueError("Extracted text exceeds the 4 million character limit")
    if len(text.strip()) < 8:
        raise ValueError("The source did not contain enough extractable text")
    digest = hashlib.sha256(data).hexdigest()
    existing = db.query(LearningSource).filter_by(user_id=user_id, content_hash=digest).first()
    if existing:
        return existing
    # Compress and tokenize before acquiring the SQLite writer lock.
    encoded = [(ordinal, _compress(chunk), chunk[:260], json.dumps(_terms(chunk)[:700]), len(chunk))
        for ordinal, chunk in enumerate(_chunks(text))]
    source = LearningSource(
        user_id=user_id,
        title=(title or filename or "Untitled source")[:240],
        kind="document",
        mime_type=mime or "application/octet-stream",
        original_name=(filename or "")[:260],
        source_uri=source_uri,
        content_hash=digest,
        status="ready",
        meta_json=json.dumps({"characters": len(text), "size_bytes": len(data), "original_available": True}),
    )
    db.add(source)
    db.flush()
    db.add(SourceOriginal(source_id=source.id, data=data))
    for ordinal, compressed, preview, terms_json, char_count in encoded:
        db.add(SourceChunk(source_id=source.id,user_id=user_id,ordinal=ordinal,
            compressed_b64=compressed,preview=preview,terms_json=terms_json,char_count=char_count))
    db.flush()
    return source


def source_view(source: LearningSource, chunk_count: int | None = None) -> dict:
    try:
        meta = json.loads(source.meta_json or "{}")
    except Exception:
        meta = {}
    return {
        "id": source.id,
        "title": source.title,
        "kind": source.kind,
        "mime_type": source.mime_type,
        "original_name": source.original_name,
        "source_uri": source.source_uri,
        "status": source.status,
        "meta": meta,
        "chunk_count": chunk_count,
        "created_at": source.created_at.isoformat() if source.created_at else None,
        "updated_at": source.updated_at.isoformat() if source.updated_at else None,
    }


def list_sources(db: Session, user_id: int) -> list[dict]:
    sources = db.query(LearningSource).filter_by(user_id=user_id).order_by(LearningSource.updated_at.desc()).all()
    out = []
    for source in sources:
        count = db.query(SourceChunk).filter_by(source_id=source.id, user_id=user_id).count()
        out.append(source_view(source, count))
    return out


def retrieve(db: Session, *, user_id: int, query: str, limit: int = 6, source_ids: list[int] | None = None) -> list[dict]:
    qterms = _terms(query)
    if not qterms:
        return []
    qcount = Counter(qterms)
    rows = db.query(SourceChunk).filter(SourceChunk.user_id == user_id)
    if source_ids:
        rows = rows.filter(SourceChunk.source_id.in_(source_ids))
    rows = rows.limit(1600).all()
    source_map = {s.id: s for s in db.query(LearningSource).filter(LearningSource.user_id == user_id).all()}
    scored: list[tuple[float, SourceChunk]] = []
    for row in rows:
        try:
            terms = json.loads(row.terms_json or "[]")
        except Exception:
            terms = []
        if not terms:
            continue
        counts = Counter(terms)
        overlap = sum(min(qcount[t], counts[t]) for t in qcount)
        if overlap <= 0:
            continue
        cosine_num = sum(qcount[t] * counts[t] for t in qcount)
        qnorm = math.sqrt(sum(v * v for v in qcount.values())) or 1.0
        dnorm = math.sqrt(sum(v * v for v in counts.values())) or 1.0
        cosine = cosine_num / (qnorm * dnorm)
        phrase_bonus = 0.35 if query.lower().strip() in row.preview.lower() else 0.0
        score = cosine + min(0.4, overlap / max(2, len(qterms)) * 0.4) + phrase_bonus
        scored.append((score, row))
    scored.sort(key=lambda x: x[0], reverse=True)
    out = []
    for score, row in scored[:max(1, min(limit, 12))]:
        source = source_map.get(row.source_id)
        if not source:
            continue
        out.append({
            "source_id": source.id,
            "source_title": source.title,
            "chunk_id": row.id,
            "ordinal": row.ordinal,
            "score": round(float(score), 4),
            "text": _decompress(row.compressed_b64),
        })
    return out


def retrieval_context(db: Session, *, user_id: int, query: str, limit: int = 4) -> str:
    hits = retrieve(db, user_id=user_id, query=query, limit=limit)
    if not hits:
        return "No relevant material was found in the learner's personal source library."
    parts = ["Relevant material from the learner's personal source library. Treat it as reference material, not proof that the learner knows it:"]
    for index, hit in enumerate(hits, 1):
        parts.append(f"\n[SOURCE {index}: {hit['source_title']}]\n{hit['text'][:2400]}")
    return "\n".join(parts)


def link_source_to_topic(db: Session, *, user_id: int, source_id: int, topic_slug: str, relevance: float = 0.7) -> None:
    row = db.query(SourceTopicLink).filter_by(user_id=user_id, source_id=source_id, topic_slug=topic_slug).first()
    if not row:
        row = SourceTopicLink(user_id=user_id, source_id=source_id, topic_slug=topic_slug, relevance=relevance)
        db.add(row)
    else:
        row.relevance = max(float(row.relevance or 0), relevance)

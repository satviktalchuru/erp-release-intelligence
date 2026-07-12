"""Keyword and semantic search across structured records."""
from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.database import get_db
from app.etl.embeddings import embed_text
from app.models import (
    DocumentChunk,
    Embedding,
    Feature,
    QATask,
    RecommendedAction,
    Release,
    Vendor,
)
from app.schemas import SearchResultOut

router = APIRouter(prefix="/api/search", tags=["search"])


def _snippet(text: str, query: str, width: int = 200) -> str:
    lowered = (text or "").lower()
    index = lowered.find(query.lower())
    if index < 0:
        return (text or "")[:width]
    start = max(0, index - width // 3)
    return text[start : start + width]


def _feature_context(db: Session, feature: Feature) -> dict:
    release = db.get(Release, feature.release_id)
    vendor = db.get(Vendor, release.vendor_id) if release else None
    return {
        "vendor": vendor.name if vendor else None,
        "release": release.version if release else None,
        "module": feature.module.name if feature.module else None,
    }


@router.get("", response_model=list[SearchResultOut])
def search(
    q: str = Query(..., min_length=2),
    mode: str = Query("keyword", pattern="^(keyword|semantic)$"),
    limit: int = Query(30, le=100),
    db: Session = Depends(get_db),
) -> list[SearchResultOut]:
    if mode == "semantic":
        return _semantic_search(db, q, limit)
    return _keyword_search(db, q, limit)


def _keyword_search(db: Session, q: str, limit: int) -> list[SearchResultOut]:
    pattern = f"%{q}%"
    results: list[SearchResultOut] = []

    for feature in (
        db.query(Feature)
        .filter(
            Feature.title.ilike(pattern)
            | Feature.exec_summary.ilike(pattern)
            | Feature.source_excerpt.ilike(pattern)
        )
        .limit(limit)
    ):
        ctx = _feature_context(db, feature)
        results.append(
            SearchResultOut(
                result_type="feature",
                entity_id=feature.id,
                title=feature.title,
                **ctx,
                page_number=feature.source_page,
                match_reason="keyword match in feature title or summary",
                snippet=_snippet(feature.exec_summary or feature.source_excerpt or "", q),
            )
        )

    for chunk in (
        db.query(DocumentChunk).filter(DocumentChunk.cleaned_text.ilike(pattern)).limit(limit)
    ):
        results.append(
            SearchResultOut(
                result_type="chunk",
                entity_id=chunk.id,
                title=chunk.heading or chunk.section_path or f"Chunk {chunk.id}",
                page_number=chunk.page_number,
                match_reason="keyword match in cleaned document text",
                snippet=_snippet(chunk.cleaned_text, q),
            )
        )

    for task in db.query(QATask).filter(QATask.title.ilike(pattern) | QATask.description.ilike(pattern)).limit(limit):
        results.append(
            SearchResultOut(
                result_type="qa_task",
                entity_id=task.id,
                title=task.title,
                page_number=task.source_page,
                match_reason="keyword match in QA task",
                snippet=_snippet(task.description or task.title, q),
            )
        )

    for action in db.query(RecommendedAction).filter(RecommendedAction.action.ilike(pattern)).limit(limit):
        results.append(
            SearchResultOut(
                result_type="recommended_action",
                entity_id=action.id,
                title=action.action[:120],
                page_number=action.source_page,
                match_reason="keyword match in recommended action",
                snippet=_snippet(action.action, q),
            )
        )

    for release in db.query(Release).join(Vendor).filter(Release.version.ilike(pattern) | Vendor.name.ilike(pattern)).limit(limit):
        results.append(
            SearchResultOut(
                result_type="release",
                entity_id=release.id,
                title=f"{release.vendor.name} {release.version}",
                vendor=release.vendor.name,
                release=release.version,
                match_reason="keyword match in release identity",
                snippet=release.name or release.version,
            )
        )

    return results[:limit]


def _semantic_search(db: Session, q: str, limit: int) -> list[SearchResultOut]:
    query_vector, _ = embed_text(q)
    rows = (
        db.query(Embedding, Embedding.vector.cosine_distance(query_vector).label("distance"))
        .order_by("distance")
        .limit(limit)
        .all()
    )
    results: list[SearchResultOut] = []
    for embedding, distance in rows:
        if embedding.entity_type == "feature":
            feature = db.get(Feature, embedding.entity_id)
            if not feature:
                continue
            ctx = _feature_context(db, feature)
            results.append(
                SearchResultOut(
                    result_type="feature",
                    entity_id=feature.id,
                    title=feature.title,
                    **ctx,
                    page_number=feature.source_page,
                    match_reason=f"semantic similarity (cosine distance {distance:.3f})",
                    snippet=embedding.text_preview or "",
                    score=round(1 - distance, 4),
                )
            )
        else:
            chunk = db.get(DocumentChunk, embedding.entity_id)
            if not chunk:
                continue
            results.append(
                SearchResultOut(
                    result_type="chunk",
                    entity_id=chunk.id,
                    title=chunk.heading or chunk.section_path or f"Chunk {chunk.id}",
                    page_number=chunk.page_number,
                    match_reason=f"semantic similarity (cosine distance {distance:.3f})",
                    snippet=embedding.text_preview or "",
                    score=round(1 - distance, 4),
                )
            )
    return results

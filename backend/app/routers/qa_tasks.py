"""QA task endpoints."""
from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session, joinedload

from app.database import get_db
from app.models import Feature, QATask, Release
from app.schemas import QATaskOut

router = APIRouter(prefix="/api/qa-tasks", tags=["qa-tasks"])


@router.get("", response_model=list[QATaskOut])
def list_qa_tasks(
    feature_id: int | None = None,
    release_id: int | None = None,
    task_type: str | None = None,
    priority: str | None = None,
    limit: int = Query(500, le=2000),
    db: Session = Depends(get_db),
) -> list[QATaskOut]:
    query = db.query(QATask).options(joinedload(QATask.feature))
    if feature_id:
        query = query.filter(QATask.feature_id == feature_id)
    if release_id:
        query = query.filter(QATask.release_id == release_id)
    if task_type:
        query = query.filter(QATask.task_type == task_type)
    if priority:
        query = query.filter(QATask.priority == priority)

    tasks = query.order_by(QATask.id.desc()).limit(limit).all()
    releases = {
        r.id: r.version
        for r in db.query(Release).filter(Release.id.in_({t.release_id for t in tasks}))
    } if tasks else {}
    return [
        QATaskOut(
            id=t.id,
            feature_id=t.feature_id,
            feature_title=t.feature.title if t.feature else None,
            release_version=releases.get(t.release_id),
            task_type=t.task_type,
            title=t.title,
            description=t.description,
            priority=t.priority,
            risk_level=t.risk_level,
            owner_role=t.owner_role,
            source_page=t.source_page,
            generated_reason=t.generated_reason,
        )
        for t in tasks
    ]

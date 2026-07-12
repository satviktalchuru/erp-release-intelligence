"""System health and settings endpoints for operators."""
import shutil
from pathlib import Path

from fastapi import APIRouter, Depends
from pydantic import BaseModel
from sqlalchemy import func, text
from sqlalchemy.orm import Session

from app.config import DB_TUNABLE_KEYS, refresh_runtime_settings, settings
from app.database import get_db
from app.models import AppSetting, PipelineRun, ProcessingLog, Upload

router = APIRouter(prefix="/api/system", tags=["system"])


def _dir_size(path: Path) -> int:
    return sum(f.stat().st_size for f in path.rglob("*") if f.is_file())


def _mask(value: str) -> str:
    if not value:
        return ""
    if len(value) <= 8:
        return "•" * len(value)
    return f"{value[:3]}…{value[-4:]}"


@router.get("/health")
def health(db: Session = Depends(get_db)) -> dict:
    # Database + pgvector
    db_ok = True
    pgvector_version = None
    try:
        row = db.execute(
            text("SELECT extversion FROM pg_extension WHERE extname = 'vector'")
        ).first()
        pgvector_version = row[0] if row else None
    except Exception:
        db_ok = False

    # Disk
    usage = shutil.disk_usage(settings.data_dir)
    landing_bytes = _dir_size(settings.landing_dir)
    bronze_bytes = _dir_size(settings.bronze_dir)

    # Queue
    status_counts = {
        status: count
        for status, count in db.query(Upload.status, func.count(Upload.id)).group_by(Upload.status)
    }
    running = (
        db.query(PipelineRun).filter(PipelineRun.status == "running").order_by(PipelineRun.id.desc()).first()
    )
    active_stage = None
    if running:
        stage = (
            db.query(ProcessingLog)
            .filter(ProcessingLog.run_id == running.id, ProcessingLog.status == "running")
            .order_by(ProcessingLog.stage_order.desc())
            .first()
        )
        active_stage = stage.stage if stage else None

    failures = [
        {
            "run_id": log.run_id,
            "stage": log.stage,
            "error": (log.error or "")[:300],
            "finished_at": log.finished_at,
        }
        for log in (
            db.query(ProcessingLog)
            .filter(ProcessingLog.status == "failed")
            .order_by(ProcessingLog.id.desc())
            .limit(5)
        )
    ]

    refresh_runtime_settings(db)
    return {
        "database": {"ok": db_ok, "pgvector_version": pgvector_version},
        "disk": {
            "total_bytes": usage.total,
            "free_bytes": usage.free,
            "landing_bytes": landing_bytes,
            "bronze_bytes": bronze_bytes,
        },
        "queue": {
            "upload_status_counts": status_counts,
            "running_run_id": running.id if running else None,
            "active_stage": active_stage,
        },
        "modes": {
            "enrichment": "llm" if settings.openai_api_key else "rules",
            "embeddings": "openai" if settings.openai_api_key else "hash",
            "openai_model": settings.openai_model,
            "embedding_model": settings.embedding_model,
            "embedding_dim": settings.embedding_dim,
        },
        "recent_failures": failures,
    }


class SettingsUpdate(BaseModel):
    openai_api_key: str | None = None
    openai_model: str | None = None
    embedding_model: str | None = None


@router.get("/settings")
def get_settings(db: Session = Depends(get_db)) -> dict:
    refresh_runtime_settings(db)
    return {
        "openai_api_key": _mask(settings.openai_api_key),
        "openai_model": settings.openai_model,
        "embedding_model": settings.embedding_model,
        "embedding_dim": settings.embedding_dim,
    }


@router.put("/settings")
def update_settings(update: SettingsUpdate, db: Session = Depends(get_db)) -> dict:
    changed = []
    for key in DB_TUNABLE_KEYS:
        value = getattr(update, key, None)
        if value is None:
            continue
        row = db.get(AppSetting, key)
        if row is None:
            row = AppSetting(key=key)
            db.add(row)
        row.value = value
        changed.append(key)
    db.commit()
    refresh_runtime_settings(db)
    return {"updated": changed}

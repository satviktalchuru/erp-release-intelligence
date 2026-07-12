"""Validation result endpoints."""
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session, joinedload

from app.database import get_db
from app.etl.quality import run_quality_checks
from app.models import DataQualityRun
from app.schemas import DataQualityResultOut

router = APIRouter(prefix="/api/data-quality", tags=["data-quality"])


@router.get("/runs")
def list_dq_runs(db: Session = Depends(get_db)) -> list[dict]:
    runs = (
        db.query(DataQualityRun)
        .options(joinedload(DataQualityRun.results))
        .order_by(DataQualityRun.started_at.desc())
        .limit(20)
        .all()
    )
    return [
        {
            "id": run.id,
            "run_id": run.run_id,
            "status": run.status,
            "started_at": run.started_at,
            "finished_at": run.finished_at,
            "results": [
                DataQualityResultOut.model_validate(r).model_dump() for r in run.results
            ],
        }
        for run in runs
    ]


@router.post("/runs")
def trigger_dq_run(db: Session = Depends(get_db)) -> dict:
    dq_run = run_quality_checks(db, run_id=None)
    db.commit()
    return {"id": dq_run.id, "status": dq_run.status}

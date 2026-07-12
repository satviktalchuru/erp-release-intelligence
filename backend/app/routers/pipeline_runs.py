"""Pipeline run observability endpoints."""
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session, joinedload

from app.database import get_db
from app.models import PipelineRun
from app.schemas import PipelineRunOut, ProcessingLogOut

router = APIRouter(prefix="/api/pipeline-runs", tags=["pipeline-runs"])


def _to_out(run: PipelineRun) -> PipelineRunOut:
    return PipelineRunOut(
        id=run.id,
        upload_id=run.upload_id,
        file_name=run.upload.file_name if run.upload else None,
        status=run.status,
        started_at=run.started_at,
        finished_at=run.finished_at,
        error=run.error,
        retry_count=run.retry_count,
        logs=[
            ProcessingLogOut.model_validate(log)
            for log in sorted(run.logs, key=lambda l: l.stage_order)
        ],
    )


@router.get("", response_model=list[PipelineRunOut])
def list_runs(db: Session = Depends(get_db)) -> list[PipelineRunOut]:
    runs = (
        db.query(PipelineRun)
        .options(joinedload(PipelineRun.logs), joinedload(PipelineRun.upload))
        .order_by(PipelineRun.started_at.desc())
        .limit(100)
        .all()
    )
    return [_to_out(run) for run in runs]


@router.post("/{run_id}/cancel")
def cancel_run(run_id: int, db: Session = Depends(get_db)) -> dict:
    run = db.get(PipelineRun, run_id)
    if not run:
        raise HTTPException(status_code=404, detail="Run not found")
    if run.status != "running":
        raise HTTPException(status_code=409, detail=f"Run is {run.status}, not running")
    run.cancel_requested = True
    db.commit()
    return {"cancel_requested": run_id}


@router.get("/{run_id}", response_model=PipelineRunOut)
def get_run(run_id: int, db: Session = Depends(get_db)) -> PipelineRunOut:
    run = (
        db.query(PipelineRun)
        .options(joinedload(PipelineRun.logs), joinedload(PipelineRun.upload))
        .filter(PipelineRun.id == run_id)
        .first()
    )
    if not run:
        raise HTTPException(status_code=404, detail="Run not found")
    return _to_out(run)

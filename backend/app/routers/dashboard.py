"""Dashboard analytics endpoint."""
from fastapi import APIRouter, Depends
from sqlalchemy import func
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import (
    Feature,
    Module,
    PipelineRun,
    ProcessingLog,
    QATask,
    RecommendedAction,
    Release,
    Upload,
    Vendor,
)
from app.routers.features import _base_fields
from app.routers.uploads import _to_out as upload_to_out
from app.schemas import DashboardOut, FeatureOut

router = APIRouter(prefix="/api/dashboard", tags=["dashboard"])

RISK_ORDER = {"Critical": 0, "High": 1, "Medium": 2, "Low": 3}


@router.get("", response_model=DashboardOut)
def dashboard(db: Session = Depends(get_db)) -> DashboardOut:
    total_releases = db.query(Release).count()
    total_features = db.query(Feature).count()
    high_risk = db.query(Feature).filter(Feature.risk.in_(["High", "Critical"])).count()
    deprecated = db.query(Feature).filter(Feature.is_deprecated.is_(True)).count()
    mandatory = db.query(RecommendedAction).filter(RecommendedAction.is_mandatory.is_(True)).count()
    qa_count = db.query(QATask).count()
    failed_stages = db.query(ProcessingLog).filter(ProcessingLog.status == "failed").count()

    durations = [
        (run.finished_at - run.started_at).total_seconds()
        for run in db.query(PipelineRun).filter(PipelineRun.status == "completed")
        if run.finished_at
    ]
    avg_seconds = round(sum(durations) / len(durations), 1) if durations else None

    by_vendor = [
        {"label": name, "value": count}
        for name, count in (
            db.query(Vendor.name, func.count(Feature.id))
            .join(Release, Release.vendor_id == Vendor.id)
            .join(Feature, Feature.release_id == Release.id)
            .group_by(Vendor.name)
            .all()
        )
    ]
    by_module = [
        {"label": name, "value": count}
        for name, count in (
            db.query(Module.name, func.count(Feature.id))
            .join(Feature, Feature.module_id == Module.id)
            .group_by(Module.name)
            .order_by(func.count(Feature.id).desc())
            .limit(12)
            .all()
        )
    ]
    categories = [
        {"label": category, "value": count}
        for category, count in db.query(Feature.category, func.count(Feature.id)).group_by(Feature.category).all()
    ]
    risks = [
        {"label": risk, "value": count}
        for risk, count in db.query(Feature.risk, func.count(Feature.id)).group_by(Feature.risk).all()
    ]
    qa_by_release = [
        {"label": version, "value": count}
        for version, count in (
            db.query(Release.version, func.count(QATask.id))
            .join(QATask, QATask.release_id == Release.id)
            .group_by(Release.version)
            .all()
        )
    ]

    recent_uploads = [
        upload_to_out(db, u)
        for u in db.query(Upload).order_by(Upload.uploaded_at.desc()).limit(5)
    ]
    top_risk = sorted(
        db.query(Feature).filter(Feature.risk.in_(["Critical", "High"])).limit(50).all(),
        key=lambda f: RISK_ORDER.get(f.risk, 9),
    )[:8]
    mandatory_actions = [
        {
            "id": a.id,
            "action": a.action,
            "priority": a.priority,
            "feature_id": a.feature_id,
            "source_page": a.source_page,
        }
        for a in (
            db.query(RecommendedAction)
            .filter(RecommendedAction.is_mandatory.is_(True))
            .order_by(RecommendedAction.id.desc())
            .limit(8)
        )
    ]

    return DashboardOut(
        total_releases=total_releases,
        total_features=total_features,
        high_risk_changes=high_risk,
        deprecated_count=deprecated,
        mandatory_actions=mandatory,
        qa_task_count=qa_count,
        avg_processing_seconds=avg_seconds,
        failed_stages=failed_stages,
        features_by_vendor=by_vendor,
        features_by_module=by_module,
        change_categories=categories,
        risk_distribution=risks,
        qa_by_release=qa_by_release,
        recent_uploads=recent_uploads,
        highest_risk_features=[FeatureOut(**_base_fields(f)) for f in top_risk],
        mandatory_action_list=mandatory_actions,
    )

"""Release browsing endpoints with vendor/module/risk filters."""
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import DataQualityRun, Feature, Module, Release, Upload, Vendor
from app.schemas import ReleaseOut

router = APIRouter(prefix="/api/releases", tags=["releases"])


def _to_out(db: Session, release: Release) -> ReleaseOut:
    features = db.query(Feature).filter(Feature.release_id == release.id).all()
    module_ids = {f.module_id for f in features if f.module_id}
    modules = (
        [m.name for m in db.query(Module).filter(Module.id.in_(module_ids))]
        if module_ids
        else []
    )
    upload = db.get(Upload, release.upload_id) if release.upload_id else None
    latest_dq = db.query(DataQualityRun).order_by(DataQualityRun.started_at.desc()).first()
    return ReleaseOut(
        id=release.id,
        vendor_name=release.vendor.name,
        version=release.version,
        name=release.name,
        release_date=release.release_date,
        source_file=upload.file_name if upload else None,
        upload_id=release.upload_id,
        modules=sorted(modules),
        feature_count=len(features),
        high_risk_count=sum(1 for f in features if f.risk in ("High", "Critical")),
        mandatory_count=sum(1 for f in features if f.is_mandatory),
        dq_status=latest_dq.status if latest_dq else None,
    )


@router.get("", response_model=list[ReleaseOut])
def list_releases(
    vendor: str | None = None,
    version: str | None = None,
    module: str | None = None,
    category: str | None = None,
    impact: str | None = None,
    risk: str | None = None,
    mandatory_only: bool = Query(False),
    deprecated_only: bool = Query(False),
    db: Session = Depends(get_db),
) -> list[ReleaseOut]:
    query = db.query(Release).join(Vendor)
    if vendor:
        query = query.filter(Vendor.name.ilike(f"%{vendor}%"))
    if version:
        query = query.filter(Release.version.ilike(f"%{version}%"))

    needs_feature_join = any([module, category, impact, risk, mandatory_only, deprecated_only])
    if needs_feature_join:
        query = query.join(Feature, Feature.release_id == Release.id)
        if module:
            query = query.join(Module, Feature.module_id == Module.id).filter(
                Module.name.ilike(f"%{module}%")
            )
        if category:
            query = query.filter(Feature.category == category)
        if impact:
            query = query.filter(Feature.impact == impact)
        if risk:
            query = query.filter(Feature.risk == risk)
        if mandatory_only:
            query = query.filter(Feature.is_mandatory.is_(True))
        if deprecated_only:
            query = query.filter(Feature.is_deprecated.is_(True))
        query = query.distinct()

    releases = query.order_by(Release.created_at.desc()).all()
    return [_to_out(db, r) for r in releases]


@router.get("/{release_id}", response_model=ReleaseOut)
def get_release(release_id: int, db: Session = Depends(get_db)) -> ReleaseOut:
    release = db.get(Release, release_id)
    if not release:
        raise HTTPException(status_code=404, detail="Release not found")
    return _to_out(db, release)

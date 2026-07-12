"""Feature browsing endpoints: filterable table plus full detail panel."""
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session, joinedload

from app.database import get_db
from app.models import Feature, Module, Release, Vendor
from app.schemas import FeatureDetailOut, FeatureOut, RecommendedActionOut

router = APIRouter(prefix="/api/features", tags=["features"])


def _base_fields(feature: Feature) -> dict:
    return {
        "id": feature.id,
        "title": feature.title,
        "vendor_name": feature.release.vendor.name if feature.release else None,
        "release_version": feature.release.version if feature.release else None,
        "release_id": feature.release_id,
        "module_name": feature.module.name if feature.module else None,
        "submodule": feature.submodule,
        "category": feature.category,
        "impact": feature.impact,
        "risk": feature.risk,
        "is_mandatory": feature.is_mandatory,
        "is_deprecated": feature.is_deprecated,
        "is_preview": feature.is_preview,
        "is_ga": feature.is_ga,
        "source_page": feature.source_page,
        "chunk_id": feature.chunk_id,
    }


@router.get("", response_model=list[FeatureOut])
def list_features(
    vendor: str | None = None,
    release_id: int | None = None,
    module: str | None = None,
    category: str | None = None,
    impact: str | None = None,
    risk: str | None = None,
    mandatory_only: bool = Query(False),
    deprecated_only: bool = Query(False),
    q: str | None = None,
    limit: int = Query(200, le=1000),
    db: Session = Depends(get_db),
) -> list[FeatureOut]:
    query = db.query(Feature).options(
        joinedload(Feature.release).joinedload(Release.vendor),
        joinedload(Feature.module),
    )
    if vendor:
        query = query.join(Release, Feature.release_id == Release.id).join(Vendor).filter(
            Vendor.name.ilike(f"%{vendor}%")
        )
    if release_id:
        query = query.filter(Feature.release_id == release_id)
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
    if q:
        query = query.filter(Feature.title.ilike(f"%{q}%"))

    features = query.order_by(Feature.id.desc()).limit(limit).all()
    return [FeatureOut(**_base_fields(f)) for f in features]


@router.get("/{feature_id}", response_model=FeatureDetailOut)
def get_feature(feature_id: int, db: Session = Depends(get_db)) -> FeatureDetailOut:
    feature = (
        db.query(Feature)
        .options(
            joinedload(Feature.release).joinedload(Release.vendor),
            joinedload(Feature.module),
            joinedload(Feature.entities),
            joinedload(Feature.actions),
        )
        .filter(Feature.id == feature_id)
        .first()
    )
    if not feature:
        raise HTTPException(status_code=404, detail="Feature not found")

    return FeatureDetailOut(
        **_base_fields(feature),
        feature_code=feature.feature_code,
        exec_summary=feature.exec_summary,
        tech_summary=feature.tech_summary,
        admin_summary=feature.admin_summary,
        qa_summary=feature.qa_summary,
        migration_notes=feature.migration_notes,
        potential_risks=feature.potential_risks,
        business_impact=feature.business_impact,
        source_excerpt=feature.source_excerpt,
        enrichment_source=feature.enrichment_source,
        doc_links=feature.doc_links,
        entities=[
            {"entity_type": e.entity_type, "entity_value": e.entity_value}
            for e in feature.entities
        ],
        actions=[RecommendedActionOut.model_validate(a) for a in feature.actions],
    )

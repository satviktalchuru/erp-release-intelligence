"""Analytics endpoints: module-risk matrix, release comparison, trends,
and entity frequency. Aggregation style follows routers/dashboard.py."""
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import func
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import Feature, FeatureEntity, Module, QATask, Release, Vendor

router = APIRouter(prefix="/api/analytics", tags=["analytics"])

RISK_LEVELS = ["Low", "Medium", "High", "Critical"]


@router.get("/module-risk-matrix")
def module_risk_matrix(db: Session = Depends(get_db)) -> dict:
    """Feature counts per (module, risk) cell for the heatmap."""
    rows = (
        db.query(Module.name, Feature.risk, func.count(Feature.id))
        .join(Feature, Feature.module_id == Module.id)
        .group_by(Module.name, Feature.risk)
        .all()
    )
    unmapped = (
        db.query(Feature.risk, func.count(Feature.id))
        .filter(Feature.module_id.is_(None))
        .group_by(Feature.risk)
        .all()
    )

    matrix: dict[str, dict[str, int]] = {}
    for module_name, risk, count in rows:
        matrix.setdefault(module_name, {})[risk] = count
    if unmapped:
        matrix["(unmapped)"] = {risk: count for risk, count in unmapped}

    modules = sorted(
        matrix.keys(),
        key=lambda m: -sum(matrix[m].get(r, 0) for r in RISK_LEVELS),
    )
    return {
        "risk_levels": RISK_LEVELS,
        "modules": modules,
        "cells": [
            {
                "module": module,
                "counts": [matrix[module].get(risk, 0) for risk in RISK_LEVELS],
            }
            for module in modules
        ],
    }


def _release_breakdown(db: Session, release: Release) -> dict:
    features = db.query(Feature).filter(Feature.release_id == release.id).all()
    categories: dict[str, int] = {}
    risks = {level: 0 for level in RISK_LEVELS}
    for feature in features:
        categories[feature.category] = categories.get(feature.category, 0) + 1
        if feature.risk in risks:
            risks[feature.risk] += 1
    qa_count = db.query(QATask).filter(QATask.release_id == release.id).count()
    return {
        "release_id": release.id,
        "vendor": release.vendor.name,
        "version": release.version,
        "release_date": release.release_date.isoformat() if release.release_date else None,
        "feature_count": len(features),
        "categories": categories,
        "risks": risks,
        "mandatory_count": sum(1 for f in features if f.is_mandatory),
        "deprecated_count": sum(1 for f in features if f.is_deprecated),
        "qa_task_count": qa_count,
    }


@router.get("/release-comparison")
def release_comparison(
    release_ids: str = Query(..., description="comma-separated release ids"),
    db: Session = Depends(get_db),
) -> dict:
    try:
        ids = [int(part) for part in release_ids.split(",") if part.strip()]
    except ValueError:
        raise HTTPException(status_code=400, detail="release_ids must be integers")
    if not 2 <= len(ids) <= 4:
        raise HTTPException(status_code=400, detail="Provide 2 to 4 release ids")

    releases = db.query(Release).filter(Release.id.in_(ids)).all()
    if len(releases) != len(ids):
        raise HTTPException(status_code=404, detail="One or more releases not found")
    by_id = {r.id: r for r in releases}
    breakdowns = [_release_breakdown(db, by_id[i]) for i in ids]

    deltas = []
    for prev, curr in zip(breakdowns, breakdowns[1:]):
        deltas.append(
            {
                "from": prev["version"],
                "to": curr["version"],
                "feature_count": curr["feature_count"] - prev["feature_count"],
                "mandatory_count": curr["mandatory_count"] - prev["mandatory_count"],
                "deprecated_count": curr["deprecated_count"] - prev["deprecated_count"],
                "high_risk": (curr["risks"]["High"] + curr["risks"]["Critical"])
                - (prev["risks"]["High"] + prev["risks"]["Critical"]),
                "qa_task_count": curr["qa_task_count"] - prev["qa_task_count"],
            }
        )
    return {"releases": breakdowns, "deltas": deltas}


@router.get("/trends")
def trends(db: Session = Depends(get_db)) -> dict:
    """Feature/risk/mandatory counts bucketed by release month, per vendor."""
    joined = (
        db.query(
            Vendor.name,
            Release.release_date,
            Feature.risk,
            Feature.is_mandatory,
        )
        .join(Release, Release.vendor_id == Vendor.id)
        .join(Feature, Feature.release_id == Release.id)
        .filter(Release.release_date.isnot(None))
        .all()
    )
    series: dict[str, dict[str, dict[str, int]]] = {}
    for vendor, release_date, risk, is_mandatory in joined:
        bucket = release_date.strftime("%Y-%m")
        point = series.setdefault(vendor, {}).setdefault(
            bucket, {"features": 0, "high_risk": 0, "mandatory": 0}
        )
        point["features"] += 1
        if risk in ("High", "Critical"):
            point["high_risk"] += 1
        if is_mandatory:
            point["mandatory"] += 1

    buckets = sorted({b for vendor in series.values() for b in vendor})
    return {
        "buckets": buckets,
        "series": [
            {
                "vendor": vendor,
                "points": [
                    points.get(b, {"features": 0, "high_risk": 0, "mandatory": 0})
                    for b in buckets
                ],
            }
            for vendor, points in sorted(series.items())
        ],
    }


@router.get("/entity-frequency")
def entity_frequency(
    entity_type: str | None = None,
    limit: int = Query(15, le=50),
    db: Session = Depends(get_db),
) -> dict:
    query = db.query(
        FeatureEntity.entity_type,
        FeatureEntity.entity_value,
        func.count(FeatureEntity.id).label("count"),
    )
    if entity_type:
        query = query.filter(FeatureEntity.entity_type == entity_type)
    rows = (
        query.group_by(FeatureEntity.entity_type, FeatureEntity.entity_value)
        .order_by(func.count(FeatureEntity.id).desc())
        .limit(limit)
        .all()
    )
    types = [t[0] for t in db.query(FeatureEntity.entity_type).distinct().all()]
    return {
        "available_types": sorted(types),
        "entities": [
            {"entity_type": et, "entity_value": value, "count": count}
            for et, value, count in rows
        ],
    }

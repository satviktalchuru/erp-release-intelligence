"""Data quality checks that run after every load and persist results."""
from datetime import datetime, timezone

from sqlalchemy import func
from sqlalchemy.orm import Session

from app.models import (
    DataQualityResult,
    DataQualityRun,
    DocumentChunk,
    Feature,
    PipelineRun,
    ProcessingLog,
    QATask,
    Release,
    Upload,
)


def run_quality_checks(db: Session, run_id: int | None = None) -> DataQualityRun:
    dq_run = DataQualityRun(run_id=run_id, status="running")
    db.add(dq_run)
    db.flush()

    checks = [
        _check_release_has_vendor,
        _check_release_has_version,
        _check_feature_module_mapping,
        _check_qa_feature_mapping,
        _check_duplicate_checksums,
        _check_duplicate_features,
        _check_summary_lineage,
        _check_complete_stage_logs,
    ]

    any_failed = False
    for check in checks:
        name, severity, rows_checked, rows_failed, details = check(db)
        status = "passed" if rows_failed == 0 else "failed"
        if rows_failed and severity == "error":
            any_failed = True
        db.add(
            DataQualityResult(
                dq_run_id=dq_run.id,
                check_name=name,
                status=status,
                rows_checked=rows_checked,
                rows_failed=rows_failed,
                severity=severity,
                details=details,
            )
        )

    dq_run.status = "failed" if any_failed else "passed"
    dq_run.finished_at = datetime.now(timezone.utc)
    db.flush()
    return dq_run


def _check_release_has_vendor(db: Session):
    total = db.query(Release).count()
    failed = db.query(Release).filter(Release.vendor_id.is_(None)).count()
    return ("every_release_has_vendor", "error", total, failed, None)


def _check_release_has_version(db: Session):
    total = db.query(Release).count()
    failed = db.query(Release).filter((Release.version.is_(None)) | (Release.version == "")).count()
    return ("every_release_has_version", "error", total, failed, None)


def _check_feature_module_mapping(db: Session):
    total = db.query(Feature).count()
    failed = db.query(Feature).filter(Feature.module_id.is_(None)).count()
    return (
        "every_feature_maps_to_module",
        "warning",
        total,
        failed,
        "Features without a detected ERP module" if failed else None,
    )


def _check_qa_feature_mapping(db: Session):
    total = db.query(QATask).count()
    failed = (
        db.query(QATask)
        .outerjoin(Feature, QATask.feature_id == Feature.id)
        .filter(Feature.id.is_(None))
        .count()
    )
    return ("every_qa_task_maps_to_feature", "error", total, failed, None)


def _check_duplicate_checksums(db: Session):
    total = db.query(Upload).count()
    dupes = (
        db.query(Upload.checksum)
        .group_by(Upload.checksum)
        .having(func.count(Upload.id) > 1)
        .count()
    )
    return ("duplicate_release_files_detected_by_checksum", "error", total, dupes, None)


def _check_duplicate_features(db: Session):
    total = db.query(Feature).count()
    dupes = (
        db.query(Feature.release_id, Feature.title)
        .group_by(Feature.release_id, Feature.title)
        .having(func.count(Feature.id) > 1)
        .count()
    )
    return (
        "duplicate_features_flagged",
        "warning",
        total,
        dupes,
        "Same title appears more than once within a release" if dupes else None,
    )


def _check_summary_lineage(db: Session):
    total = db.query(Feature).filter(Feature.exec_summary.isnot(None)).count()
    failed = (
        db.query(Feature)
        .filter(Feature.exec_summary.isnot(None))
        .outerjoin(DocumentChunk, Feature.chunk_id == DocumentChunk.id)
        .filter(DocumentChunk.id.is_(None))
        .count()
    )
    return ("every_summary_links_to_source_chunk", "error", total, failed, None)


def _check_complete_stage_logs(db: Session):
    total = db.query(PipelineRun).filter(PipelineRun.status == "completed").count()
    failed = 0
    for run in db.query(PipelineRun).filter(PipelineRun.status == "completed"):
        stages = db.query(ProcessingLog).filter(ProcessingLog.run_id == run.id).count()
        if stages < 11:
            failed += 1
    return (
        "every_pipeline_run_has_complete_stage_logs",
        "warning",
        total,
        failed,
        "Completed runs missing one or more of the 11 stage logs" if failed else None,
    )

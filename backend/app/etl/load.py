"""Gold load: idempotent upserts keyed on checksum, release identity, and
source chunk identity. Reprocessing an upload updates its derived records
instead of duplicating them."""
from datetime import date

from sqlalchemy.orm import Session

from app.models import (
    DocumentChunk,
    DocumentPage,
    Feature,
    FeatureEntity,
    Module,
    QATask,
    RecommendedAction,
    Release,
    Upload,
    Vendor,
)


def upsert_vendor(db: Session, name: str) -> Vendor:
    vendor = db.query(Vendor).filter(Vendor.name == name).first()
    if not vendor:
        vendor = Vendor(name=name)
        db.add(vendor)
        db.flush()
    return vendor


def upsert_release(
    db: Session, vendor: Vendor, version: str, release_date: date | None, upload_id: int
) -> Release:
    release = (
        db.query(Release)
        .filter(Release.vendor_id == vendor.id, Release.version == version)
        .first()
    )
    if not release:
        release = Release(vendor_id=vendor.id, version=version, upload_id=upload_id)
        db.add(release)
    release.release_date = release_date or release.release_date
    release.upload_id = upload_id
    db.flush()
    return release


def upsert_module(db: Session, name: str) -> Module:
    module = db.query(Module).filter(Module.name == name).first()
    if not module:
        module = Module(name=name)
        db.add(module)
        db.flush()
    return module


def replace_pages(db: Session, upload: Upload, pages: list[dict]) -> int:
    db.query(DocumentPage).filter(DocumentPage.upload_id == upload.id).delete()
    for page in pages:
        db.add(
            DocumentPage(
                upload_id=upload.id,
                page_number=page["page_number"],
                raw_text=page["raw_text"],
                table_text=page.get("table_text"),
                hyperlinks=page.get("hyperlinks") or [],
                warnings=page.get("warnings") or [],
            )
        )
    db.flush()
    return len(pages)


def upsert_chunks(db: Session, upload: Upload, chunks: list[dict]) -> dict[str, DocumentChunk]:
    """Upsert chunks by (upload_id, chunk_key); prune chunks that vanished."""
    existing = {
        c.chunk_key: c
        for c in db.query(DocumentChunk).filter(DocumentChunk.upload_id == upload.id)
    }
    kept: dict[str, DocumentChunk] = {}
    for chunk in chunks:
        row = existing.pop(chunk["chunk_key"], None)
        if row is None:
            row = DocumentChunk(upload_id=upload.id, chunk_key=chunk["chunk_key"])
            db.add(row)
        row.chunk_index = chunk["chunk_index"]
        row.page_number = chunk["page_number"]
        row.section_path = chunk["section_path"]
        row.heading = chunk.get("heading")
        row.raw_text = chunk["raw_text"]
        row.cleaned_text = chunk["cleaned_text"]
        kept[chunk["chunk_key"]] = row

    if existing:
        _prune_chunks(db, [stale.id for stale in existing.values()])
    db.flush()
    return kept


def _prune_chunks(db: Session, chunk_ids: list[int]) -> None:
    """Delete stale chunks and every row that references them, in FK order."""
    from app.models import Embedding

    feature_ids = [
        f.id for f in db.query(Feature.id).filter(Feature.chunk_id.in_(chunk_ids))
    ]
    if feature_ids:
        db.query(FeatureEntity).filter(FeatureEntity.feature_id.in_(feature_ids)).delete(
            synchronize_session=False
        )
        db.query(QATask).filter(QATask.feature_id.in_(feature_ids)).delete(
            synchronize_session=False
        )
        db.query(RecommendedAction).filter(
            RecommendedAction.feature_id.in_(feature_ids)
        ).delete(synchronize_session=False)
        db.query(Embedding).filter(
            Embedding.entity_type == "feature", Embedding.entity_id.in_(feature_ids)
        ).delete(synchronize_session=False)
    # qa_tasks/actions from surviving features may still point at stale chunks
    db.query(QATask).filter(QATask.chunk_id.in_(chunk_ids)).update(
        {QATask.chunk_id: None}, synchronize_session=False
    )
    db.query(RecommendedAction).filter(RecommendedAction.chunk_id.in_(chunk_ids)).update(
        {RecommendedAction.chunk_id: None}, synchronize_session=False
    )
    db.query(Embedding).filter(Embedding.chunk_id.in_(chunk_ids)).delete(
        synchronize_session=False
    )
    if feature_ids:
        db.query(Feature).filter(Feature.id.in_(feature_ids)).delete(
            synchronize_session=False
        )
    db.query(DocumentChunk).filter(DocumentChunk.id.in_(chunk_ids)).delete(
        synchronize_session=False
    )


def upsert_feature(db: Session, chunk: DocumentChunk, data: dict) -> Feature:
    feature = db.query(Feature).filter(Feature.chunk_id == chunk.id).first()
    if not feature:
        feature = Feature(chunk_id=chunk.id, upload_id=chunk.upload_id, release_id=data["release_id"])
        db.add(feature)
    for key, value in data.items():
        setattr(feature, key, value)
    db.flush()
    return feature


def replace_feature_children(
    db: Session,
    feature: Feature,
    entities: list[tuple[str, str]],
    qa_items: list,
    actions: list[dict],
) -> None:
    db.query(FeatureEntity).filter(FeatureEntity.feature_id == feature.id).delete()
    db.query(QATask).filter(QATask.feature_id == feature.id).delete()
    db.query(RecommendedAction).filter(RecommendedAction.feature_id == feature.id).delete()

    for entity_type, value in entities:
        db.add(FeatureEntity(feature_id=feature.id, entity_type=entity_type, entity_value=value[:300]))

    for item in qa_items:
        db.add(
            QATask(
                feature_id=feature.id,
                release_id=feature.release_id,
                upload_id=feature.upload_id,
                chunk_id=feature.chunk_id,
                source_page=feature.source_page,
                task_type=item.task_type,
                title=item.title[:400],
                description=item.description,
                priority=item.priority,
                risk_level=feature.risk,
                owner_role=item.owner_role,
                generated_reason=item.generated_reason,
            )
        )

    for action in actions:
        db.add(
            RecommendedAction(
                feature_id=feature.id,
                upload_id=feature.upload_id,
                chunk_id=feature.chunk_id,
                source_page=feature.source_page,
                action=action["action"],
                priority=action.get("priority", "Medium"),
                is_mandatory=action.get("is_mandatory", False),
            )
        )
    db.flush()

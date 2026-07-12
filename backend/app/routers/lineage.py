"""Lineage inspection: trace any derived record back to the source PDF."""
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import (
    DocumentChunk,
    Feature,
    QATask,
    RecommendedAction,
    Release,
    Upload,
    Vendor,
)

router = APIRouter(prefix="/api/lineage", tags=["lineage"])


def _chunk_lineage(db: Session, chunk: DocumentChunk, enrichment: dict | None = None) -> dict:
    upload = db.get(Upload, chunk.upload_id)
    vendor = db.get(Vendor, upload.vendor_id) if upload and upload.vendor_id else None
    release = db.get(Release, upload.release_id) if upload and upload.release_id else None
    return {
        "vendor": vendor.name if vendor else None,
        "release": release.version if release else None,
        "source_file": upload.file_name if upload else None,
        "checksum": upload.checksum if upload else None,
        "page_number": chunk.page_number,
        "document_section": chunk.section_path,
        "chunk_id": chunk.id,
        "raw_text": chunk.raw_text,
        "cleaned_text": chunk.cleaned_text,
        "enrichment_output": enrichment,
    }


@router.get("/{entity_type}/{entity_id}")
def get_lineage(entity_type: str, entity_id: int, db: Session = Depends(get_db)) -> dict:
    if entity_type == "feature":
        feature = db.get(Feature, entity_id)
        if not feature:
            raise HTTPException(status_code=404, detail="Feature not found")
        chunk = db.get(DocumentChunk, feature.chunk_id)
        enrichment = {
            "executive_summary": feature.exec_summary,
            "technical_summary": feature.tech_summary,
            "admin_summary": feature.admin_summary,
            "qa_summary": feature.qa_summary,
            "migration_notes": feature.migration_notes,
            "potential_risks": feature.potential_risks,
            "business_impact": feature.business_impact,
            "enrichment_source": feature.enrichment_source,
        }
        return {"entity_type": "feature", "entity_id": entity_id, "title": feature.title,
                **_chunk_lineage(db, chunk, enrichment)}

    if entity_type == "qa_task":
        task = db.get(QATask, entity_id)
        if not task or not task.chunk_id:
            raise HTTPException(status_code=404, detail="QA task or its lineage not found")
        chunk = db.get(DocumentChunk, task.chunk_id)
        return {"entity_type": "qa_task", "entity_id": entity_id, "title": task.title,
                **_chunk_lineage(db, chunk, {"generated_reason": task.generated_reason})}

    if entity_type == "recommended_action":
        action = db.get(RecommendedAction, entity_id)
        if not action or not action.chunk_id:
            raise HTTPException(status_code=404, detail="Action or its lineage not found")
        chunk = db.get(DocumentChunk, action.chunk_id)
        return {"entity_type": "recommended_action", "entity_id": entity_id,
                "title": action.action[:120], **_chunk_lineage(db, chunk, None)}

    if entity_type == "chunk":
        chunk = db.get(DocumentChunk, entity_id)
        if not chunk:
            raise HTTPException(status_code=404, detail="Chunk not found")
        return {"entity_type": "chunk", "entity_id": entity_id,
                "title": chunk.heading or chunk.section_path,
                **_chunk_lineage(db, chunk, None)}

    raise HTTPException(status_code=400, detail=f"Unsupported entity type: {entity_type}")

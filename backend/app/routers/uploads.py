"""Upload and processing endpoints."""
import threading
from pathlib import Path

from fastapi import APIRouter, Depends, HTTPException, UploadFile
from sqlalchemy.orm import Session

from app.config import settings
from app.database import get_db
from app.etl.landing import store_upload
from app.etl.orchestrator import run_pipeline
from app.models import Release, Upload, Vendor
from app.schemas import UploadOut

router = APIRouter(prefix="/api/uploads", tags=["uploads"])


def _to_out(db: Session, upload: Upload) -> UploadOut:
    vendor = db.get(Vendor, upload.vendor_id) if upload.vendor_id else None
    release = db.get(Release, upload.release_id) if upload.release_id else None
    return UploadOut(
        id=upload.id,
        file_name=upload.file_name,
        file_size=upload.file_size,
        checksum=upload.checksum,
        page_count=upload.page_count,
        status=upload.status,
        vendor_name=vendor.name if vendor else None,
        release_version=release.version if release else None,
        uploaded_at=upload.uploaded_at,
        last_processed_at=upload.last_processed_at,
    )


@router.post("", response_model=UploadOut)
async def create_upload(file: UploadFile, db: Session = Depends(get_db)) -> UploadOut:
    if not (file.filename or "").lower().endswith(".pdf"):
        raise HTTPException(status_code=400, detail="Only PDF files are accepted")
    content = await file.read()
    if not content.startswith(b"%PDF"):
        raise HTTPException(status_code=400, detail="File is not a valid PDF")
    if len(content) > settings.max_upload_bytes:
        raise HTTPException(status_code=413, detail="File exceeds the upload size limit")

    upload, is_duplicate = store_upload(db, file.filename, content)
    if is_duplicate:
        result = _to_out(db, upload)
        return result.model_copy(update={"status": "skipped duplicate"})
    return _to_out(db, upload)


@router.get("", response_model=list[UploadOut])
def list_uploads(db: Session = Depends(get_db)) -> list[UploadOut]:
    uploads = db.query(Upload).order_by(Upload.uploaded_at.desc()).all()
    return [_to_out(db, u) for u in uploads]


@router.get("/{upload_id}", response_model=UploadOut)
def get_upload(upload_id: int, db: Session = Depends(get_db)) -> UploadOut:
    upload = db.get(Upload, upload_id)
    if not upload:
        raise HTTPException(status_code=404, detail="Upload not found")
    return _to_out(db, upload)


@router.post("/process-all")
def process_all(db: Session = Depends(get_db)) -> dict:
    """Queue every pending (uploaded/failed/cancelled) upload for processing."""
    pending = (
        db.query(Upload)
        .filter(Upload.status.in_(["uploaded", "failed", "cancelled"]))
        .all()
    )
    for upload in pending:
        upload.status = "queued"
    db.commit()
    for upload in pending:
        threading.Thread(target=run_pipeline, args=(upload.id,), daemon=True).start()
    return {"queued": [u.id for u in pending]}


@router.post("/{upload_id}/process", response_model=UploadOut)
def process_upload(upload_id: int, db: Session = Depends(get_db)) -> UploadOut:
    upload = db.get(Upload, upload_id)
    if not upload:
        raise HTTPException(status_code=404, detail="Upload not found")
    if upload.status == "processing":
        raise HTTPException(status_code=409, detail="Upload is already processing")

    upload.status = "queued"
    db.commit()
    thread = threading.Thread(target=run_pipeline, args=(upload_id,), daemon=True)
    thread.start()
    return _to_out(db, upload)


@router.delete("/{upload_id}")
def delete_upload(upload_id: int, db: Session = Depends(get_db)) -> dict:
    upload = db.get(Upload, upload_id)
    if not upload:
        raise HTTPException(status_code=404, detail="Upload not found")
    if upload.status == "processing":
        raise HTTPException(status_code=409, detail="Cannot delete while processing")

    path = Path(upload.storage_path)
    if path.exists():
        path.unlink()
    db.delete(upload)
    db.commit()
    return {"deleted": upload_id}

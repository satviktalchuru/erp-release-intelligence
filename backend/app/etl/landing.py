"""Landing zone: file persistence, checksum, and duplicate detection."""
import hashlib
import re
from pathlib import Path

from sqlalchemy.orm import Session

from app.config import settings
from app.models import Upload


def compute_checksum(content: bytes) -> str:
    return hashlib.sha256(content).hexdigest()


def safe_filename(name: str) -> str:
    base = Path(name).name
    return re.sub(r"[^A-Za-z0-9._-]", "_", base) or "upload.pdf"


def store_upload(db: Session, file_name: str, content: bytes) -> tuple[Upload, bool]:
    """Persist a PDF into data/landing/ and create an upload record.

    Returns (upload, is_duplicate). Duplicates are detected by SHA-256
    checksum and returned with status 'skipped duplicate' without
    writing a second copy.
    """
    checksum = compute_checksum(content)
    existing = db.query(Upload).filter(Upload.checksum == checksum).first()
    if existing:
        return existing, True

    clean_name = safe_filename(file_name)
    dest = settings.landing_dir / f"{checksum[:12]}_{clean_name}"
    dest.write_bytes(content)

    upload = Upload(
        file_name=clean_name,
        file_size=len(content),
        checksum=checksum,
        storage_path=str(dest),
        status="uploaded",
    )
    db.add(upload)
    db.commit()
    db.refresh(upload)
    return upload, False

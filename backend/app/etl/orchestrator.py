"""Pipeline orchestration: runs every stage in order with stage-level
logging (durations, row counts, warnings, errors) and retry-safe failures."""
import threading
import traceback
from datetime import datetime, timezone

from sqlalchemy.orm import Session

from app.config import refresh_runtime_settings
from app.database import SessionLocal
from app.etl import chunking, classification, cleaning, embeddings, enrichment, load, metadata
from app.etl.pdf_extract import extract_pages
from app.etl.quality import run_quality_checks
from app.models import Embedding, PipelineRun, ProcessingLog, Upload

STAGES = [
    "PDF Uploaded",
    "Metadata Extracted",
    "Text Parsed",
    "Text Cleaned",
    "Sections Identified",
    "Entities Extracted",
    "Features Classified",
    "AI Enrichment Generated",
    "QA Tasks Generated",
    "Database Loaded",
    "Data Quality Validated",
]


# Runs are serialized: local Postgres + local disk, one pipeline at a time.
_run_lock = threading.Semaphore(1)


class PipelineCancelled(Exception):
    pass


class _StageLogger:
    def __init__(self, db: Session, run: PipelineRun):
        self.db = db
        self.run = run
        self.order = 0

    def _check_cancel(self) -> None:
        self.db.refresh(self.run)
        if self.run.cancel_requested:
            raise PipelineCancelled("cancel requested by operator")

    def start(self, stage: str) -> ProcessingLog:
        self._check_cancel()
        self.order += 1
        log = ProcessingLog(
            run_id=self.run.id,
            stage=stage,
            stage_order=self.order,
            status="running",
            started_at=datetime.now(timezone.utc),
        )
        self.db.add(log)
        self.db.commit()
        return log

    def finish(
        self,
        log: ProcessingLog,
        input_rows: int | None = None,
        output_rows: int | None = None,
        chunk_count: int | None = None,
        warning_count: int = 0,
    ) -> None:
        log.finished_at = datetime.now(timezone.utc)
        log.duration_ms = (log.finished_at - log.started_at).total_seconds() * 1000
        log.status = "completed"
        log.input_rows = input_rows
        log.output_rows = output_rows
        log.chunk_count = chunk_count
        log.warning_count = warning_count
        self.db.commit()

    def fail(self, log: ProcessingLog, error: str) -> None:
        # the session may hold a broken transaction from the stage exception
        self.db.rollback()
        log.finished_at = datetime.now(timezone.utc)
        log.duration_ms = (log.finished_at - log.started_at).total_seconds() * 1000
        log.status = "failed"
        log.error = error[:4000]
        self.db.commit()


def run_pipeline(upload_id: int) -> None:
    """Execute the full pipeline for one upload. Safe to re-run: loading is
    idempotent and a failed run leaves its logs behind for inspection."""
    db = SessionLocal()
    acquired = False
    try:
        upload = db.get(Upload, upload_id)
        if not upload:
            return
        _run_lock.acquire()
        acquired = True
        refresh_runtime_settings(db)

        retry_count = (
            db.query(PipelineRun).filter(PipelineRun.upload_id == upload_id).count()
        )
        run = PipelineRun(upload_id=upload_id, status="running", retry_count=retry_count)
        db.add(run)
        upload.status = "processing"
        db.commit()

        stages = _StageLogger(db, run)
        current = stages.start("PDF Uploaded")
        stages.finish(current, input_rows=1, output_rows=1)

        try:
            _execute(db, stages, run, upload)
            run.status = "completed"
            upload.status = "completed"
            upload.last_processed_at = datetime.now(timezone.utc)
        except PipelineCancelled:
            db.rollback()
            run.status = "cancelled"
            run.error = "cancelled by operator"
            upload.status = "cancelled"
        except Exception as exc:
            db.rollback()
            run.status = "failed"
            run.error = f"{exc}\n{traceback.format_exc()[:3000]}"
            upload.status = "failed"
        run.finished_at = datetime.now(timezone.utc)
        db.commit()
    finally:
        if acquired:
            _run_lock.release()
        db.close()


def _execute(db: Session, stages: _StageLogger, run: PipelineRun, upload: Upload) -> None:
    # Text Parsed runs before Metadata Extracted so metadata detection sees text
    log = stages.start("Text Parsed")
    try:
        pages = extract_pages(upload.storage_path, upload.id)
        upload.page_count = len(pages)
        page_rows = load.replace_pages(db, upload, pages)
        warning_count = sum(len(p.get("warnings") or []) for p in pages)
        db.commit()
        stages.finish(log, input_rows=1, output_rows=page_rows, warning_count=warning_count)
    except Exception as exc:
        stages.fail(log, str(exc))
        raise

    full_text = "\n".join(p["raw_text"] for p in pages)

    log = stages.start("Metadata Extracted")
    try:
        vendor_name = metadata.detect_vendor(upload.file_name, full_text)
        version = metadata.detect_version(upload.file_name, full_text)
        release_date = metadata.detect_release_date(full_text)
        vendor = load.upsert_vendor(db, vendor_name)
        release = load.upsert_release(db, vendor, version, release_date, upload.id)
        upload.vendor_id = vendor.id
        upload.release_id = release.id
        db.commit()
        stages.finish(log, input_rows=len(pages), output_rows=1)
    except Exception as exc:
        stages.fail(log, str(exc))
        raise

    log = stages.start("Text Cleaned")
    try:
        cleaned_pages = cleaning.clean_pages(pages)
        stages.finish(log, input_rows=len(pages), output_rows=len(cleaned_pages))
    except Exception as exc:
        stages.fail(log, str(exc))
        raise

    log = stages.start("Sections Identified")
    try:
        chunks = chunking.build_chunks(cleaned_pages)
        chunk_rows = load.upsert_chunks(db, upload, chunks)
        db.commit()
        stages.finish(log, input_rows=len(cleaned_pages), output_rows=len(chunks), chunk_count=len(chunks))
    except Exception as exc:
        stages.fail(log, str(exc))
        raise

    log = stages.start("Entities Extracted")
    entity_map: dict[str, list[tuple[str, str]]] = {}
    try:
        for chunk in chunks:
            entity_map[chunk["chunk_key"]] = metadata.extract_entities(chunk["cleaned_text"])
        total_entities = sum(len(v) for v in entity_map.values())
        stages.finish(log, input_rows=len(chunks), output_rows=total_entities, chunk_count=len(chunks))
    except Exception as exc:
        stages.fail(log, str(exc))
        raise

    log = stages.start("Features Classified")
    feature_specs: list[dict] = []
    try:
        for chunk in chunks:
            text = chunk["cleaned_text"]
            heading = chunk.get("heading") or ""
            if len(text) < 120:
                continue
            category = classification.classify_category(text)
            impact, risk, signals = classification.assign_impact_and_risk(text)
            flags = metadata.detect_flags(text)
            module_name = metadata.detect_module(text, heading)
            title = heading or text.splitlines()[0][:200]
            feature_specs.append(
                {
                    "chunk_key": chunk["chunk_key"],
                    "title": title[:300],
                    "category": category,
                    "impact": impact,
                    "risk": risk,
                    "signals": signals,
                    "flags": flags,
                    "module_name": module_name,
                    "feature_code": metadata.detect_feature_id(text),
                    "doc_links": metadata.detect_links(text),
                    "source_page": chunk["page_number"],
                    "cleaned_text": text,
                }
            )
        stages.finish(log, input_rows=len(chunks), output_rows=len(feature_specs))
    except Exception as exc:
        stages.fail(log, str(exc))
        raise

    log = stages.start("AI Enrichment Generated")
    try:
        for spec in feature_specs:
            chunk_row = chunk_rows[spec["chunk_key"]]
            result, source = enrichment.enrich_feature(
                chunk_row.id, spec["title"], spec["cleaned_text"],
                spec["category"], spec["impact"], spec["signals"],
            )
            spec["enrichment"] = result
            spec["enrichment_source"] = source
        stages.finish(log, input_rows=len(feature_specs), output_rows=len(feature_specs))
    except Exception as exc:
        stages.fail(log, str(exc))
        raise

    log = stages.start("QA Tasks Generated")
    try:
        qa_total = 0
        for spec in feature_specs:
            chunk_row = chunk_rows[spec["chunk_key"]]
            spec["qa_items"] = enrichment.generate_qa_tasks(
                chunk_row.id, spec["title"], spec["module_name"],
                spec["category"], spec["impact"], spec["risk"], spec["signals"],
            )
            qa_total += len(spec["qa_items"])
        stages.finish(log, input_rows=len(feature_specs), output_rows=qa_total)
    except Exception as exc:
        stages.fail(log, str(exc))
        raise

    log = stages.start("Database Loaded")
    try:
        release_id = upload.release_id
        loaded = 0
        for spec in feature_specs:
            chunk_row = chunk_rows[spec["chunk_key"]]
            module = load.upsert_module(db, spec["module_name"]) if spec["module_name"] else None
            result = spec["enrichment"]
            feature = load.upsert_feature(
                db,
                chunk_row,
                {
                    "release_id": release_id,
                    "module_id": module.id if module else None,
                    "source_page": spec["source_page"],
                    "title": spec["title"],
                    "feature_code": spec["feature_code"],
                    "category": spec["category"],
                    "impact": spec["impact"],
                    "risk": spec["risk"],
                    "is_mandatory": spec["flags"]["is_mandatory"],
                    "is_optional": spec["flags"]["is_optional"],
                    "is_deprecated": spec["flags"]["is_deprecated"],
                    "is_preview": spec["flags"]["is_preview"],
                    "is_ga": spec["flags"]["is_ga"],
                    "doc_links": spec["doc_links"],
                    "exec_summary": result.executive_summary,
                    "tech_summary": result.technical_summary,
                    "admin_summary": result.admin_summary,
                    "qa_summary": result.qa_summary,
                    "migration_notes": result.migration_notes,
                    "potential_risks": result.potential_risks,
                    "business_impact": result.business_impact,
                    "source_excerpt": spec["cleaned_text"][:1500],
                    "enrichment_source": spec["enrichment_source"],
                },
            )
            actions = [
                {
                    "action": action,
                    "priority": spec["impact"],
                    "is_mandatory": spec["flags"]["is_mandatory"],
                }
                for action in result.recommended_actions
            ]
            load.replace_feature_children(
                db, feature, entity_map[spec["chunk_key"]], spec["qa_items"], actions
            )
            spec["feature_id"] = feature.id
            loaded += 1
        db.commit()
        stages.finish(log, input_rows=len(feature_specs), output_rows=loaded)
    except Exception as exc:
        stages.fail(log, str(exc))
        raise

    # Embeddings refresh happens with the load so search lineage stays in sync
    _refresh_embeddings(db, upload, chunk_rows, feature_specs)
    db.commit()

    log = stages.start("Data Quality Validated")
    try:
        dq_run = run_quality_checks(db, run.id)
        db.commit()
        failed = sum(1 for r in dq_run.results if r.status == "failed")
        stages.finish(log, input_rows=len(dq_run.results), output_rows=len(dq_run.results), warning_count=failed)
    except Exception as exc:
        stages.fail(log, str(exc))
        raise


def _refresh_embeddings(db: Session, upload: Upload, chunk_rows: dict, feature_specs: list[dict]) -> None:
    """Generate embeddings for cleaned chunks and feature summaries."""
    for chunk in chunk_rows.values():
        vector, source = embeddings.embed_text(chunk.cleaned_text)
        _upsert_embedding(db, "chunk", chunk.id, upload.id, chunk.id, chunk.cleaned_text[:500], vector, source)

    for spec in feature_specs:
        if "feature_id" not in spec:
            continue
        summary_text = f"{spec['title']}. {spec['enrichment'].executive_summary} {spec['enrichment'].qa_summary}"
        vector, source = embeddings.embed_text(summary_text)
        chunk_row = chunk_rows[spec["chunk_key"]]
        _upsert_embedding(db, "feature", spec["feature_id"], upload.id, chunk_row.id, summary_text[:500], vector, source)


def _upsert_embedding(db, entity_type, entity_id, upload_id, chunk_id, preview, vector, source):
    row = (
        db.query(Embedding)
        .filter(Embedding.entity_type == entity_type, Embedding.entity_id == entity_id)
        .first()
    )
    if row is None:
        row = Embedding(entity_type=entity_type, entity_id=entity_id)
        db.add(row)
    row.upload_id = upload_id
    row.chunk_id = chunk_id
    row.text_preview = preview
    row.vector = vector
    row.embedding_source = source

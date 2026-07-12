"""Normalized ORM models for the release intelligence schema.

Every derived table carries lineage columns (upload_id, chunk_id, page_number,
feature_id) so generated records trace back to source PDF text.
"""
from datetime import datetime, date

from pgvector.sqlalchemy import Vector
from sqlalchemy import (
    Boolean,
    Date,
    DateTime,
    Float,
    ForeignKey,
    Integer,
    String,
    Text,
    UniqueConstraint,
    func,
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.config import settings
from app.database import Base


class Vendor(Base):
    __tablename__ = "vendors"

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(120), unique=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

    releases: Mapped[list["Release"]] = relationship(back_populates="vendor")


class Release(Base):
    __tablename__ = "releases"
    __table_args__ = (UniqueConstraint("vendor_id", "version", name="uq_release_vendor_version"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    vendor_id: Mapped[int] = mapped_column(ForeignKey("vendors.id"))
    version: Mapped[str] = mapped_column(String(120))
    name: Mapped[str | None] = mapped_column(String(255))
    release_date: Mapped[date | None] = mapped_column(Date)
    # use_alter breaks the releases<->uploads FK cycle at create time
    upload_id: Mapped[int | None] = mapped_column(
        ForeignKey("uploads.id", use_alter=True, name="fk_release_upload")
    )
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

    vendor: Mapped["Vendor"] = relationship(back_populates="releases")
    features: Mapped[list["Feature"]] = relationship(back_populates="release")


class Module(Base):
    __tablename__ = "modules"
    __table_args__ = (UniqueConstraint("name", name="uq_module_name"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(160))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class Upload(Base):
    __tablename__ = "uploads"
    __table_args__ = (UniqueConstraint("checksum", name="uq_upload_checksum"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    file_name: Mapped[str] = mapped_column(String(255))
    file_size: Mapped[int] = mapped_column(Integer)
    checksum: Mapped[str] = mapped_column(String(64))
    storage_path: Mapped[str] = mapped_column(String(500))
    page_count: Mapped[int | None] = mapped_column(Integer)
    status: Mapped[str] = mapped_column(String(30), default="uploaded")
    vendor_id: Mapped[int | None] = mapped_column(ForeignKey("vendors.id"))
    release_id: Mapped[int | None] = mapped_column(ForeignKey("releases.id"))
    uploaded_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    last_processed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))

    pages: Mapped[list["DocumentPage"]] = relationship(back_populates="upload", cascade="all, delete-orphan")
    chunks: Mapped[list["DocumentChunk"]] = relationship(back_populates="upload", cascade="all, delete-orphan")
    runs: Mapped[list["PipelineRun"]] = relationship(back_populates="upload", cascade="all, delete-orphan")


class DocumentPage(Base):
    __tablename__ = "document_pages"
    __table_args__ = (UniqueConstraint("upload_id", "page_number", name="uq_page_upload_number"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    upload_id: Mapped[int] = mapped_column(ForeignKey("uploads.id"))
    page_number: Mapped[int] = mapped_column(Integer)
    raw_text: Mapped[str] = mapped_column(Text, default="")
    table_text: Mapped[str | None] = mapped_column(Text)
    hyperlinks: Mapped[list | None] = mapped_column(JSONB)
    warnings: Mapped[list | None] = mapped_column(JSONB)

    upload: Mapped["Upload"] = relationship(back_populates="pages")


class DocumentChunk(Base):
    __tablename__ = "document_chunks"
    __table_args__ = (UniqueConstraint("upload_id", "chunk_key", name="uq_chunk_upload_key"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    upload_id: Mapped[int] = mapped_column(ForeignKey("uploads.id"))
    chunk_key: Mapped[str] = mapped_column(String(64))
    chunk_index: Mapped[int] = mapped_column(Integer)
    page_number: Mapped[int] = mapped_column(Integer)
    section_path: Mapped[str] = mapped_column(String(500), default="")
    heading: Mapped[str | None] = mapped_column(String(300))
    raw_text: Mapped[str] = mapped_column(Text, default="")
    cleaned_text: Mapped[str] = mapped_column(Text, default="")

    upload: Mapped["Upload"] = relationship(back_populates="chunks")


class Feature(Base):
    __tablename__ = "features"
    __table_args__ = (UniqueConstraint("chunk_id", name="uq_feature_source_chunk"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    release_id: Mapped[int] = mapped_column(ForeignKey("releases.id"))
    module_id: Mapped[int | None] = mapped_column(ForeignKey("modules.id"))
    upload_id: Mapped[int] = mapped_column(ForeignKey("uploads.id"))
    chunk_id: Mapped[int] = mapped_column(ForeignKey("document_chunks.id"))
    source_page: Mapped[int | None] = mapped_column(Integer)

    title: Mapped[str] = mapped_column(String(300))
    feature_code: Mapped[str | None] = mapped_column(String(120))
    submodule: Mapped[str | None] = mapped_column(String(160))
    category: Mapped[str] = mapped_column(String(40), default="Enhancement")
    impact: Mapped[str] = mapped_column(String(20), default="Low")
    risk: Mapped[str] = mapped_column(String(20), default="Low")
    is_mandatory: Mapped[bool] = mapped_column(Boolean, default=False)
    is_optional: Mapped[bool] = mapped_column(Boolean, default=False)
    is_deprecated: Mapped[bool] = mapped_column(Boolean, default=False)
    is_preview: Mapped[bool] = mapped_column(Boolean, default=False)
    is_ga: Mapped[bool] = mapped_column(Boolean, default=False)
    doc_links: Mapped[list | None] = mapped_column(JSONB)

    exec_summary: Mapped[str | None] = mapped_column(Text)
    tech_summary: Mapped[str | None] = mapped_column(Text)
    admin_summary: Mapped[str | None] = mapped_column(Text)
    qa_summary: Mapped[str | None] = mapped_column(Text)
    migration_notes: Mapped[str | None] = mapped_column(Text)
    potential_risks: Mapped[str | None] = mapped_column(Text)
    business_impact: Mapped[str | None] = mapped_column(Text)
    source_excerpt: Mapped[str | None] = mapped_column(Text)
    enrichment_source: Mapped[str | None] = mapped_column(String(20))

    release: Mapped["Release"] = relationship(back_populates="features")
    module: Mapped["Module"] = relationship()
    chunk: Mapped["DocumentChunk"] = relationship()
    entities: Mapped[list["FeatureEntity"]] = relationship(back_populates="feature", cascade="all, delete-orphan")
    qa_tasks: Mapped[list["QATask"]] = relationship(back_populates="feature", cascade="all, delete-orphan")
    actions: Mapped[list["RecommendedAction"]] = relationship(back_populates="feature", cascade="all, delete-orphan")


class FeatureEntity(Base):
    __tablename__ = "feature_entities"

    id: Mapped[int] = mapped_column(primary_key=True)
    feature_id: Mapped[int] = mapped_column(ForeignKey("features.id"))
    entity_type: Mapped[str] = mapped_column(String(40))
    entity_value: Mapped[str] = mapped_column(String(300))

    feature: Mapped["Feature"] = relationship(back_populates="entities")


class QATask(Base):
    __tablename__ = "qa_tasks"

    id: Mapped[int] = mapped_column(primary_key=True)
    feature_id: Mapped[int] = mapped_column(ForeignKey("features.id"))
    release_id: Mapped[int] = mapped_column(ForeignKey("releases.id"))
    upload_id: Mapped[int] = mapped_column(ForeignKey("uploads.id"))
    chunk_id: Mapped[int | None] = mapped_column(ForeignKey("document_chunks.id"))
    source_page: Mapped[int | None] = mapped_column(Integer)

    task_type: Mapped[str] = mapped_column(String(40))
    title: Mapped[str] = mapped_column(String(400))
    description: Mapped[str | None] = mapped_column(Text)
    priority: Mapped[str] = mapped_column(String(20), default="Medium")
    risk_level: Mapped[str] = mapped_column(String(20), default="Low")
    owner_role: Mapped[str | None] = mapped_column(String(80))
    generated_reason: Mapped[str | None] = mapped_column(Text)

    feature: Mapped["Feature"] = relationship(back_populates="qa_tasks")


class RecommendedAction(Base):
    __tablename__ = "recommended_actions"

    id: Mapped[int] = mapped_column(primary_key=True)
    feature_id: Mapped[int] = mapped_column(ForeignKey("features.id"))
    upload_id: Mapped[int] = mapped_column(ForeignKey("uploads.id"))
    chunk_id: Mapped[int | None] = mapped_column(ForeignKey("document_chunks.id"))
    source_page: Mapped[int | None] = mapped_column(Integer)

    action: Mapped[str] = mapped_column(Text)
    priority: Mapped[str] = mapped_column(String(20), default="Medium")
    is_mandatory: Mapped[bool] = mapped_column(Boolean, default=False)

    feature: Mapped["Feature"] = relationship(back_populates="actions")


class PipelineRun(Base):
    __tablename__ = "pipeline_runs"

    id: Mapped[int] = mapped_column(primary_key=True)
    upload_id: Mapped[int] = mapped_column(ForeignKey("uploads.id"))
    status: Mapped[str] = mapped_column(String(20), default="running")
    started_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    finished_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    error: Mapped[str | None] = mapped_column(Text)
    retry_count: Mapped[int] = mapped_column(Integer, default=0)
    cancel_requested: Mapped[bool] = mapped_column(Boolean, default=False, server_default="false")

    upload: Mapped["Upload"] = relationship(back_populates="runs")
    logs: Mapped[list["ProcessingLog"]] = relationship(back_populates="run", cascade="all, delete-orphan")


class ProcessingLog(Base):
    __tablename__ = "processing_logs"

    id: Mapped[int] = mapped_column(primary_key=True)
    run_id: Mapped[int] = mapped_column(ForeignKey("pipeline_runs.id"))
    stage: Mapped[str] = mapped_column(String(60))
    stage_order: Mapped[int] = mapped_column(Integer, default=0)
    status: Mapped[str] = mapped_column(String(20), default="running")
    started_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    finished_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    duration_ms: Mapped[float | None] = mapped_column(Float)
    input_rows: Mapped[int | None] = mapped_column(Integer)
    output_rows: Mapped[int | None] = mapped_column(Integer)
    chunk_count: Mapped[int | None] = mapped_column(Integer)
    warning_count: Mapped[int] = mapped_column(Integer, default=0)
    error: Mapped[str | None] = mapped_column(Text)
    retry_count: Mapped[int] = mapped_column(Integer, default=0)

    run: Mapped["PipelineRun"] = relationship(back_populates="logs")


class DataQualityRun(Base):
    __tablename__ = "data_quality_runs"

    id: Mapped[int] = mapped_column(primary_key=True)
    run_id: Mapped[int | None] = mapped_column(ForeignKey("pipeline_runs.id"))
    status: Mapped[str] = mapped_column(String(20), default="running")
    started_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    finished_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))

    results: Mapped[list["DataQualityResult"]] = relationship(back_populates="dq_run", cascade="all, delete-orphan")


class DataQualityResult(Base):
    __tablename__ = "data_quality_results"

    id: Mapped[int] = mapped_column(primary_key=True)
    dq_run_id: Mapped[int] = mapped_column(ForeignKey("data_quality_runs.id"))
    check_name: Mapped[str] = mapped_column(String(160))
    status: Mapped[str] = mapped_column(String(20))
    rows_checked: Mapped[int] = mapped_column(Integer, default=0)
    rows_failed: Mapped[int] = mapped_column(Integer, default=0)
    severity: Mapped[str] = mapped_column(String(20), default="warning")
    details: Mapped[str | None] = mapped_column(Text)
    ran_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

    dq_run: Mapped["DataQualityRun"] = relationship(back_populates="results")


class AppSetting(Base):
    __tablename__ = "app_settings"

    key: Mapped[str] = mapped_column(String(80), primary_key=True)
    value: Mapped[str] = mapped_column(Text, default="")
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )


class Embedding(Base):
    __tablename__ = "embeddings"
    __table_args__ = (UniqueConstraint("entity_type", "entity_id", name="uq_embedding_entity"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    entity_type: Mapped[str] = mapped_column(String(30))
    entity_id: Mapped[int] = mapped_column(Integer)
    upload_id: Mapped[int | None] = mapped_column(ForeignKey("uploads.id"))
    chunk_id: Mapped[int | None] = mapped_column(ForeignKey("document_chunks.id"))
    text_preview: Mapped[str | None] = mapped_column(String(500))
    embedding_source: Mapped[str] = mapped_column(String(20), default="hash")
    vector: Mapped[list[float]] = mapped_column(Vector(settings.embedding_dim))

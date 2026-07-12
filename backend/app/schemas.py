"""Pydantic request/response models shared by the API routers."""
from datetime import datetime, date

from pydantic import BaseModel, ConfigDict


class ORMModel(BaseModel):
    model_config = ConfigDict(from_attributes=True)


class UploadOut(ORMModel):
    id: int
    file_name: str
    file_size: int
    checksum: str
    page_count: int | None = None
    status: str
    vendor_name: str | None = None
    release_version: str | None = None
    uploaded_at: datetime
    last_processed_at: datetime | None = None


class ProcessingLogOut(ORMModel):
    id: int
    stage: str
    stage_order: int
    status: str
    started_at: datetime | None = None
    finished_at: datetime | None = None
    duration_ms: float | None = None
    input_rows: int | None = None
    output_rows: int | None = None
    chunk_count: int | None = None
    warning_count: int = 0
    error: str | None = None
    retry_count: int = 0


class PipelineRunOut(ORMModel):
    id: int
    upload_id: int
    file_name: str | None = None
    status: str
    started_at: datetime
    finished_at: datetime | None = None
    error: str | None = None
    retry_count: int = 0
    logs: list[ProcessingLogOut] = []


class ReleaseOut(ORMModel):
    id: int
    vendor_name: str
    version: str
    name: str | None = None
    release_date: date | None = None
    source_file: str | None = None
    upload_id: int | None = None
    modules: list[str] = []
    feature_count: int = 0
    high_risk_count: int = 0
    mandatory_count: int = 0
    dq_status: str | None = None


class RecommendedActionOut(ORMModel):
    id: int
    action: str
    priority: str
    is_mandatory: bool
    source_page: int | None = None
    chunk_id: int | None = None


class FeatureOut(ORMModel):
    id: int
    title: str
    vendor_name: str | None = None
    release_version: str | None = None
    release_id: int
    module_name: str | None = None
    submodule: str | None = None
    category: str
    impact: str
    risk: str
    is_mandatory: bool
    is_deprecated: bool
    is_preview: bool
    is_ga: bool
    source_page: int | None = None
    chunk_id: int


class FeatureDetailOut(FeatureOut):
    feature_code: str | None = None
    exec_summary: str | None = None
    tech_summary: str | None = None
    admin_summary: str | None = None
    qa_summary: str | None = None
    migration_notes: str | None = None
    potential_risks: str | None = None
    business_impact: str | None = None
    source_excerpt: str | None = None
    enrichment_source: str | None = None
    doc_links: list | None = None
    entities: list[dict] = []
    actions: list[RecommendedActionOut] = []


class QATaskOut(ORMModel):
    id: int
    feature_id: int
    feature_title: str | None = None
    release_version: str | None = None
    task_type: str
    title: str
    description: str | None = None
    priority: str
    risk_level: str
    owner_role: str | None = None
    source_page: int | None = None
    generated_reason: str | None = None


class SearchResultOut(BaseModel):
    result_type: str
    entity_id: int
    title: str
    vendor: str | None = None
    release: str | None = None
    module: str | None = None
    page_number: int | None = None
    match_reason: str
    snippet: str
    score: float | None = None


class DataQualityResultOut(ORMModel):
    id: int
    check_name: str
    status: str
    rows_checked: int
    rows_failed: int
    severity: str
    details: str | None = None
    ran_at: datetime


class DashboardOut(BaseModel):
    total_releases: int
    total_features: int
    high_risk_changes: int
    deprecated_count: int
    mandatory_actions: int
    qa_task_count: int
    avg_processing_seconds: float | None = None
    failed_stages: int
    features_by_vendor: list[dict]
    features_by_module: list[dict]
    change_categories: list[dict]
    risk_distribution: list[dict]
    qa_by_release: list[dict]
    recent_uploads: list[UploadOut]
    highest_risk_features: list[FeatureOut]
    mandatory_action_list: list[dict]

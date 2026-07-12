// Typed API client for the ERP Release Intelligence backend.

export interface Upload {
  id: number;
  file_name: string;
  file_size: number;
  checksum: string;
  page_count: number | null;
  status: string;
  vendor_name: string | null;
  release_version: string | null;
  uploaded_at: string;
  last_processed_at: string | null;
}

export interface ProcessingLog {
  id: number;
  stage: string;
  stage_order: number;
  status: string;
  started_at: string | null;
  finished_at: string | null;
  duration_ms: number | null;
  input_rows: number | null;
  output_rows: number | null;
  chunk_count: number | null;
  warning_count: number;
  error: string | null;
  retry_count: number;
}

export interface PipelineRun {
  id: number;
  upload_id: number;
  file_name: string | null;
  status: string;
  started_at: string;
  finished_at: string | null;
  error: string | null;
  retry_count: number;
  logs: ProcessingLog[];
}

export interface Release {
  id: number;
  vendor_name: string;
  version: string;
  name: string | null;
  release_date: string | null;
  source_file: string | null;
  upload_id: number | null;
  modules: string[];
  feature_count: number;
  high_risk_count: number;
  mandatory_count: number;
  dq_status: string | null;
}

export interface Feature {
  id: number;
  title: string;
  vendor_name: string | null;
  release_version: string | null;
  release_id: number;
  module_name: string | null;
  submodule: string | null;
  category: string;
  impact: string;
  risk: string;
  is_mandatory: boolean;
  is_deprecated: boolean;
  is_preview: boolean;
  is_ga: boolean;
  source_page: number | null;
  chunk_id: number;
}

export interface RecommendedAction {
  id: number;
  action: string;
  priority: string;
  is_mandatory: boolean;
  source_page: number | null;
  chunk_id: number | null;
}

export interface FeatureDetail extends Feature {
  feature_code: string | null;
  exec_summary: string | null;
  tech_summary: string | null;
  admin_summary: string | null;
  qa_summary: string | null;
  migration_notes: string | null;
  potential_risks: string | null;
  business_impact: string | null;
  source_excerpt: string | null;
  enrichment_source: string | null;
  doc_links: string[] | null;
  entities: { entity_type: string; entity_value: string }[];
  actions: RecommendedAction[];
}

export interface QATask {
  id: number;
  feature_id: number;
  feature_title: string | null;
  release_version: string | null;
  task_type: string;
  title: string;
  description: string | null;
  priority: string;
  risk_level: string;
  owner_role: string | null;
  source_page: number | null;
  generated_reason: string | null;
}

export interface SearchResult {
  result_type: string;
  entity_id: number;
  title: string;
  vendor: string | null;
  release: string | null;
  module: string | null;
  page_number: number | null;
  match_reason: string;
  snippet: string;
  score: number | null;
}

export interface DQResult {
  id: number;
  check_name: string;
  status: string;
  rows_checked: number;
  rows_failed: number;
  severity: string;
  details: string | null;
  ran_at: string;
}

export interface DQRun {
  id: number;
  run_id: number | null;
  status: string;
  started_at: string;
  finished_at: string | null;
  results: DQResult[];
}

export interface ChartDatum {
  label: string;
  value: number;
}

export interface Dashboard {
  total_releases: number;
  total_features: number;
  high_risk_changes: number;
  deprecated_count: number;
  mandatory_actions: number;
  qa_task_count: number;
  avg_processing_seconds: number | null;
  failed_stages: number;
  features_by_vendor: ChartDatum[];
  features_by_module: ChartDatum[];
  change_categories: ChartDatum[];
  risk_distribution: ChartDatum[];
  qa_by_release: ChartDatum[];
  recent_uploads: Upload[];
  highest_risk_features: Feature[];
  mandatory_action_list: {
    id: number;
    action: string;
    priority: string;
    feature_id: number;
    source_page: number | null;
  }[];
}

export interface Lineage {
  entity_type: string;
  entity_id: number;
  title: string;
  vendor: string | null;
  release: string | null;
  source_file: string | null;
  checksum: string | null;
  page_number: number;
  document_section: string;
  chunk_id: number;
  raw_text: string;
  cleaned_text: string;
  enrichment_output: Record<string, string | null> | null;
}

export interface ModuleRiskMatrix {
  risk_levels: string[];
  modules: string[];
  cells: { module: string; counts: number[] }[];
}

export interface ReleaseBreakdown {
  release_id: number;
  vendor: string;
  version: string;
  release_date: string | null;
  feature_count: number;
  categories: Record<string, number>;
  risks: Record<string, number>;
  mandatory_count: number;
  deprecated_count: number;
  qa_task_count: number;
}

export interface ReleaseComparison {
  releases: ReleaseBreakdown[];
  deltas: {
    from: string;
    to: string;
    feature_count: number;
    mandatory_count: number;
    deprecated_count: number;
    high_risk: number;
    qa_task_count: number;
  }[];
}

export interface Trends {
  buckets: string[];
  series: {
    vendor: string;
    points: { features: number; high_risk: number; mandatory: number }[];
  }[];
}

export interface EntityFrequency {
  available_types: string[];
  entities: { entity_type: string; entity_value: string; count: number }[];
}

export interface SystemHealth {
  database: { ok: boolean; pgvector_version: string | null };
  disk: { total_bytes: number; free_bytes: number; landing_bytes: number; bronze_bytes: number };
  queue: {
    upload_status_counts: Record<string, number>;
    running_run_id: number | null;
    active_stage: string | null;
  };
  modes: {
    enrichment: string;
    embeddings: string;
    openai_model: string;
    embedding_model: string;
    embedding_dim: number;
  };
  recent_failures: { run_id: number; stage: string; error: string; finished_at: string | null }[];
}

export interface SystemSettings {
  openai_api_key: string;
  openai_model: string;
  embedding_model: string;
  embedding_dim: number;
}

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  const response = await fetch(path, init);
  if (!response.ok) {
    const body = await response.json().catch(() => ({}));
    throw new Error(body.detail ?? `Request failed: ${response.status}`);
  }
  return response.json();
}

export const api = {
  dashboard: () => request<Dashboard>('/api/dashboard'),
  uploads: () => request<Upload[]>('/api/uploads'),
  uploadFile: (file: File) => {
    const form = new FormData();
    form.append('file', file);
    return request<Upload>('/api/uploads', { method: 'POST', body: form });
  },
  processUpload: (id: number) =>
    request<Upload>(`/api/uploads/${id}/process`, { method: 'POST' }),
  processAll: () => request<{ queued: number[] }>('/api/uploads/process-all', { method: 'POST' }),
  cancelRun: (id: number) =>
    request<{ cancel_requested: number }>(`/api/pipeline-runs/${id}/cancel`, { method: 'POST' }),
  deleteUpload: (id: number) =>
    request<{ deleted: number }>(`/api/uploads/${id}`, { method: 'DELETE' }),
  pipelineRuns: () => request<PipelineRun[]>('/api/pipeline-runs'),
  releases: (params?: Record<string, string>) =>
    request<Release[]>(`/api/releases?${new URLSearchParams(params ?? {})}`),
  features: (params?: Record<string, string>) =>
    request<Feature[]>(`/api/features?${new URLSearchParams(params ?? {})}`),
  feature: (id: number) => request<FeatureDetail>(`/api/features/${id}`),
  qaTasks: (params?: Record<string, string>) =>
    request<QATask[]>(`/api/qa-tasks?${new URLSearchParams(params ?? {})}`),
  search: (q: string, mode: 'keyword' | 'semantic') =>
    request<SearchResult[]>(`/api/search?${new URLSearchParams({ q, mode })}`),
  dqRuns: () => request<DQRun[]>('/api/data-quality/runs'),
  triggerDq: () => request<{ id: number }>('/api/data-quality/runs', { method: 'POST' }),
  lineage: (entityType: string, entityId: number) =>
    request<Lineage>(`/api/lineage/${entityType}/${entityId}`),
  moduleRiskMatrix: () => request<ModuleRiskMatrix>('/api/analytics/module-risk-matrix'),
  releaseComparison: (ids: number[]) =>
    request<ReleaseComparison>(`/api/analytics/release-comparison?release_ids=${ids.join(',')}`),
  trends: () => request<Trends>('/api/analytics/trends'),
  systemHealth: () => request<SystemHealth>('/api/system/health'),
  getSettings: () => request<SystemSettings>('/api/system/settings'),
  updateSettings: (update: Partial<Omit<SystemSettings, 'embedding_dim'>>) =>
    request<{ updated: string[] }>('/api/system/settings', {
      method: 'PUT',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(update),
    }),
  entityFrequency: (entityType?: string) =>
    request<EntityFrequency>(
      `/api/analytics/entity-frequency${entityType ? `?entity_type=${entityType}` : ''}`,
    ),
};

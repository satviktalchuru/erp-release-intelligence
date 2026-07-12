# Data Model

## Core reference tables

- **vendors** — unique vendor names (Oracle, SAP, Microsoft Dynamics 365, …).
- **releases** — one row per `(vendor_id, version)` with release date and the
  upload that produced it.
- **modules** — recognized ERP modules (Payroll, General Ledger, Inventory, …).

## Document tables

- **uploads** — landing-zone record: file name, size, SHA-256 checksum
  (unique), storage path, page count, processing status, timestamps.
- **document_pages** — bronze layer: raw page text, table text, hyperlinks,
  extraction warnings; unique on `(upload_id, page_number)`.
- **document_chunks** — silver layer: heading, section path, chunk order,
  raw + cleaned text; unique on `(upload_id, chunk_key)`.

## Analytical tables

- **features** — one per source chunk (unique `chunk_id`): title, category,
  impact, risk, mandatory/optional/deprecated/preview/GA flags, doc links,
  eight enrichment fields, source excerpt, and lineage columns
  (`release_id`, `module_id`, `upload_id`, `chunk_id`, `source_page`).
- **feature_entities** — recognized entities per feature
  (module, api, report, role, permission, table, workflow, configuration,
  security, localization, country, business_process).
- **qa_tasks** — generated QA work items: type (regression / smoke /
  edge_case / validation / acceptance / risk_area), priority, risk level,
  suggested owner role, generated reason, and full lineage.
- **recommended_actions** — enrichment-derived actions with mandatory flag
  and lineage.

## Operational tables

- **pipeline_runs** — one per processing attempt with status, timing, error,
  retry count.
- **processing_logs** — one per stage per run: order, status, timings,
  input/output rows, chunk count, warnings, error.
- **data_quality_runs / data_quality_results** — persisted validation
  outcomes: check name, status, rows checked/failed, severity.
- **embeddings** — 384-dim pgvector rows keyed on `(entity_type, entity_id)`
  covering cleaned chunks and feature summaries, each with `upload_id` /
  `chunk_id` lineage and the embedding source (`openai` or `hash`).

## Key relationships

```
vendors 1─n releases 1─n features n─1 modules
uploads 1─n document_pages
uploads 1─n document_chunks 1─1 features
features 1─n qa_tasks, recommended_actions, feature_entities
pipeline_runs 1─n processing_logs
data_quality_runs 1─n data_quality_results
embeddings n─1 document_chunks (lineage)
```

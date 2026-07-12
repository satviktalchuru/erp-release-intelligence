# Architecture

## Bronze / Silver / Gold

The pipeline follows a medallion architecture so every layer of derivation is
inspectable and reproducible:

| Layer | Storage | Contents |
|-------|---------|----------|
| Landing | `data/landing/` + `uploads` table | Original PDFs, SHA-256 checksum, file metadata |
| Bronze | `data/bronze/{upload_id}/` + `document_pages` | Raw page text, table text, hyperlinks, extraction warnings — never discarded |
| Silver | `document_chunks` | Cleaned text with headers/footers removed, semantic chunks split on document headings (not token counts), each with page number and heading path |
| Gold | `releases`, `features`, `qa_tasks`, `recommended_actions`, … | Normalized, analytics-ready records with classification and enrichment |

## Pipeline stages

Each run records 11 stages in `processing_logs` with start/end time, duration,
input/output row counts, chunk counts, warnings, and errors:

1. PDF Uploaded
2. Text Parsed (bronze extraction; runs before metadata so detection sees text)
3. Metadata Extracted (vendor, version, release date)
4. Text Cleaned (whitespace, headers/footers, encoding artifacts)
5. Sections Identified (heading-based semantic chunking)
6. Entities Extracted (modules, APIs, reports, roles, tables, workflows, …)
7. Features Classified (category, impact, risk from language signals)
8. AI Enrichment Generated (8 summary fields, chunk-grounded)
9. QA Tasks Generated (regression, smoke, edge cases, validation, acceptance, risk areas)
10. Database Loaded (idempotent upserts + embedding refresh)
11. Data Quality Validated (8 checks persisted per run)

## Idempotency

- Uploads are deduplicated by SHA-256 checksum (`skipped duplicate` status).
- Releases upsert on `(vendor_id, version)`.
- Chunks upsert on `(upload_id, chunk_key)` where `chunk_key` is a stable hash
  of section path + order; chunks that disappear on reprocess are pruned along
  with their derived features.
- Features upsert on their source `chunk_id` (one feature per source chunk).
- Embeddings upsert on `(entity_type, entity_id)`.
- Failed runs keep their stage logs and can be retried from the upload record;
  `retry_count` increments per run.

## Lineage

Every derived table carries `upload_id`, `chunk_id`, and `page_number`. The
`/api/lineage/{entity_type}/{entity_id}` endpoint walks any feature, QA task,
or recommended action back to: vendor → release → source file + checksum →
page → document section → raw text → cleaned text → enrichment output.

## AI enrichment with grounding

Enrichment is schema-constrained (Pydantic) and must echo the source chunk id
it was generated from. With no `OPENAI_API_KEY`, a deterministic rule-based
generator produces the same structure from classification signals, so the app
is fully demoable offline. The `enrichment_source` column records which path
produced each record (`llm` or `rules`).

## Search

- **Keyword**: SQL `ILIKE` across features, chunks, QA tasks, actions, releases.
- **Semantic**: pgvector cosine distance over 384-dim embeddings of cleaned
  chunks and feature summaries. OpenAI `text-embedding-3-small`
  (`dimensions=384`) when a key is set; otherwise a deterministic token
  feature-hashing embedder with the same dimensionality.

Both modes return the source page and lineage link for every hit.

## Observability and data quality

`pipeline_runs` + `processing_logs` power the stage timeline UI. After every
load, eight validation checks run and persist to `data_quality_runs` /
`data_quality_results` (release completeness, orphaned QA tasks, checksum
duplicates, duplicate feature titles, summary-to-chunk lineage, complete stage
logs). Severity `error` checks fail the DQ run; `warning` checks surface in
the UI without failing it.

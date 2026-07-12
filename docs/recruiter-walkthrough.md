# 3-Minute Demo Walkthrough

A script for showing this project to a technical audience, and the
engineering choices worth calling out.

## The demo (3 minutes)

1. **Uploads (30s)** — Drag in an ERP release note PDF. Point out the
   SHA-256 checksum, page count, and file metadata captured at landing.
   Drop the *same file* in again: it comes back as `skipped duplicate` —
   checksum-aware ingestion, not filename matching.

2. **Pipeline Runs (45s)** — Click *Process now*, open Pipeline Runs, and
   watch the 11-stage timeline fill in: each stage records duration,
   input/output row counts, chunk counts, and warnings. This is real
   observability, not a progress spinner.

3. **Features (45s)** — Open a feature. The table shows category, impact,
   risk, and mandatory/deprecated flags derived from language signals. The
   detail panel shows eight enrichment fields (executive/technical/admin/QA
   summaries, migration notes, risks, actions, business impact) plus the
   verbatim source excerpt with its page number.

4. **Lineage (30s)** — Click "View source chunk lineage". Every generated
   record traces to vendor → release → source file checksum → page →
   section → raw text → cleaned text → enrichment output. Nothing is
   unauditable.

5. **Search + Data Quality (30s)** — Run a keyword search ("payroll"), flip
   to semantic mode (pgvector cosine similarity). Then show the Data Quality
   screen: eight validation checks that ran automatically after load.

## Engineering choices that matter

- **Bronze/silver/gold separation** — raw extraction is preserved on disk and
  in `document_pages`; cleaned chunks are a separate layer; analytics tables
  are fully normalized. Any layer can be rebuilt from the one below it.
- **Semantic chunking, not token chunking** — chunks follow document headings
  and hierarchy, so a chunk is a feature description, not an arbitrary window.
- **Idempotent loads** — checksum dedupe at landing, upserts on natural keys
  (vendor+version, upload+chunk_key, chunk_id), pruning of stale chunks.
  Reprocessing never duplicates.
- **Grounded AI with a deterministic fallback** — enrichment must cite its
  source chunk id; without an API key a rule-based generator produces the
  same schema, so the pipeline is testable and demoable offline, and the
  `enrichment_source` column makes the provenance explicit.
- **Operational surface area** — stage-level processing logs, retry counts,
  persisted data quality results, and a UI built for scanning dense release
  data rather than marketing.

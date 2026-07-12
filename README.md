# ERP Release Intelligence

A local-first data engineering application that turns uploaded ERP release note
PDFs (Oracle, SAP, Microsoft Dynamics 365, or any vendor) into normalized,
searchable, analytics-ready datasets — with lineage, observability, data
quality checks, and AI-assisted enrichment.

Instead of reading hundreds of pages of release notes, release managers and QA
leads get structured features, risks, recommended actions, and generated QA
plans, every one of them traceable back to the exact source page and text chunk.

## Demo

![Walkthrough: uploading a release note PDF, the 11-stage pipeline, dashboard analytics, feature enrichment, search, and lineage](docs/demo.gif)

*Uploading a live third-party release note → 11-stage pipeline → dashboard
analytics across vendors → feature enrichment detail → QA tasks → keyword and
semantic search → source lineage → system health.*

## Architecture at a glance

```
PDF upload ─▶ Landing zone (checksum, dedupe)
          ─▶ Bronze  (raw page text, tables, links — never discarded)
          ─▶ Silver  (cleaned text, semantic heading-based chunks)
          ─▶ Gold    (normalized releases / features / risks / QA tasks)
          ─▶ Embeddings (pgvector) + data quality checks + stage logs
```

- **Backend**: FastAPI + SQLAlchemy + Alembic + PostgreSQL + pgvector
- **PDF parsing**: PyMuPDF (text, links) + pdfplumber (tables)
- **Frontend**: React + TypeScript + Tailwind + Chart.js
- **Enrichment**: OpenAI when `OPENAI_API_KEY` is set; deterministic
  rule-based fallback otherwise, so the demo works fully offline
- **Search**: keyword (SQL) + semantic (pgvector cosine similarity)

See [docs/architecture.md](docs/architecture.md), [docs/data-model.md](docs/data-model.md),
and [docs/recruiter-walkthrough.md](docs/recruiter-walkthrough.md).

## Local setup

Prerequisites: Python 3.11+, Node 20+, PostgreSQL 16+ with the `pgvector`
extension available.

```bash
# 1. Database
createdb erp_release_intel
psql -d erp_release_intel -c "CREATE EXTENSION IF NOT EXISTS vector;"

# 2. Backend
cd backend
python3 -m venv .venv && .venv/bin/pip install -e ".[dev]"
# set DATABASE_URL in ../.env if your Postgres differs from the default
.venv/bin/alembic upgrade head
.venv/bin/uvicorn app.main:app --port 8100 --reload

# 3. Frontend (separate terminal)
cd frontend
npm install
npm run dev          # http://localhost:5173 (proxies /api to :8100)
```

Optional: put `OPENAI_API_KEY=sk-...` in `.env` at the repo root to switch
enrichment and embeddings from the deterministic fallback to the LLM.

## Demo workflow

1. Open **Uploads** and drop in an ERP release note PDF. Three ready-to-use
   samples (`Oracle_Q3_2026.pdf`, `SAP_2026_FP01.pdf`,
   `Dynamics365_ReleaseWave2.pdf`) are in [`samples/`](samples/) — see
   [samples/README.md](samples/README.md) for what's in them and a primer on
   the ERP release cycle they simulate.
2. Click **Process now** and watch the 11-stage timeline on **Pipeline Runs**.
3. Explore **Releases**, **Features** (with per-feature enrichment),
   **QA Tasks**, and the **Dashboard**.
4. Use **Search** in keyword or semantic mode.
5. Check **Data Quality** for the post-load validation results.
6. Open **Lineage** from any feature or QA task to see raw text → cleaned
   text → enrichment, with file checksum and page number.
7. Upload the same file again: it is detected by SHA-256 checksum and
   skipped; reprocessing updates records instead of duplicating them.

## Repository layout

```
backend/app/etl/        # landing, extraction, cleaning, chunking, metadata,
                        # classification, enrichment, embeddings, load,
                        # quality, orchestrator
backend/app/routers/    # REST API per resource boundary
backend/migrations/     # alembic schema migrations
frontend/src/pages/     # one screen per operational surface
data/landing/           # uploaded PDFs (gitignored)
data/bronze/            # raw extraction output (gitignored)
```

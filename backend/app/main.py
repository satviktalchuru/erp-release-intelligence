"""FastAPI app setup and router registration."""
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.routers import (
    analytics,
    dashboard,
    data_quality,
    features,
    lineage,
    pipeline_runs,
    qa_tasks,
    releases,
    search,
    system,
    uploads,
)

app = FastAPI(title="ERP Release Intelligence", version="0.1.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"],
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/api/health")
def health() -> dict:
    return {"status": "ok", "service": "erp-release-intelligence"}


app.include_router(uploads.router)
app.include_router(pipeline_runs.router)
app.include_router(releases.router)
app.include_router(features.router)
app.include_router(qa_tasks.router)
app.include_router(search.router)
app.include_router(data_quality.router)
app.include_router(lineage.router)
app.include_router(dashboard.router)
app.include_router(analytics.router)
app.include_router(system.router)

"""Vercel entry point for one private owner. No local files or database required."""

import os
from tempfile import gettempdir

from fastapi import FastAPI
from fastapi.responses import JSONResponse
from vercel.blob.errors import BlobError

from app.api.v1 import datasets, health, investigations
from app.core.config import get_settings
from app.core.owner import protect_workspace
from app.repositories.blob import BlobDatasets, BlobInvestigations
from app.services.investigation_service import InvestigationService

settings = get_settings()
settings.upload_dir = gettempdir() + "/trace-uploads"
settings.max_upload_bytes = 4_000_000
settings.llm_provider = "hosted-cpu"

app = FastAPI(title="TRACE", docs_url=None, redoc_url=None, openapi_url=None)
protect_workspace(app, os.getenv("TRACE_ACCESS_KEY", ""))
for module in (health, datasets, investigations):
    app.include_router(module.router, prefix="/api/v1")


def hosted_service() -> InvestigationService:
    """Use immutable private objects instead of a local database."""
    return InvestigationService(BlobInvestigations(), BlobDatasets())


app.dependency_overrides[datasets.get_repository] = BlobDatasets
app.dependency_overrides[investigations.get_service] = hosted_service
app.dependency_overrides[investigations.get_repository] = BlobInvestigations


@app.exception_handler(BlobError)
async def storage_unavailable(_request, exc: BlobError) -> JSONResponse:
    """Avoid leaking storage details or access tokens."""
    print("TRACE storage failure", type(exc).__name__)
    return JSONResponse({"detail": "Private storage unavailable. Retry shortly."}, status_code=503)

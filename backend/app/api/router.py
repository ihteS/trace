"""Versioned API router."""
from fastapi import APIRouter

from app.api.v1 import datasets, health, investigations, reports

api_router = APIRouter(prefix="/api/v1")
for module in (health, datasets, investigations, reports):
    api_router.include_router(module.router)

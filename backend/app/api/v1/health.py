"""Health route."""
from fastapi import APIRouter
from pydantic import BaseModel

router = APIRouter()

class HealthResponse(BaseModel):
    """Liveness response."""
    status: str

@router.get("/health", response_model=HealthResponse)
async def health() -> HealthResponse:
    """Report application liveness, independent of external services."""
    return HealthResponse(status="ok")

"""Investigation HTTP endpoints."""
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.session import get_session
from app.repositories.investigation_repository import InvestigationRepository
from app.schemas.investigation import InvestigationCreate, InvestigationRead, InvestigationResults
from app.services.investigation_service import InvestigationService

router = APIRouter(prefix="/investigations", tags=["investigations"])

@router.post("", response_model=InvestigationRead, status_code=202)
async def create_investigation(
    request: InvestigationCreate, session: AsyncSession = Depends(get_session)
) -> InvestigationRead:
    """Queue an investigation once workflow support is installed."""
    item = await InvestigationService(InvestigationRepository(session)).create(request)
    return InvestigationRead.model_validate(item)

@router.get("/{investigation_id}", response_model=InvestigationRead)
async def get_investigation(investigation_id: UUID, session: AsyncSession = Depends(get_session)) -> InvestigationRead:
    """Read persisted investigation metadata."""
    item = await InvestigationRepository(session).get(investigation_id)
    if item is None:
        raise HTTPException(status_code=404, detail="Investigation not found")
    return InvestigationRead.model_validate(item)

@router.get("/{investigation_id}/results", response_model=InvestigationResults)
async def get_results(investigation_id: UUID, session: AsyncSession = Depends(get_session)) -> InvestigationResults:
    """Return only persisted findings; no fabricated output."""
    item = await InvestigationRepository(session).get(investigation_id)
    if item is None:
        raise HTTPException(status_code=404, detail="Investigation not found")
    return InvestigationResults(investigation_id=item.id, status=item.status, findings=item.findings)

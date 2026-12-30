"""Investigation HTTP endpoints."""

from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.session import get_session
from app.llm.provider import ModelUnavailable
from app.repositories.dataset_repository import DatasetRepository
from app.repositories.investigation_repository import InvestigationRepository
from app.schemas.investigation import (
    Conversation,
    InvestigationCreate,
    InvestigationList,
    InvestigationRead,
    InvestigationResults,
)
from app.services.investigation_service import InvestigationService

router = APIRouter(prefix="/investigations", tags=["investigations"])


def get_repository(session: AsyncSession = Depends(get_session)) -> InvestigationRepository:
    """Select the investigation repository for this workspace."""
    return InvestigationRepository(session)


def get_service(session: AsyncSession = Depends(get_session)) -> InvestigationService:
    """Bind both repositories to the request session."""
    return InvestigationService(InvestigationRepository(session), DatasetRepository(session))


@router.get("", response_model=InvestigationList)
async def list_investigations(service: InvestigationService = Depends(get_service)) -> InvestigationList:
    """Return saved investigation history."""
    return InvestigationList(items=[InvestigationRead.model_validate(item) for item in await service.list()])


@router.post("", response_model=InvestigationRead, status_code=201)
async def create_investigation(
    request: InvestigationCreate, service: InvestigationService = Depends(get_service)
) -> InvestigationRead:
    """Run a supported investigation synchronously."""
    try:
        item = await service.create(request)
    except ModelUnavailable as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc
    except LookupError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    return InvestigationRead.model_validate(item)


@router.get("/{investigation_id}/conversation", response_model=Conversation)
async def get_conversation(
    investigation_id: UUID, service: InvestigationService = Depends(get_service)
) -> Conversation:
    """Reopen a thread at a specific answer."""
    conversation = await service.conversation(investigation_id)
    if conversation is None:
        raise HTTPException(status_code=404, detail="Investigation not found")
    return conversation


@router.get("/{investigation_id}", response_model=InvestigationRead)
async def get_investigation(
    investigation_id: UUID, repository: InvestigationRepository = Depends(get_repository)
) -> InvestigationRead:
    """Read persisted investigation metadata."""
    item = await repository.get(investigation_id)
    if item is None:
        raise HTTPException(status_code=404, detail="Investigation not found")
    return InvestigationRead.model_validate(item)


@router.get("/{investigation_id}/results", response_model=InvestigationResults)
async def get_results(
    investigation_id: UUID, service: InvestigationService = Depends(get_service)
) -> InvestigationResults:
    """Return only persisted findings; no fabricated output."""
    item = await service.results(investigation_id)
    if item is None:
        raise HTTPException(status_code=404, detail="Investigation not found")
    return item

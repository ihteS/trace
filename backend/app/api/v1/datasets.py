"""Dataset HTTP endpoints."""
from uuid import UUID

from fastapi import APIRouter, Depends, File, HTTPException, UploadFile
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import get_settings
from app.db.session import get_session
from app.repositories.dataset_repository import DatasetRepository
from app.schemas.dataset import DatasetList, DatasetProfile, DatasetRead
from app.services.dataset_service import DatasetService
from app.services.storage_service import StorageService

router = APIRouter(prefix="/datasets", tags=["datasets"])


def get_repository(session: AsyncSession = Depends(get_session)) -> DatasetRepository:
    """Select the dataset repository for this workspace."""
    return DatasetRepository(session)

@router.post("/upload", response_model=DatasetRead, status_code=201)
async def upload_dataset(
    file: UploadFile = File(...), repository: DatasetRepository = Depends(get_repository)
) -> DatasetRead:
    """Store and profile an uploaded CSV or Excel file."""
    try:
        item = await DatasetService(repository, StorageService(get_settings())).upload(file)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    return DatasetRead.model_validate(item)

@router.get("", response_model=DatasetList)
async def list_datasets(repository: DatasetRepository = Depends(get_repository)) -> DatasetList:
    """List known datasets."""
    items = await repository.list()
    return DatasetList(items=[DatasetRead.model_validate(item) for item in items])

@router.get("/{dataset_id}", response_model=DatasetRead)
async def get_dataset(dataset_id: UUID, repository: DatasetRepository = Depends(get_repository)) -> DatasetRead:
    """Read one dataset's metadata."""
    item = await repository.get(dataset_id)
    if item is None:
        raise HTTPException(status_code=404, detail="Dataset not found")
    return DatasetRead.model_validate(item)

@router.get("/{dataset_id}/profile", response_model=DatasetProfile)
async def get_profile(dataset_id: UUID, repository: DatasetRepository = Depends(get_repository)) -> DatasetProfile:
    """Return the persisted profile, if available."""
    item = await repository.get(dataset_id)
    if item is None:
        raise HTTPException(status_code=404, detail="Dataset not found")
    return DatasetProfile(
        dataset_id=item.id,
        status=item.profiling_status,
        schema_metadata=item.schema_metadata or None,
        row_count=item.row_count,
        column_count=item.column_count,
    )

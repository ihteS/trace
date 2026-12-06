"""Dataset application operations."""
from pathlib import Path

from fastapi import UploadFile

from app.models.dataset import Dataset
from app.repositories.dataset_repository import DatasetRepository
from app.services.storage_service import StorageService


class DatasetService:
    """Validate metadata and persist a bounded upload."""
    def __init__(self, repository: DatasetRepository, storage: StorageService) -> None:
        self.repository = repository
        self.storage = storage

    async def upload(self, file: UploadFile) -> Dataset:
        filename = Path(file.filename or "").name
        suffix = Path(filename).suffix.lower()
        if suffix not in {".csv", ".xlsx", ".xls"}:
            raise ValueError("Only CSV and Excel files are supported")
        location, size = await self.storage.save(file, suffix)
        return await self.repository.add(
            Dataset(
                original_filename=filename,
                storage_location=location,
                file_format=suffix[1:],
                file_size=size,
                profiling_status="pending",
            )
        )

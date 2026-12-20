"""Dataset application operations."""

from pathlib import Path

from fastapi import UploadFile
from starlette.concurrency import run_in_threadpool

from app.data_processing.profile_upload import profile_upload
from app.models.dataset import Dataset
from app.repositories.dataset_repository import DatasetRepository
from app.services.storage_service import StorageService


class DatasetService:
    """Validate, profile and persist a bounded upload."""

    def __init__(self, repository: DatasetRepository, storage: StorageService) -> None:
        self.repository = repository
        self.storage = storage

    async def upload(self, file: UploadFile) -> Dataset:
        """Store only usable datasets and discard failed uploads."""
        filename = Path((file.filename or "").replace("\\", "/")).name
        suffix = Path(filename).suffix.lower()
        if len(filename) > 255 or "\x00" in filename or suffix not in {".csv", ".xlsx", ".xls"}:
            raise ValueError("Choose a CSV, XLSX or XLS file with a name up to 255 characters.")
        location, size = await self.storage.save(file, suffix)
        try:
            profile = await run_in_threadpool(profile_upload, Path(location))
            return await self.repository.add(
                Dataset(
                    original_filename=filename,
                    storage_location=location,
                    file_format=suffix[1:],
                    file_size=size,
                    profiling_status="complete",
                    row_count=profile.row_count,
                    column_count=len(profile.columns),
                    schema_metadata=profile.model_dump(mode="json"),
                )
            )
        except Exception:
            Path(location).unlink(missing_ok=True)
            raise

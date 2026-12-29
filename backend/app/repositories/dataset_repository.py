"""Dataset persistence operations."""
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from pathlib import Path
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import get_settings
from app.models.dataset import Dataset


class DatasetRepository:
    """Store and retrieve dataset metadata."""
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def add(self, dataset: Dataset) -> Dataset:
        self.session.add(dataset)
        await self.session.commit()
        return dataset

    async def get(self, dataset_id: UUID) -> Dataset | None:
        return await self.session.get(Dataset, dataset_id)

    @asynccontextmanager
    async def source(self, dataset: Dataset) -> AsyncIterator[Path]:
        """Only open a source inside the configured local directory."""
        path = Path(dataset.storage_location).resolve()
        if path.parent != Path(get_settings().upload_dir).resolve() or path.suffix != "." + dataset.file_format:
            raise ValueError("The source is outside the upload directory. Upload it again.")
        yield path

    async def list(self) -> list[Dataset]:
        result = await self.session.execute(select(Dataset).order_by(Dataset.created_at.desc()))
        return list(result.scalars().all())

"""Immutable per-record storage for the single-owner Vercel deployment."""

import asyncio
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from datetime import UTC, datetime
from pathlib import Path
from tempfile import TemporaryDirectory
from uuid import UUID, uuid4

from vercel import blob
from vercel.blob.errors import BlobNotFoundError

from app.models.dataset import Dataset
from app.models.investigation import Investigation
from app.repositories.dataset_repository import DatasetRepository
from app.repositories.investigation_repository import InvestigationRepository
from app.schemas.dataset import DatasetRead
from app.schemas.investigation import InvestigationRead


class StoredDataset(DatasetRead):
    """Private profile accompanying a source object."""

    schema_metadata: dict


class StoredRun(InvestigationRead):
    """Persist evidence and answers as one immutable object."""

    workflow_state: dict
    findings: list
    execution_metadata: dict


class Records[T: (Dataset, Investigation)]:
    """Append private metadata records without concurrent read-modify-write races."""

    prefix: str
    schema: type[StoredDataset] | type[StoredRun]
    model: type[T]

    def __init__(self) -> None:
        pass

    async def save(self, item: T) -> T:
        """Commit a complete record before returning the result."""
        item.created_at = item.updated_at = datetime.now(UTC)
        data = self.schema.model_validate(item).model_dump_json().encode()
        await blob.put_blob(f"{self.prefix}/{item.id}.json", data, access="private", content_type="application/json")
        return item

    async def get(self, item_id: UUID) -> T | None:
        """Only resolve canonical UUID paths within this collection."""
        try:
            record = await blob.get_blob(f"{self.prefix}/{item_id}.json", access="private")
        except BlobNotFoundError:
            return None
        return self.model(**self.schema.model_validate_json(record.body).model_dump())

    async def list(self) -> list[T]:
        """Read metadata in bounded batches without downloading any source files."""
        ids = [UUID(Path(entry.pathname).stem) async for entry in blob.query_blobs(prefix=self.prefix + "/")]
        items: list[T] = []
        for start in range(0, len(ids), 8):
            batch = await asyncio.gather(*(self.get(key) for key in ids[start : start + 8]))
            items.extend(item for item in batch if item is not None)
        return sorted(items, key=lambda item: item.created_at, reverse=True)


class BlobDatasets(Records[Dataset], DatasetRepository):
    """Keep the original source separate from its profile."""

    prefix, schema, model = "datasets", StoredDataset, Dataset

    async def add(self, dataset: Dataset) -> Dataset:
        """Publish metadata only after the validated file is stored."""
        path = Path(dataset.storage_location)
        dataset.id = uuid4()
        dataset.storage_location = f"sources/{dataset.id}"
        try:
            await blob.put_blob(dataset.storage_location, path.read_bytes(), access="private")
            return await self.save(dataset)
        finally:
            path.unlink(missing_ok=True)

    @asynccontextmanager
    async def source(self, dataset: Dataset) -> AsyncIterator[Path]:
        """Materialize a validated file in a fresh request directory, then discard it."""
        if dataset.file_format not in {"csv", "xlsx", "xls"} or not 0 < dataset.file_size <= 4_000_000:
            raise ValueError("Invalid source metadata.")
        record = await blob.get_blob(f"sources/{dataset.id}", access="private")
        if len(record.body) != dataset.file_size:
            raise ValueError("Source size mismatch. Please upload again.")
        with TemporaryDirectory() as directory:
            path = Path(directory) / f"input.{dataset.file_format}"
            path.write_bytes(record.body)
            yield path


class BlobInvestigations(Records[Investigation], InvestigationRepository):
    """Read and write private investigation records."""

    prefix, schema, model = "investigations", StoredRun, Investigation

    async def add(self, item: Investigation) -> Investigation:
        """Save the full verified investigation."""
        item.id = uuid4()
        return await self.save(item)

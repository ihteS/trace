"""Dataset API contracts."""

from datetime import datetime
from decimal import Decimal
from typing import Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict


class ColumnProfile(BaseModel):
    """Counts and decimal statistics for one column."""

    name: str
    dtype: Literal["number", "text", "empty"]
    missing: int
    minimum: Decimal | None = None
    maximum: Decimal | None = None
    mean: Decimal | None = None
    total: Decimal | None = None


class ProfileMetadata(BaseModel):
    """Numerical evidence stored with an uploaded dataset."""

    row_count: int
    columns: list[ColumnProfile]
    sha256: str | None = None


class DatasetRead(BaseModel):
    """Public dataset metadata."""

    model_config = ConfigDict(from_attributes=True)
    id: UUID
    original_filename: str
    file_format: str
    file_size: int
    row_count: int | None
    column_count: int | None
    profiling_status: str
    created_at: datetime


class DatasetList(BaseModel):
    """Dataset collection."""

    items: list[DatasetRead]


class DatasetProfile(BaseModel):
    """Profile status and discovered schema."""

    dataset_id: UUID
    status: str
    schema_metadata: ProfileMetadata | None = None
    row_count: int | None = None
    column_count: int | None = None

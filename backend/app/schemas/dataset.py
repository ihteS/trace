"""Dataset API contracts."""
from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field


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
    schema_metadata: dict = Field(default_factory=dict)
    row_count: int | None = None
    column_count: int | None = None

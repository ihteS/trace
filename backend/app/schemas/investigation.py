"""Investigation API contracts."""
from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field


class InvestigationCreate(BaseModel):
    """Start a dataset investigation."""
    dataset_id: UUID
    question: str = Field(min_length=1, max_length=4000)

class InvestigationRead(BaseModel):
    """Investigation metadata."""
    model_config = ConfigDict(from_attributes=True)
    id: UUID
    dataset_id: UUID
    user_query: str
    status: str
    created_at: datetime

class InvestigationResults(BaseModel):
    """Real persisted results only; empty until workflow runs."""
    investigation_id: UUID
    status: str
    generated_sql: str | None = None
    findings: list[dict] = Field(default_factory=list)
    evidence: list[dict] = Field(default_factory=list)
    visualizations: list[dict] = Field(default_factory=list)

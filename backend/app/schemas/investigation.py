"""Investigation API contracts."""

from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, model_validator

from app.schemas.analytics import AnalysisTrace, Chart, Evidence, Finding


class InvestigationCreate(BaseModel):
    """Start a dataset investigation."""

    model_config = ConfigDict(extra="forbid")
    dataset_id: UUID
    parent_id: UUID | None = None
    question: str = Field(min_length=1, max_length=4000)


class InvestigationRead(BaseModel):
    """Investigation metadata."""

    model_config = ConfigDict(from_attributes=True)
    id: UUID
    parent_id: UUID | None = None
    dataset_id: UUID
    user_query: str
    status: str
    created_at: datetime


class InvestigationList(BaseModel):
    """Saved investigations in descending creation order."""

    items: list[InvestigationRead]


class InvestigationResults(BaseModel):
    """Real persisted results only; empty until workflow runs."""

    investigation_id: UUID
    status: str
    generated_sql: str | None = None
    reply_model: str | None = None
    follow_up: str | None = None
    analysis: AnalysisTrace | None = None
    findings: list[Finding] = Field(default_factory=list)
    evidence: list[Evidence] = Field(default_factory=list)
    visualizations: list[Chart] = Field(default_factory=list)

    @model_validator(mode="after")
    def check_references(self) -> "InvestigationResults":
        """Never return a finding with missing evidence."""
        ids = {item.id for item in self.evidence}
        if len(ids) != len(self.evidence):
            raise ValueError("Duplicate evidence identifier")
        if any(not ids.issuperset(chart.evidence_ids) for chart in self.visualizations):
            raise ValueError("Missing evidence for chart")
        if any(not ids.issuperset(finding.evidence_ids) for finding in self.findings):
            raise ValueError("Missing evidence for finding")
        return self


class ConversationTurn(InvestigationRead):
    """A question and verified answers with links back to their source investigation."""

    findings: list[Finding]


class Conversation(BaseModel):
    """A chronological window ending at the requested turn and its complete evidence."""

    turns: list[ConversationTurn] = Field(min_length=1)
    results: InvestigationResults

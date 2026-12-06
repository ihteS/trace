"""Typed analytical outputs for future workflow nodes."""
from pydantic import BaseModel, Field


class Evidence(BaseModel):
    """Numerical source and method supporting a finding."""
    source: str
    metric: str
    value: float | str

class Finding(BaseModel):
    """Claim with evidence references; never synthesize without verification."""
    claim: str
    evidence_ids: list[str] = Field(default_factory=list)

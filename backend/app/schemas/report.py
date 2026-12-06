"""Report API contracts."""
from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict


class ReportRead(BaseModel):
    """Report metadata; download endpoint is future work."""
    model_config = ConfigDict(from_attributes=True)
    id: UUID
    investigation_id: UUID
    report_format: str
    status: str
    created_at: datetime

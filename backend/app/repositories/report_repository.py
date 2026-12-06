"""Report persistence operations."""
from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from app.models.report import Report


class ReportRepository:
    """Retrieve generated report metadata."""
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def get(self, item_id: UUID) -> Report | None:
        return await self.session.get(Report, item_id)

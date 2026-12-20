"""Investigation persistence operations."""
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.investigation import Investigation


class InvestigationRepository:
    """Store and retrieve investigation state."""
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def add(self, item: Investigation) -> Investigation:
        self.session.add(item)
        await self.session.commit()
        await self.session.refresh(item)
        return item

    async def get(self, item_id: UUID) -> Investigation | None:
        return await self.session.get(Investigation, item_id)

    async def list(self) -> list[Investigation]:
        """Return saved runs with the most recent first."""
        result = await self.session.scalars(select(Investigation).order_by(Investigation.created_at.desc()))
        return list(result)

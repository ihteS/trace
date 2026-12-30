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
        """Look up one persisted turn."""
        return await self.session.get(Investigation, item_id)

    async def lineage(self, item_id: UUID, limit: int = 16) -> list[Investigation]:
        """Follow immutable parents within the same dataset in either storage backend."""
        turns: list[Investigation] = []
        item = await self.get(item_id)
        while item and len(turns) < limit:
            if turns and item.dataset_id != turns[0].dataset_id:
                break
            turns.append(item)
            if not item.parent_id or len(turns) == limit:
                break
            item = await self.get(item.parent_id)
        return turns[::-1]

    async def list(self) -> list[Investigation]:
        """Return saved runs with the most recent first."""
        result = await self.session.scalars(select(Investigation).order_by(Investigation.created_at.desc()))
        return list(result)

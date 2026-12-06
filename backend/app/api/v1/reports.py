"""Report HTTP endpoints."""
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.session import get_session
from app.repositories.report_repository import ReportRepository
from app.schemas.report import ReportRead

router = APIRouter(prefix="/reports", tags=["reports"])

@router.get("/{report_id}", response_model=ReportRead)
async def get_report(report_id: UUID, session: AsyncSession = Depends(get_session)) -> ReportRead:
    """Read report metadata; file download is future work."""
    item = await ReportRepository(session).get(report_id)
    if item is None:
        raise HTTPException(status_code=404, detail="Report not found")
    return ReportRead.model_validate(item)

"""Report generation boundary."""
from app.core.exceptions import NotReadyError


class ReportService:
    """Future report generation from verified findings."""
    async def generate(self) -> None:
        raise NotReadyError("Report generation is not implemented")

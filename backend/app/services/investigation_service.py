"""Investigation application operations."""
from app.core.exceptions import NotReadyError
from app.models.investigation import Investigation
from app.repositories.investigation_repository import InvestigationRepository
from app.schemas.investigation import InvestigationCreate


class InvestigationService:
    """Persist requests without claiming an investigation ran."""
    def __init__(self, repository: InvestigationRepository) -> None:
        self.repository = repository

    async def create(self, request: InvestigationCreate) -> Investigation:
        raise NotReadyError("Investigation queue and workflow are not implemented")

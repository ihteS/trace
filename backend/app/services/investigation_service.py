"""Investigation application operations."""

from pathlib import Path
from uuid import UUID

from app.agents.visualization_agent import charts_for
from app.core.config import get_settings
from app.models.investigation import Investigation
from app.repositories.dataset_repository import DatasetRepository
from app.repositories.investigation_repository import InvestigationRepository
from app.schemas.analytics import AnalysisTrace
from app.schemas.dataset import ProfileMetadata
from app.schemas.investigation import InvestigationCreate, InvestigationResults
from app.workflows.investigation_graph import investigation_graph


class InvestigationService:
    """Run supported questions and save the answer together with its evidence."""

    def __init__(self, repository: InvestigationRepository, datasets: DatasetRepository) -> None:
        self.repository = repository
        self.datasets = datasets

    async def list(self) -> list[Investigation]:
        """Read investigation history, newest first."""
        return await self.repository.list()

    async def results(self, investigation_id: UUID) -> InvestigationResults | None:
        """Load persisted evidence, deriving chart references for pre-chart investigations."""
        item = await self.repository.get(investigation_id)
        if item is None:
            return None
        saved = item.workflow_state
        result = InvestigationResults(
            investigation_id=item.id,
            status=item.status,
            findings=item.findings,
            analysis=saved.get("analysis"),
            visualizations=saved.get("visualizations", []),
            evidence=saved.get("evidence", []),
        )
        if result.analysis and "visualizations" not in saved:
            plan = result.analysis.plan
            result.visualizations = charts_for(result.evidence, plan.group is not None, bool(plan.filters))
        return result

    async def create(self, request: InvestigationCreate) -> Investigation:
        """Plan locally and persist only a measured and verified result."""
        dataset = await self.datasets.get(request.dataset_id)
        if dataset is None:
            raise LookupError("Dataset not found")
        if dataset.profiling_status != "complete":
            raise ValueError("Upload this dataset again to create a profile.")
        path = Path(dataset.storage_location).resolve()
        if path.parent != Path(get_settings().upload_dir).resolve() or path.suffix != "." + dataset.file_format:
            raise ValueError("The source is outside the upload directory. Upload it again.")
        profile = ProfileMetadata.model_validate(dataset.schema_metadata)
        result = await investigation_graph.ainvoke(
            {
                "path": path,
                "question": request.question,
                "filename": dataset.original_filename,
                "profile": profile,
            }
        )
        trace = AnalysisTrace(
            plan=result["plan"],
            sha256=result["sha256"],
            dataset_rows=profile.row_count,
            matched_rows=result["matched_rows"],
            group_count=result["group_count"],
        )
        return await self.repository.add(
            Investigation(
                dataset_id=dataset.id,
                user_query=request.question.strip(),
                status="complete",
                findings=[finding.model_dump(mode="json") for finding in result["answers"]],
                workflow_state={
                    "evidence": [e.model_dump(mode="json") for e in result["measurements"]],
                    "analysis": trace.model_dump(mode="json"),
                    "visualizations": [chart.model_dump(mode="json") for chart in result["visualizations"]],
                },
                execution_metadata={"method": "records_v3", "planner": trace.plan.planner},
            )
        )

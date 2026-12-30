"""Investigation application operations."""

from uuid import UUID

from app.agents.state import InvestigationState
from app.agents.visualization_agent import charts_for
from app.models.investigation import Investigation
from app.repositories.dataset_repository import DatasetRepository
from app.repositories.investigation_repository import InvestigationRepository
from app.schemas.analytics import AnalysisTrace
from app.schemas.dataset import ProfileMetadata
from app.schemas.investigation import Conversation, ConversationTurn, InvestigationCreate, InvestigationResults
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
        return self._results(item) if item else None

    @staticmethod
    def _results(item: Investigation) -> InvestigationResults:
        saved = item.workflow_state
        result = InvestigationResults(
            investigation_id=item.id,
            status=item.status,
            findings=item.findings,
            reply_model=item.execution_metadata.get("reply_model"),
            follow_up=saved.get("follow_up"),
            analysis=saved.get("analysis"),
            visualizations=saved.get("visualizations", []),
            evidence=saved.get("evidence", []),
        )
        if result.analysis and "visualizations" not in saved:
            plan = result.analysis.plan
            result.visualizations = charts_for(result.evidence, plan.group is not None, bool(plan.filters))
        return result

    async def conversation(self, investigation_id: UUID) -> Conversation | None:
        """Validate each turn's evidence before returning the conversation."""
        items = await self.repository.lineage(investigation_id)
        if not items:
            return None
        turns = []
        for item in items:
            results = self._results(item)
            turns.append(ConversationTurn.model_validate(item))
        return Conversation(turns=turns, results=results)

    async def create(self, request: InvestigationCreate) -> Investigation:
        """Plan locally and persist only a measured and verified result."""
        dataset = await self.datasets.get(request.dataset_id)
        if dataset is None:
            raise LookupError("Dataset not found")
        if dataset.profiling_status != "complete":
            raise ValueError("Upload this dataset again to create a profile.")
        profile = ProfileMetadata.model_validate(dataset.schema_metadata)
        context: InvestigationState = {}
        if request.parent_id:
            parent = await self.repository.get(request.parent_id)
            if not parent or parent.dataset_id != dataset.id:
                raise LookupError("Previous investigation not found for this dataset")
            previous = self._results(parent)
            if parent.status != "complete" or not previous.analysis or not previous.evidence:
                raise ValueError("This answer has no reusable calculation. Start a new investigation.")
            context["previous"] = previous.analysis.plan
            context["previous_groups"] = [e.group_value for e in previous.evidence if e.group_value]
            if profile.sha256 and previous.analysis.sha256 != profile.sha256:
                raise ValueError("The dataset changed. Start a new investigation.")
            profile = profile.model_copy(update={"sha256": previous.analysis.sha256})
        async with self.datasets.source(dataset) as path:
            result = await investigation_graph.ainvoke(
                {
                    **context,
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
                parent_id=request.parent_id,
                user_query=request.question.strip(),
                status="complete",
                findings=[finding.model_dump(mode="json") for finding in result["answers"]],
                workflow_state={
                    "follow_up": result.get("follow_up"),
                    "evidence": [e.model_dump(mode="json") for e in result["measurements"]],
                    "analysis": trace.model_dump(mode="json"),
                    "visualizations": [chart.model_dump(mode="json") for chart in result["visualizations"]],
                },
                execution_metadata={
                    "method": "records_v3", "planner": trace.plan.planner, "reply_model": result.get("reply_model")
                },
            )
        )

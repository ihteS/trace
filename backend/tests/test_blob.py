"""Verify private hosted persistence without using production credentials."""

from types import SimpleNamespace
from uuid import uuid4

import pytest

from app.models.dataset import Dataset
from app.models.investigation import Investigation

pytest.importorskip("vercel.blob")


async def test_hosted_records_survive_fresh_repositories(tmp_path, monkeypatch):
    from app.repositories.blob import BlobDatasets, BlobInvestigations, blob

    store = {}

    async def put(name, body, *, access, **kwargs):
        assert access == "private" and name not in store
        store[name] = body

    async def get(name, *, access):
        assert access == "private"
        if name not in store:
            raise blob.BlobNotFoundError()
        return SimpleNamespace(body=store[name])

    async def query(*, prefix):
        for name in store:
            if name.startswith(prefix):
                yield SimpleNamespace(pathname=name)

    monkeypatch.setattr(blob, "put_blob", put)
    monkeypatch.setattr(blob, "get_blob", get)
    monkeypatch.setattr(blob, "query_blobs", query)
    content = b"Sales\n12\n"
    path = tmp_path / "upload.csv"
    path.write_bytes(content)
    dataset = await BlobDatasets().add(Dataset(
        storage_location=str(path), original_filename="sales.csv", file_format="csv",
        file_size=len(content), column_count=1, row_count=1, profiling_status="complete",
        schema_metadata={"row_count": 1},
    ))
    assert not path.exists()
    assert await BlobDatasets().get(uuid4()) is None
    saved, = await BlobDatasets().list()
    assert saved.id == dataset.id
    with pytest.raises(ValueError, match="interrupted"):
        async with BlobDatasets().source(saved) as source:
            assert source.read_bytes() == content
            raise ValueError("interrupted")
    assert not source.exists()
    run = await BlobInvestigations().add(Investigation(
        dataset_id=dataset.id, user_query="Total Sales", status="complete",
        findings=[], workflow_state={"evidence": [{"value": "12"}]}, execution_metadata={},
    ))
    retrieved = await BlobInvestigations().get(run.id)
    assert retrieved.workflow_state == run.workflow_state
    assert retrieved.dataset_id == saved.id
    reply = await BlobInvestigations().add(Investigation(
        dataset_id=dataset.id, parent_id=run.id, user_query="And the average?", status="complete",
        findings=[], workflow_state={}, execution_metadata={},
    ))
    reopened = await BlobInvestigations().lineage(reply.id)
    assert [turn.id for turn in reopened] == [run.id, reply.id]
    assert reopened[0].parent_id is None
    assert reopened[1].parent_id == run.id

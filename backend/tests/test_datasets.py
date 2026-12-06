"""Dataset request validation tests."""
import pytest


@pytest.mark.asyncio
async def test_upload_requires_file(client):
    response = await client.post("/api/v1/datasets/upload")
    assert response.status_code == 422

@pytest.mark.asyncio
async def test_dataset_id_must_be_uuid(client):
    response = await client.get("/api/v1/datasets/not-a-uuid")
    assert response.status_code == 422

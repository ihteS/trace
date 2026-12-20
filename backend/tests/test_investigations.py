"""Exercise the upload-to-evidence path with isolated async persistence."""

from io import BytesIO
from uuid import uuid4

import pytest
from openpyxl import Workbook
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine

from app.agents.state import Proposal
from app.core.config import get_settings
from app.db.init_db import Base
from app.db.session import get_session
from app.llm import provider
from app.main import app
from app.schemas.investigation import InvestigationResults

BASE = "/api/v1"


@pytest.fixture(autouse=True)
async def workspace(tmp_path, monkeypatch):
    """Keep uploads and metadata outside the user's workspace."""
    engine = create_async_engine("sqlite+aiosqlite://")
    async with engine.begin() as connection:
        await connection.run_sync(Base.metadata.create_all)
    sessions = async_sessionmaker(engine, expire_on_commit=False)

    async def session():
        async with sessions() as db:
            yield db

    monkeypatch.setitem(app.dependency_overrides, get_session, session)
    monkeypatch.setattr(get_settings(), "upload_dir", str(tmp_path))
    yield
    await engine.dispose()


@pytest.mark.parametrize("extension", ["csv", "xlsx"])
async def test_round_trip(client, extension):
    data = b"city,Total sales\nA,2.1\nB,\nC,4.5\n"
    if extension == "xlsx":
        book = Workbook()
        book.active.append(["city", "Total sales"])
        for row in [["A", 2.1], ["B", None], ["C", 4.5]]:
            book.active.append(row)
        output = BytesIO()
        book.save(output)
        data = output.getvalue()
    uploaded = await client.post(f"{BASE}/datasets/upload", files={"file": (f"sample.{extension}", data)})
    assert uploaded.status_code == 201, uploaded.text
    dataset_id = uploaded.json()["id"]
    profile = (await client.get(f"{BASE}/datasets/{dataset_id}/profile")).json()
    assert profile["status"] == "complete"
    assert profile["row_count"] == 3
    assert profile["schema_metadata"]["columns"][1]["missing"] == 1
    for question, expected in [
        ("What is the average of total sales?", "3.3"),
        ("Sum of Total sales", "6.6"),
        ("Missing in Total sales", "1"),
        ("Count of Total sales", "2"),
        ("How many rows?", "3"),
        ("How many columns?", "2"),
        ("Minimum Total sales", "2.1"),
        ("Max Total sales", "4.5"),
    ]:
        created = await client.post(f"{BASE}/investigations", json={"dataset_id": dataset_id, "question": question})
        assert created.status_code == 201, created.text
        endpoint = f"{BASE}/investigations/{created.json()['id']}"
        assert (await client.get(endpoint)).json() == created.json()
        result = (await client.get(f"{endpoint}/results")).json()
        assert result["evidence"][0]["value"] == expected
        assert result["findings"][0]["evidence_ids"] == [result["evidence"][0]["id"]]
    assert len((await client.get(f"{BASE}/investigations")).json()["items"]) == 8


async def _comparison(client, question):
    source = (
        b"Region,Product,Sales,Profit,Status,Date\n"
        b"East,A,10,3,Paid,2025-01-01\n"
        b"East,B,30,-1,Paid,2025-01-02\n"
        b"West,A,18,7,Paid,2025-01-03\n"
        b"West,B,90,80,Returned,2025-02-01\n"
        b"North,A,5,,Paid,2025-02-02\n"
    )
    uploaded = await client.post(f"{BASE}/datasets/upload", files={"file": ("orders.csv", source)})
    created = await _ask(client, uploaded.json()["id"], question)
    assert created.status_code == 201, created.text
    url = f"{BASE}/investigations/{created.json()['id']}/results"
    results = (await client.get(url)).json()
    assert results == (await client.get(url)).json()
    return results


async def test_aligned_rankings_with_different_winners(client):
    results = await _comparison(
        client, "Compare total sales and average profit by region where status is paid and sales >= 10"
    )
    assert results["analysis"]["matched_rows"] == 3
    assert [(e["group_value"], e["value"]) for e in results["evidence"]] == [
        ("East", "40"),
        ("West", "18"),
        ("East", "1"),
        ("West", "7"),
    ]
    assert "East" in results["findings"][0]["claim"]
    assert "West" in results["findings"][1]["claim"]
    assert results["visualizations"] == [
        {"kind": "groups", "evidence_ids": ["E1", "E2"]},
        {"kind": "groups", "evidence_ids": ["E3", "E4"]},
    ]


@pytest.mark.parametrize(
    "question,values,kind",
    [
        ("Compare average and median sales where sales between 10 and 30", ["19.3333333333333", "18"], "comparison"),
        ("Show total sales vs profit where region is East or region is North", ["45", "2"], "comparison"),
        ("How many rows have sales > 10 and profit < 8?", ["2"], "coverage"),
        ("How many sales are over 5 and less than 20?", ["2"], "coverage"),
        ("Count rows where Date between 2025-01-02 and 2025-02-01", ["3"], "coverage"),
        ("Compare sales and profit in East vs West by region", ["108", "40", "87", "2"], "groups"),
        ("Count rows where date >= 2025-01-02 and date before 2025-02-01", ["2"], "coverage"),
        ("What are the top 2 regions by sales and profit where status = paid?", ["40", "18", "2", "7"], "groups"),
        ("Plot total sales and mean profit by region where status is paid", ["40", "18", "5", "1", "7"], "groups"),
        (
            "Average sales, minimum profit and row count for status is paid and product is B",
            ["30", "-1", "1"],
            "comparison",
        ),
        ("For status is paid and sales < 20, compare sales and profit", ["33", "10"], "comparison"),
    ],
)
async def test_comparisons(client, question, values, kind):
    result = await _comparison(client, question)
    assert [e["value"] for e in result["evidence"]] == values
    assert result["visualizations"][0]["kind"] == kind
    assert {i for chart in result["visualizations"] for i in chart["evidence_ids"]} == {
        e["id"] for e in result["evidence"]
    }


@pytest.mark.parametrize(
    "question",
    [
        "Sales where Region is East and Product is A or Product is B",
        "Total sales where Region is East and Unknown = West",
        "Sales where Sales above 10 and Sales below 5",
        "Compare total sales and average region",
        "Sales where Sales > 5 and Sales > bananas",
        "Average, sum, max, min and median sales",
        "Sales where Region = East and Region = West",
        "Sales where Sales between 5 and 40 or Product is X",
    ],
)
async def test_invalid_compound_questions_are_not_saved(client, question):
    result = await _ask(client, await _sales(client), question)
    assert result.status_code == 422, result.text
    assert not (await client.get(f"{BASE}/investigations")).json()["items"]


def test_unreferenced_chart_rejected():
    with pytest.raises(ValueError, match="Missing evidence for chart"):
        InvestigationResults(
            investigation_id=uuid4(),
            status="complete",
            visualizations=[{"kind": "groups", "evidence_ids": ["missing"]}],
        )


@pytest.mark.parametrize(
    "name,data",
    [
        ("x.csv", b""),
        ("x.csv", b"x\n"),
        ("x.csv", b"x,X\n1,2"),
        ("x.csv", b"x\n\x00a"),
        ("x.csv", b"a,b\n1"),
        ("x.exe", b"123"),
        ("x.xlsx", b"abc"),
        ("x.xls", b"123"),
    ],
)
async def test_bad_upload(client, tmp_path, name, data):
    response = await client.post(f"{BASE}/datasets/upload", files={"file": (name, data)})
    assert response.status_code == 400
    assert not list(tmp_path.iterdir())
    assert not (await client.get(f"{BASE}/datasets")).json()["items"]


async def test_file_limit(client, tmp_path, monkeypatch):
    monkeypatch.setattr(get_settings(), "max_upload_bytes", 3)
    response = await client.post(f"{BASE}/datasets/upload", files={"file": ("x.csv", b"x\n12")})
    assert response.status_code == 400
    assert not list(tmp_path.iterdir())


async def test_unsupported_questions_create_no_findings(client):
    upload = await client.post(f"{BASE}/datasets/upload", files={"file": ("x.csv", b"city\nLondon")})
    for question in ["average city", "sum population", "count city where city=London or city=", "predict sales"]:
        body = {"dataset_id": upload.json()["id"], "question": question}
        assert (await client.post(f"{BASE}/investigations", json=body)).status_code == 422
    body = {"dataset_id": str(uuid4()), "question": "How many rows?"}
    assert (await client.post(f"{BASE}/investigations", json=body)).status_code == 404
    assert not (await client.get(f"{BASE}/investigations")).json()["items"]


def test_orphan_claim_rejected():
    with pytest.raises(ValueError, match="Missing evidence"):
        InvestigationResults(
            investigation_id=uuid4(), status="complete", findings=[{"claim": "Unsupported", "evidence_ids": ["E1"]}]
        )


async def _sales(client):
    source = b"Region,Product,Sales\nEast,A,10\nWest,B,14\nEast,C,12\nWest,A,\n"
    uploaded = await client.post(f"{BASE}/datasets/upload", files={"file": ("sales.csv", source)})
    return uploaded.json()["id"]


async def _ask(client, dataset_id, question):
    return await client.post(f"{BASE}/investigations", json={"dataset_id": dataset_id, "question": question})


@pytest.mark.parametrize(
    "question,proposal,expected,matched",
    [
        ("Which region has the most sales?", ("rows", "Sales", "Region", "", "", ""), ["22", "14"], 4),
        ("How much did we sell in West?", ("sum", "Sales", "", "Region", "eq", "West"), ["14"], 2),
        ("How many sales are over 10?", ("rows", "Sales", "", "", "gt", "10"), ["2"], 2),
        ("How many orders have more than 10 sales?", ("rows", "", "Sales", "Sales", "gt", "10"), ["2"], 2),
        ("How many sales are at least 12?", ("rows", "Sales", "Sales", "", "ge", "12"), ["2"], 2),
        ("How many different products are there?", ("unique", "Product", "", "", "", ""), ["3"], 4),
        ("Average sales by region", ("mean", "Sales", "Region", "", "", ""), ["14", "11"], 4),
        ("Bottom 1 region by sales", ("sum", "Sales", "Region", "", "", ""), ["14"], 4),
        ("Which product appears most often?", ("count", "Product", "Product", "", "", ""), ["2", "1", "1"], 4),
        ("What is the typical sales value?", ("sum", "Sales", "", "", "", ""), ["12"], 4),
    ],
)
async def test_grounded_answer(client, monkeypatch, question, proposal, expected, matched):
    candidate = Proposal(**dict(zip(Proposal.model_fields, proposal, strict=True)))
    monkeypatch.setattr(provider, "propose", lambda *_: candidate)
    created = await _ask(client, await _sales(client), question)
    assert created.status_code == 201, created.text
    results = (await client.get(f"{BASE}/investigations/{created.json()['id']}/results")).json()
    assert results["analysis"]["matched_rows"] == matched
    assert results["analysis"]["plan"]["planner"] == provider.MODEL_ID
    assert [entry["value"] for entry in results["evidence"]] == expected
    assert results["findings"][0]["evidence_ids"] == [e["id"] for e in results["evidence"]]
    assert all(entry["record_numbers"] for entry in results["evidence"])


async def test_fail_closed(client, monkeypatch, tmp_path):
    dataset_id = await _sales(client)
    proposal = Proposal(metric="sum", column="Sales", group="", filter_column="", operator="", value="")
    monkeypatch.setattr(provider, "propose", lambda *_: proposal)
    for question in ("How much profit?", "How much did we sell in West?", "How much sales where City is Paris?"):
        assert (await _ask(client, dataset_id, question)).status_code == 422
    proposal.filter_column = "Region"
    proposal.value = "North"
    assert (await _ask(client, dataset_id, "How much did we sell in North?")).status_code == 422
    proposal.column = "invented"
    assert (await _ask(client, dataset_id, "Show sales totals")).status_code == 422
    next(tmp_path.glob("*.csv")).write_bytes(b"Region,Product,Sales\nEast,A,99\n")
    assert (await _ask(client, dataset_id, "Sum of Sales")).status_code == 422
    assert not (await client.get(f"{BASE}/investigations")).json()["items"]


async def test_model_unavailable(client, monkeypatch):
    def unavailable(*_):
        raise provider.ModelUnavailable("Offline")

    monkeypatch.setattr(provider, "propose", unavailable)
    dataset_id = await _sales(client)
    assert (await _ask(client, dataset_id, "Which region has the most sales?")).status_code == 503
    assert (await _ask(client, dataset_id, "Average of Sales")).status_code == 201


async def test_inferred_filter_preserves_other_conditions(client, monkeypatch):
    region = Proposal(metric="rows", column="", group="", filter_column="Region", operator="eq", value="West")
    monkeypatch.setattr(provider, "propose", lambda *_: region)
    results = await _comparison(client, "Compare sales and profit in the West where status is paid and sales > 10")
    assert [e["value"] for e in results["evidence"]] == ["18", "7"]
    assert results["analysis"]["plan"]["planner"] == provider.MODEL_ID
    assert len(results["analysis"]["plan"]["filters"]) == 3


@pytest.mark.skipif(not provider.WEIGHTS.exists(), reason="Optional local AI weights are not installed")
async def test_local_language_model(client):
    pytest.importorskip("llama_cpp")
    dataset_id = await _sales(client)
    for question, expected in [
        ("Which region has the highest total sales?", "22"),
        ("How many sales were above 10?", "2"),
        ("How much did we sell in the West?", "14"),
    ]:
        run = await _ask(client, dataset_id, question)
        assert run.status_code == 201, run.text
        result = (await client.get(f"{BASE}/investigations/{run.json()['id']}/results")).json()
        assert result["analysis"]["plan"]["planner"] == provider.MODEL_ID
        assert result["evidence"][0]["value"] == expected

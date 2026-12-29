"""Hosted model safeguards and structured shortcuts."""

import hashlib

import httpx
import pytest

from app.agents.question_agent import run
from app.agents.state import Proposal
from app.core.config import get_settings
from app.llm import hosted_model, provider
from app.schemas.dataset import ColumnProfile, ProfileMetadata


@pytest.mark.parametrize(
    ("question", "metric"),
    [
        ("Which Region has the highest total Sales?", "sum"),
        ("How many distinct values are in Region?", "unique"),
        ("What is the median value of Sales?", "median"),
        ("Compare total Sales and average Sales by Region where Sales > 5 and Sales < 50", "sum"),
    ],
)
def test_hosted_shortcuts(monkeypatch, question, metric):
    monkeypatch.setattr(get_settings(), "llm_provider", "hosted-cpu")
    monkeypatch.setattr(provider, "_load", lambda: pytest.fail("Unnecessary model call"))
    profile = ProfileMetadata(row_count=2, columns=[
        ColumnProfile(name="Region", dtype="text", missing=0),
        ColumnProfile(name="Sales", dtype="number", missing=0),
    ])
    plan = run({"profile": profile, "question": question})["plan"]
    assert plan.metric == metric
    assert plan.planner == "Structured"
    assert provider.model_id() == "Qwen2.5-0.5B-Instruct"


def test_implicit_category_needs_one_possible_field(monkeypatch):
    monkeypatch.setattr(get_settings(), "llm_provider", "hosted-cpu")
    proposed = Proposal(metric="sum", column="Sales", group="", filter_column="", operator="", value="")
    monkeypatch.setattr(provider, "propose", lambda *_: proposed)
    profile = ProfileMetadata(row_count=2, columns=[
        ColumnProfile(name="Region", dtype="text", missing=0),
        ColumnProfile(name="Sales", dtype="number", missing=0),
    ])
    query = {"profile": profile, "question": "How much did we sell in West?"}
    plan = run(query)["plan"]
    assert plan.filters[0].column == "Region" and plan.filters[0].value == "West"
    assert run({**query, "question": "How much did we sell in total?"})["plan"].filters == []
    profile.columns.append(ColumnProfile(name="District", dtype="text", missing=0))
    with pytest.raises(ValueError, match="category column"):
        run(query)


def test_hosted_weights_integrity(monkeypatch, tmp_path):
    from contextlib import contextmanager

    payload = b"test"
    monkeypatch.setattr(hosted_model, "gettempdir", lambda: str(tmp_path))
    monkeypatch.setattr(hosted_model, "SIZE", len(payload))
    monkeypatch.setattr(hosted_model, "SHA256", hashlib.sha256(payload).hexdigest())

    @contextmanager
    def stream(method, url, **kwargs):
        yield httpx.Response(200, request=httpx.Request(method, url), content=payload)

    monkeypatch.setattr(httpx, "stream", stream)
    assert hosted_model.weights().read_bytes() == payload
    hosted_model.weights().unlink()
    payload = b"fake"
    with pytest.raises(ValueError, match="integrity"):
        hosted_model.weights()
    assert not list(tmp_path.iterdir())

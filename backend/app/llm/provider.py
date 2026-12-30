"""Local CPU inference. The model can select operations, never execute them."""

import atexit
import json
from functools import lru_cache
from pathlib import Path
from threading import Lock
from typing import get_args

from pydantic import ValidationError

from app.agents.state import Proposal, ReplyDraft
from app.core.config import get_settings
from app.llm import hosted_model
from app.llm.prompts import REPLY, SYSTEM
from app.schemas.analytics import Metric, Operator
from app.schemas.dataset import ProfileMetadata

WEIGHTS = Path(__file__).resolve().parents[3] / "storage/models/qwen2.5-1.5b-instruct-q4_k_m.gguf"
MODEL_ID = "Qwen2.5-1.5B-Instruct"
_lock = Lock()


def model_id() -> str:
    """Record the actual planner in each saved investigation."""
    return hosted_model.MODEL_ID if get_settings().llm_provider == "hosted-cpu" else MODEL_ID


class ModelUnavailable(Exception):
    """The local language engine is unavailable or busy."""


@lru_cache(maxsize=1)
def _load():
    hosted = get_settings().llm_provider == "hosted-cpu"
    if not hosted and not WEIGHTS.is_file():
        raise ModelUnavailable("Local AI weights are missing. Run scripts/download_model.py and retry.")
    try:
        from llama_cpp import Llama

        model = Llama(
            model_path=str(hosted_model.weights() if hosted else WEIGHTS),
            chat_format="chatml",
            verbose=False,
            n_ctx=3072,
            n_threads=1 if hosted else 6,
            n_batch=512,
            seed=42,
        )
        atexit.register(model.close)
        return model
    except Exception as exc:
        if hosted:
            print("TRACE hosted model load failed", type(exc).__name__, str(exc)[:100].split("https:")[0])
            raise ModelUnavailable("Hosted AI is unavailable. Try a suggested comparison or a direct total.") from exc
        raise ModelUnavailable("Could not load the local AI engine. Check the local AI setup.") from exc


def _schema(names: list[str]) -> dict:
    column = {"type": "string", "enum": ["", *names]}
    fields = {
        "metric": {"type": "string", "enum": [*get_args(Metric), "unsupported"]},
        "column": column,
        "group": column,
        "filter_column": column,
        "operator": {"type": "string", "enum": ["", *get_args(Operator)]},
        "value": {"type": "string"},
    }
    return {"type": "object", "properties": fields, "required": list(fields), "additionalProperties": False}


def propose(profile: ProfileMetadata, question: str) -> Proposal:
    """Constrain the local model to one short typed plan using only headers and types."""
    columns = {column.name: column.dtype for column in profile.columns}
    prompt = json.dumps({"columns": columns, "question": question}, ensure_ascii=False)
    if not _lock.acquire(timeout=20):
        raise ModelUnavailable("The model is busy. Try again shortly.")
    try:
        model = _load()
        if len(model.tokenize(prompt.encode())) > 2200:
            raise ValueError("This question and its column names exceed the model context. Use fewer columns.")
        response = model.create_chat_completion(
            messages=[{"role": "system", "content": SYSTEM}, {"role": "user", "content": prompt}],
            temperature=0,
            max_tokens=180,
            response_format={"type": "json_object", "schema": _schema(list(columns))},
        )
        return Proposal.model_validate_json(response["choices"][0]["message"]["content"])
    except ValidationError as exc:
        raise ValueError("I couldn't interpret this question. Try naming a measure and a column.") from exc
    except (RuntimeError, OSError) as exc:
        raise ModelUnavailable("Inference failed. Try again or use a simple profile question.") from exc
    finally:
        _lock.release()


def compose(question: str, details: list[str], suggestions: list[str]) -> ReplyDraft:
    """Generate a supporting sentence and next question using only approved language."""
    if not _lock.acquire(timeout=1):
        raise ModelUnavailable("Reply model is busy.")
    try:
        model = _load()
        choices = {"detail": details, "suggestion": suggestions}
        schema = {
            "type": "object",
            "properties": {k: {"type": "string", "enum": v} for k, v in choices.items()},
            "required": list(choices),
            "additionalProperties": False,
        }
        prompt = json.dumps({"question": question, **choices}, ensure_ascii=False)
        if len(model.tokenize(prompt.encode())) > 2200:
            raise ValueError("Reply context too long.")
        response = model.create_chat_completion(
            messages=[{"role": "system", "content": REPLY}, {"role": "user", "content": prompt}],
            temperature=0,
            max_tokens=100,
            response_format={"type": "json_object", "schema": schema},
        )
        return ReplyDraft.model_validate_json(response["choices"][0]["message"]["content"])
    except (RuntimeError, OSError, LookupError, TypeError) as exc:
        raise ModelUnavailable("Could not generate a supporting sentence.") from exc
    finally:
        _lock.release()

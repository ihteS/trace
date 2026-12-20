"""Local CPU inference. The model can select operations, never execute them."""

import atexit
import json
from functools import lru_cache
from pathlib import Path
from threading import Lock
from typing import get_args

from pydantic import ValidationError

from app.agents.state import Proposal
from app.llm.prompts import SYSTEM
from app.schemas.analytics import Metric, Operator
from app.schemas.dataset import ProfileMetadata

WEIGHTS = Path(__file__).resolve().parents[3] / "storage/models/qwen2.5-1.5b-instruct-q4_k_m.gguf"
MODEL_ID = "Qwen2.5-1.5B-Instruct"
_lock = Lock()


class ModelUnavailable(Exception):
    """The local language engine is unavailable or busy."""


@lru_cache(maxsize=1)
def _load():
    if not WEIGHTS.is_file():
        raise ModelUnavailable("Local AI weights are missing. Run scripts/download_model.py and retry.")
    try:
        from llama_cpp import Llama

        model = Llama(
            model_path=str(WEIGHTS),
            chat_format="chatml",
            verbose=False,
            n_ctx=3072,
            n_threads=6,
            n_batch=512,
            seed=42,
        )
        atexit.register(model.close)
        return model
    except (ImportError, RuntimeError, OSError, ValueError) as exc:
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
        raise ModelUnavailable("The local model is busy. Try again shortly.")
    try:
        model = _load()
        if len(model.tokenize(prompt.encode())) > 2200:
            raise ValueError("This question and its column names exceed the local context. Use fewer columns.")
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
        raise ModelUnavailable("Local inference failed. Try again or use a simple profile question.") from exc
    finally:
        _lock.release()

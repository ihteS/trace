# TRACE

TRACE is a planned autonomous AI data investigation platform. This repository is its production-oriented foundation, not a finished investigator. It will accept CSV and Excel data, profile it, answer questions with validated SQL and statistics, evaluate ML models, verify claims against evidence, and produce reports.

## Architecture and stack

The `frontend` Next.js App Router application talks to the `backend` FastAPI modular monolith. PostgreSQL with pgvector holds metadata and future retrieval vectors. Redis and RQ will run background work. LangGraph coordinates agents; LiteLLM will abstract model providers, including local Ollama. Analysis packages include Pandas, Polars, NumPy, SciPy, scikit-learn, XGBoost, and SQLGlot. MLflow and Langfuse are optional future integrations.

See [architecture](docs/ARCHITECTURE.md), [API](docs/API.md), [schema](docs/DATABASE_SCHEMA.md), and [roadmap](docs/IMPLEMENTATION_ROADMAP.md).

## Prerequisites and local setup

Python 3.12+, Node 20+, npm, and Docker Compose. Copy `.env.example` to `.env`, replace the sample database password and matching URL, then run `docker compose up --build`. Run `alembic upgrade head` from `backend` with the configured database URL before using dataset persistence. Open `http://localhost:3000`; API docs are at `http://localhost:8000/docs`.

For separate development: run `scripts/setup.ps1` on Windows or `scripts/setup.sh` on Unix, set a local `DATABASE_URL`, then run `python -m app` on Windows or `uvicorn app.main:app --reload` on Unix from `backend`, and `npm run dev` from `frontend`. The Windows launcher selects the event loop required by async Psycopg. Set `NEXT_PUBLIC_API_BASE_URL` for browser API access. All settings are listed in `.env.example`; do not commit `.env`.

## Tests

Run `make test` and `make lint`, or run `python -m pytest` and `ruff check .` in `backend`, plus `npm run typecheck`, `npm run lint`, and `npm test` in `frontend`.

## Current implementation status

The health endpoint, upload storage boundary, metadata models, initial database migration, repository CRUD foundation, frontend shell, and deterministic profile helper exist. The profiling job is pending. Investigation submission returns 501 until a real queue and workflow exist. No AI findings, report, authentication, or isolated SQL execution are claimed as implemented. The dashboard uses dashes where live totals are unavailable.

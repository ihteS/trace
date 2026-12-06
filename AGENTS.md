# TRACE agent handoff

Purpose: develop an evidence-backed data investigator, not a chatbot or fabricated demo. Keep the modular monolith. API routes only validate and delegate; services own use cases; repositories own database access. `schemas` hold API contracts, `models` hold persistence, `agents` hold typed analytical responsibilities, and `workflows` orchestrate them. Keep frontend types aligned with Pydantic API contracts.

Use Python 3.12 type hints, Pydantic v2, SQLAlchemy 2 async sessions, Ruff, TypeScript strict mode, descriptive names, small files, and docstrings on public interfaces. Avoid circular imports and hardcoded secrets. Add an agent by defining typed state input/output in `agents/state.py`, implementing a narrow `agents/*` module, adding one graph node, and testing evidence handling and failures. Add an endpoint by adding Pydantic schemas, a service and repository method, a thin `api/v1` route, router registration, and API tests. Run backend pytest/Ruff and frontend typecheck/lint/Vitest before handoff.

Security: validate and cap uploads; isolate untrusted datasets; never run generated Python; require read-only SQL roles, SQLGlot policy, timeouts, row limits, and database isolation together. Add authentication and dataset ownership checks before multi-user exposure. Never return analytical claims without persisted numerical evidence. See `docs/SECURITY.md`.

First implementation steps are ordered in `docs/IMPLEMENTATION_ROADMAP.md`. Do not claim unfinished placeholders work. Create an Alembic revision before relying on database endpoints.

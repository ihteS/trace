# Architecture

TRACE is a modular monolith. Next.js renders the workspace and calls a versioned FastAPI API. API routes delegate to services; services use repositories; repositories use SQLAlchemy async sessions against PostgreSQL. Redis/RQ will execute long-running profile and investigation jobs. Dataset bytes live in private local storage for development; production storage should use an object store. LangGraph will coordinate typed agents. LiteLLM will isolate provider choice. pgvector is reserved for retrieval. MLflow and Langfuse are optional adapters.

Request flow: browser → Zod-checked API client → FastAPI/Pydantic route → service → repository → PostgreSQL. Upload flow: route → storage service (bounded stream) → dataset metadata row → future profiling job. Investigation flow is intentionally halted at the service boundary until queueing, isolated analysis, evidence verification, and status transitions exist.

The graph and analysis packages are independent of HTTP. No route imports a concrete LLM vendor. Database migrations, not startup side effects, change schema. Generated SQL needs a parser gate plus restricted role, transaction read-only mode, timeout, row limit, and isolated dataset scope. See security and workflow documents.

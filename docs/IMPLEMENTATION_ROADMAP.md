# Implementation roadmap

1. **Persistence baseline.** Review models, create and apply Alembic revision with foreign-key indexes, add database integration tests. Done when a fresh PostgreSQL volume migrates and CRUD tests pass.
2. **Safe ingestion and profiling.** Add content checks, streaming parsing, file limits, queued RQ job, and persisted schema/profile status. Done when CSV/XLSX happy and failure paths work without unsafe reads.
3. **Dataset isolation and SQL.** Build per-dataset read-only tables/roles, SQLGlot allowlist, timeout, row limit, and integration tests for adversarial SQL. Done when the executor rejects cross-dataset and mutation attempts.
4. **Investigation graph.** Implement provider-independent planning/SQL/statistics agents and durable status transitions with bounded retries. Done when real benchmark questions return traceable outputs and failures remain explicit.
5. **Verification and reporting.** Require evidence for claims, add chart specs and downloadable reports, then connect frontend history/detail views. Done when unsupported claims are rejected and generated reports reproduce source numbers.

After these: authentication/ownership, pgvector retrieval, observability adapters (optional MLflow/Langfuse), deployment hardening, and performance benchmarks.

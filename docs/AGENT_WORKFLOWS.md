# Investigation workflow

Intended sequence: load verified dataset metadata → profile → plan question → generate SQL → validate SQL → execute inside read-only isolated scope → statistics/ML when justified → visualization specs → verify each claim against evidence → report. The current graph has one profile node that raises `NotImplementedError`; it is not a working investigation.

Shared `InvestigationState` includes dataset metadata, question, generated SQL, query results, statistical/ML results, visualizations, evidence, findings, validation errors, and execution metadata. Agents consume and return this typed state. Nodes must not mutate evidence without provenance. A verifier must reject unsupported findings before report generation.

Future retries should be bounded and recorded in execution metadata. Invalid SQL and missing evidence are terminal validation failures. Timeouts and provider failures may retry only when safe and idempotent. Persist status transitions and error details; never turn failures into fabricated results.

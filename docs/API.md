# API v1

Base path: `/api/v1`. JSON responses use Pydantic contracts in `backend/app/schemas`. Validation errors use FastAPI 422. Missing records use 404. Planned capability errors use `{ "detail": "...", "code": "not_implemented" }` with 501.

| Method | Path | Request | Response | Current behavior |
|---|---|---|---|---|
| GET | `/health` | none | `HealthResponse` | 200 liveness |
| POST | `/datasets/upload` | multipart `file` | `DatasetRead` | 201 after profiling, 400 invalid file |
| GET | `/datasets` | none | `DatasetList` | 200 metadata list |
| GET | `/datasets/{dataset_id}` | UUID | `DatasetRead` | 200/404 |
| GET | `/datasets/{dataset_id}/profile` | UUID | `DatasetProfile` | 200 persisted counts and column statistics |
| GET | `/investigations` | none | `InvestigationList` | 200 newest first |
| POST | `/investigations` | `InvestigationCreate` | `InvestigationRead` | 201 saved answer, 404 dataset missing, 422 unsupported or unmatched, 503 local AI unavailable |
| GET | `/investigations/{investigation_id}` | UUID | `InvestigationRead` | 200/404 |
| GET | `/investigations/{investigation_id}/results` | UUID | `InvestigationResults` | 200 persisted data only |
| GET | `/reports/{report_id}` | UUID | `ReportRead` | 200/404 metadata only |

Authentication is intentionally absent. Restrict network access until principal and ownership checks are implemented.

Use a dataset UUID and a question such as `{"dataset_id":"01234567-1234-4123-8123-0123456789ab","question":"Average of price"}`. The results endpoint links each finding to a saved measurement by ID. Decimal statistics and evidence values are JSON strings to preserve precision.

Natural-language questions use the same request. Try “Compare total sales and average profit by product where region is West and sales > 100”. The results include `analysis.plan.measures` (one to four), `filters` (up to eight), `filter_mode` (`all` or `any`), `group`, `direction`, `limit` and `planner`. The first measure ranks the groups. Legacy `metric` and `column` expose the first measure. Legacy `condition` is populated only for a single filter.

The analysis records the file SHA-256, dataset size, matching rows and measured group count. Each measurement includes a zero-based `measure_index`, `group_value` and up to three example `record_numbers`, starting at 1 after skipping the header and empty rows. For older saved investigations `analysis` may be null.

Each entry in `visualizations` contains a `kind` (`groups`, `comparison` or `coverage`) and ordered `evidence_ids`. Resolve these against the saved evidence. Group charts align by group label. A missing secondary measurement indicates unavailable data. Coverage uses the saved matching and dataset row counts.

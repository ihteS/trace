# API v1

Base path: `/api/v1`. JSON responses use Pydantic contracts in `backend/app/schemas`. Validation errors use FastAPI 422. Missing records use 404. Planned capability errors use `{ "detail": "...", "code": "not_implemented" }` with 501.

| Method | Path | Request | Response | Current behavior |
|---|---|---|---|---|
| GET | `/health` | none | `HealthResponse` | 200 liveness |
| POST | `/datasets/upload` | multipart `file` | `DatasetRead` | 201 metadata, requires migrated DB |
| GET | `/datasets` | none | `DatasetList` | 200 metadata list |
| GET | `/datasets/{dataset_id}` | UUID | `DatasetRead` | 200/404 |
| GET | `/datasets/{dataset_id}/profile` | UUID | `DatasetProfile` | 200 current status; profiling pending |
| POST | `/investigations` | `InvestigationCreate` | `InvestigationRead` | 501 until queue exists |
| GET | `/investigations/{investigation_id}` | UUID | `InvestigationRead` | 200/404 |
| GET | `/investigations/{investigation_id}/results` | UUID | `InvestigationResults` | 200 persisted data only |
| GET | `/reports/{report_id}` | UUID | `ReportRead` | 200/404 metadata only |

Authentication is intentionally absent. Restrict network access until principal and ownership checks are implemented.

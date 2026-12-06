# Security boundaries

Uploads: cap bytes, allow CSV/Excel extensions, store outside public serving paths, and add content sniffing, malware screening, spreadsheet formula handling, and resource limits before production. Never trust filenames or user-supplied paths. Present upload metadata as untrusted text.

SQL: SQLGlot parsing is only a first gate. Execute only single SELECT statements under a restricted read-only database role, in a read-only transaction with statement timeout, row limit, allowlisted dataset tables, and per-investigation isolation. `sql/executor.py` raises until these controls exist. Never execute generated Python. A future Python sandbox requires a separate container/worker with no network, strict CPU/memory/time limits, a read-only filesystem, and no credentials.

Secrets: environment variables or a secret manager; never commit real `.env`, provider keys, or database credentials. Authentication and dataset ownership are required before any multi-user exposure. Logs must exclude dataset contents, queries with sensitive literals, and credentials.

# TRACE

TRACE is a single-user data investigation workspace. Upload a CSV or Excel file, inspect its profile and ask a question in English. TRACE uses a local language model to plan a calculation, checks the plan against the available columns, then calculates the answer from the file. Answers, calculation details and numerical evidence are stored together in PostgreSQL.

## Local setup on Windows

Use Python 3.12, Node 20+, npm and a running PostgreSQL instance. Run `./scripts/setup.ps1` from the project root to install the dependencies. Set `DATABASE_URL` in `backend/.env` to a local SQLAlchemy connection URL using the `postgresql+psycopg` driver. Keep credentials out of Git. The root `.env` is for Docker Compose.

For local AI, install the CPU runtime and download the pinned 1.12 GB Qwen2.5 1.5B Instruct model once. The download script verifies the publisher's file checksum before installing the weights under `storage/models`. These steps are already complete on this workstation.

```powershell
.\backend\.venv\Scripts\python.exe -m pip install --only-binary=:all: --extra-index-url https://abetlen.github.io/llama-cpp-python/whl/cpu llama-cpp-python==0.3.18
.\backend\.venv\Scripts\python.exe scripts/download_model.py
```

Apply migrations once and after schema changes.

```powershell
Push-Location backend
.\.venv\Scripts\python.exe -m alembic upgrade head
Pop-Location
```

Start the workspace from the project root with `.\scripts\run-local.ps1`. Open [TRACE](http://127.0.0.1:3000) or [API docs](http://127.0.0.1:8000/docs). Press Ctrl+C in the launch terminal to stop both servers.

Alternatively, in separate terminals run `.\.venv\Scripts\python.exe -m app` inside `backend` and `npm run dev -- -H 127.0.0.1` inside `frontend`. The Windows API launcher selects a Psycopg-compatible event loop. For other platforms use Python 3.12 with `pip install -e '.[dev]'` in the backend virtual environment and `npm install` inside the frontend directory.

## Try an investigation

1. Select **Upload dataset**. Use a UTF-8 comma-separated CSV or the first worksheet of an XLSX or XLS file. Give each column a unique name and paste Excel formulas as values. XLSX formula cells are rejected. Legacy XLS reads cached values.
2. Inspect the profile. The default upload cap is 25 MB. The parser accepts up to 100,000 data rows, 256 columns and two million data cells. It ignores fully blank rows, trims whitespace and treats empty cells as missing. Numbers must use a decimal point without thousands separators. Mixed text and numbers produce a text column.
3. Try **Which region has the highest total sales?**, **Compare average sales by product**, **How many sales were over 100?**, **How much did we sell in the West?** or **How many distinct products are there?** Substitute your column names. Inspect the selected metric, grouping and filter to check the interpretation.
4. Continue in the reply box. After **Total sales**, try **Break it down by region**, **What about the average?**, **Bottom 3** and **How did you calculate that?** Short replies edit the preceding calculation. A complete new question chooses its own measures and filters. General chat and requests outside descriptive analysis are declined.
5. Reopen any turn from **Investigations**. Replying to an earlier answer starts a branch. The evidence table includes measurements, row counts, missing counts and up to three record numbers per result. Record numbers count nonblank rows after the header, starting at 1. The calculation panel identifies the source file by SHA-256. Uploads made before file checksums were introduced have a fingerprint from the investigation run only.

Qwen runs on the TRACE machine without a paid API key. The planner receives the question, column names and types. Exact shortcuts such as **How many rows?** and **Average of sales** skip model planning. After verification, Qwen selects a supporting sentence and suggested follow-up from constrained options. TRACE inserts measured values from the verified result. If reply generation is unavailable, the verified answer and a default suggestion still work. Questions that need model planning require the runtime and weights, which the default Docker image omits.

The model cannot run generated SQL or code. Each answer reads the original upload again. Keep uploaded files in place. The separate **Local folder** mode stays browser-only and does not use AI or server conversations.

### Comparing metrics and filtering records

Try questions like these with your column names.

- Compare total sales and average profit by product where region is West and sales are above 100.
- Show average and median sales by region where status is Shipped or status is Delivered.
- Top 5 products by total revenue and row count where date between 2025-01-01 and 2025-03-31.

Ask for up to four measures, one grouping column and eight shared filter conditions. Join conditions with either **and** or **or**. Mixed logic and parentheses require separate questions. Inclusive ranges count as two conditions. Use YYYY-MM-DD for date comparisons. Text filters ignore case, while grouping and distinct counts preserve it. Numeric measures exclude blank cells and means use up to 15 significant digits.

TRACE matches explicit clauses to the schema and uses local AI to interpret less structured language. Check the selected measures and conditions in the answer. The first metric determines which groups appear, up to 20 groups with a measured value. Each grouped chart uses its own scale. Sorting changes the order of those groups together. Missing values appear as gaps. Select a bar to jump to the exact value and record references. A filtered single measure shows the share of source rows that matched.

Forecasts, causal explanations, joins and report downloads remain outside this workflow.

## Security and architecture

Keep both servers on loopback and use trusted local files. Authentication, dataset ownership, malware screening and a separate parser sandbox remain future work. Uploaded files are retained in the configured upload directory. See [security](docs/SECURITY.md), [architecture](docs/ARCHITECTURE.md), [API](docs/API.md), [schema](docs/DATABASE_SCHEMA.md) and [roadmap](docs/IMPLEMENTATION_ROADMAP.md).

The optional Docker Compose configuration uses a separate database. Copy `.env.example` to `.env`, replace the sample password and corresponding URL, run `docker compose up --build -d`, then `docker compose exec backend alembic upgrade head`.

## Tests

In the backend virtual environment run `python -m pytest` and `ruff check .` inside `backend`. In `frontend` run `npm run typecheck`, `npm run lint`, `npm test` and `npm run build`. Stop the frontend server before rebuilding.

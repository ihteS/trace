#!/usr/bin/env bash
set -euo pipefail
if [[ ! -f .env ]]; then cp .env.example .env; fi
python -m venv backend/.venv
backend/.venv/bin/python -m pip install -e 'backend[dev]'
(cd frontend && npm install)
echo 'Set POSTGRES_PASSWORD and DATABASE_URL in .env before Docker startup.'

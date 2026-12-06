$ErrorActionPreference = 'Stop'
if (-not (Test-Path .env)) { Copy-Item .env.example .env }
python -m venv backend/.venv
& backend/.venv/Scripts/python.exe -m pip install -e 'backend[dev]'
Push-Location frontend
try { npm install } finally { Pop-Location }
Write-Host 'Set POSTGRES_PASSWORD and DATABASE_URL in .env before Docker startup.'

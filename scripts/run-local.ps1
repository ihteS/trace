# Launch the local single-user workspace after setup and migrations.
$ErrorActionPreference = 'Stop'
$root = Split-Path -Parent $PSScriptRoot
$backend = Join-Path $root 'backend'
$frontend = Join-Path $root 'frontend'
$python = Join-Path $backend '.venv\Scripts\python.exe'
$next = 'node_modules/next/dist/bin/next'
if (!(Test-Path $python) -or !(Test-Path (Join-Path $frontend $next))) {
    throw 'Run scripts/setup.ps1 and apply migrations first. See README.md.'
}
foreach ($port in 8000, 3000) {
    if (Get-NetTCPConnection -State Listen -LocalPort $port -ErrorAction SilentlyContinue) {
        throw "Port $port is already in use. Check whether TRACE is already running."
    }
}
$node = (Get-Command node.exe).Source
$api = Start-Process -FilePath $python -WorkingDirectory $backend -ArgumentList '-m','app' -WindowStyle Hidden -PassThru -RedirectStandardError "$env:TEMP\trace-api-$PID.log"
try {
    $web = Start-Process -FilePath $node -WorkingDirectory $frontend -ArgumentList $next,'dev','-H','127.0.0.1','-p','3000' -WindowStyle Hidden -PassThru -RedirectStandardError "$env:TEMP\trace-web-$PID.log"
    Write-Host 'Starting TRACE at http://127.0.0.1:3000. Press Ctrl+C here to stop.'
    while (!$api.HasExited -and !$web.HasExited) { Start-Sleep -Seconds 1 }
    throw "A server exited. Check $env:TEMP\trace-api-$PID.log and $env:TEMP\trace-web-$PID.log."
} finally {
    foreach ($server in @($web, $api)) {
        if ($server -and !$server.HasExited) {
            taskkill.exe /PID $server.Id /T /F | Out-Null
        }
    }
}

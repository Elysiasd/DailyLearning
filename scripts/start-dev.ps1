$ErrorActionPreference = "Stop"

$ProjectRoot = Split-Path -Parent $PSScriptRoot
Set-Location $ProjectRoot

$backend = Start-Process -WindowStyle Hidden -PassThru -FilePath python -ArgumentList @(
  "-m",
  "uvicorn",
  "backend.app.main:app",
  "--host",
  "127.0.0.1",
  "--port",
  "8001"
)

$frontend = Start-Process -WindowStyle Hidden -PassThru -FilePath node -ArgumentList @(
  "node_modules/vite/bin/vite.js",
  "--host",
  "127.0.0.1",
  "--port",
  "5173"
)

Write-Host "Backend PID: $($backend.Id)  http://127.0.0.1:8001"
Write-Host "Frontend PID: $($frontend.Id)  http://127.0.0.1:5173"

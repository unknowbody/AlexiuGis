$ErrorActionPreference = "Stop"

$root = Split-Path -Parent $MyInvocation.MyCommand.Path

Start-Process powershell -ArgumentList @(
  "-NoExit",
  "-ExecutionPolicy", "Bypass",
  "-Command",
  "cd '$root'; python app.py"
)

Write-Host "AlexiuGIS backend:  http://127.0.0.1:8000"
Write-Host "AlexiuAdmin frontend: http://127.0.0.1:8000/admin/"
Write-Host "Login: admin / admin12345"
